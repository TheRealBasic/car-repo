from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import EXPORT_DIR, backup_database, from_json, get_conn, init_db, log_activity, restore_database, to_json
from .seed import seed_if_empty
from .services.decision_engine import score_vehicle

app = FastAPI(title="Assar Yard Command")
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.on_event("startup")
def startup() -> None:
    init_db()
    seed_if_empty()


def fetch_vehicle(vehicle_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
    with get_conn() as conn:
        vehicle = conn.execute("SELECT * FROM vehicles WHERE id=?", (vehicle_id,)).fetchone()
        if not vehicle:
            raise HTTPException(404, "Vehicle not found")
        condition = conn.execute("SELECT * FROM condition_scores WHERE vehicle_id=?", (vehicle_id,)).fetchone() or {}
        return vehicle, condition


def dashboard_data() -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT v.*, c.* FROM vehicles v LEFT JOIN condition_scores c ON c.vehicle_id=v.id").fetchall()
    insights = []
    for r in rows:
        insights.append({**r, **score_vehicle(r, r)})
    total = len(insights)
    worth_saving = len([i for i in insights if i["saveability_score"] >= 65])
    beyond = len([i for i in insights if i.get("rust_severity", 5) >= 8 and i.get("chassis_integrity", 5) <= 3])
    roadworthy = len([i for i in insights if i["roadworthy_potential"] >= 65])
    donor = len([i for i in insights if i["recommendation"] == "donor"])
    urgent = sorted(insights, key=lambda x: (x.get("weather_risk", 5) + x.get("priority", 5)), reverse=True)[:5]
    return {
        "total": total,
        "worth_saving": worth_saving,
        "beyond": beyond,
        "roadworthy": roadworthy,
        "donor": donor,
        "avg_condition": round(sum(i["overall_condition"] for i in insights) / total, 1) if total else 0,
        "avg_rust": round(sum(i.get("rust_severity", 5) for i in insights) / total, 1) if total else 0,
        "recent": sorted(insights, key=lambda x: x["updated_at"], reverse=True)[:6],
        "top_restore": sorted(insights, key=lambda x: x["restoration_priority_score"], reverse=True)[:5],
        "urgent_list": urgent,
    }


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request, "title": "Command Dashboard", "data": dashboard_data()})


@app.get("/inventory", response_class=HTMLResponse)
def inventory(request: Request):
    return templates.TemplateResponse("inventory.html", {"request": request, "title": "Inventory Explorer"})


@app.get("/vehicles/{vehicle_id}", response_class=HTMLResponse)
def vehicle_detail(request: Request, vehicle_id: int):
    vehicle, condition = fetch_vehicle(vehicle_id)
    decision = score_vehicle(vehicle, condition)
    return templates.TemplateResponse("vehicle_detail.html", {"request": request, "title": f"{vehicle['make']} {vehicle['model']}", "vehicle": vehicle, "condition": condition, "decision": decision})


@app.get("/inspection", response_class=HTMLResponse)
def inspection_page(request: Request):
    with get_conn() as conn:
        vehicles = conn.execute("SELECT id, internal_id, make, model FROM vehicles ORDER BY updated_at DESC").fetchall()
    return templates.TemplateResponse("inspection.html", {"request": request, "title": "Inspection Tool", "vehicles": vehicles})


@app.post("/inspection")
def submit_inspection(
    vehicle_id: int = Form(...),
    inspector: str = Form(...),
    summary: str = Form(""),
    fault_log: str = Form(""),
    rust_checklist: str = Form(""),
):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO inspections(vehicle_id, inspector, summary, fault_log, checklist_json) VALUES(?,?,?,?,?)",
            (vehicle_id, inspector, summary, fault_log, to_json({"rust": rust_checklist})),
        )
        conn.execute("UPDATE vehicles SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (vehicle_id,))
    log_activity("inspection", f"Inspection by {inspector}", vehicle_id)
    return RedirectResponse(url=f"/vehicles/{vehicle_id}", status_code=303)


@app.get("/rust", response_class=HTMLResponse)
def rust_page(request: Request):
    with get_conn() as conn:
        vehicles = conn.execute("SELECT id, make, model, internal_id FROM vehicles ORDER BY priority DESC").fetchall()
    return templates.TemplateResponse("rust.html", {"request": request, "title": "Rust & Structural Assessment", "vehicles": vehicles})


@app.post("/rust")
def rust_update(vehicle_id: int = Form(...), rust_severity: int = Form(...), chassis_integrity: int = Form(...), notes: str = Form("")):
    with get_conn() as conn:
        conn.execute("UPDATE condition_scores SET rust_severity=?, chassis_integrity=?, updated_at=CURRENT_TIMESTAMP WHERE vehicle_id=?", (rust_severity, chassis_integrity, vehicle_id))
        conn.execute("UPDATE vehicles SET warnings=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (notes, vehicle_id))
    log_activity("rust_assessment", f"Rust {rust_severity}/10 chassis {chassis_integrity}/10", vehicle_id)
    return RedirectResponse(url=f"/vehicles/{vehicle_id}", status_code=303)


@app.get("/roadworthiness", response_class=HTMLResponse)
def road_page(request: Request):
    with get_conn() as conn:
        vehicles = conn.execute("SELECT id, make, model, internal_id FROM vehicles").fetchall()
    return templates.TemplateResponse("roadworthiness.html", {"request": request, "title": "Roadworthiness", "vehicles": vehicles})


@app.post("/roadworthiness")
def road_update(
    vehicle_id: int = Form(...),
    starts: int = Form(0),
    runs: int = Form(0),
    drives: int = Form(0),
    brakes_work: int = Form(0),
    lights_work: int = Form(0),
    safe_to_move: int = Form(0),
):
    score = (starts + runs + drives + brakes_work + lights_work + safe_to_move) / 6 * 10
    with get_conn() as conn:
        conn.execute("UPDATE condition_scores SET ease_of_recommissioning=?, brakes=?, electrical=?, engine=? WHERE vehicle_id=?", (round(score), brakes_work * 9 + 1, lights_work * 9 + 1, starts * 9 + 1, vehicle_id))
        conn.execute("UPDATE vehicles SET put_on_road=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", ("yes" if score > 6.5 else "maybe" if score > 4 else "no", vehicle_id))
    log_activity("roadworthiness", f"Road scan score {score:.1f}", vehicle_id)
    return RedirectResponse(url=f"/vehicles/{vehicle_id}", status_code=303)


@app.get("/decision", response_class=HTMLResponse)
def decision_page(request: Request):
    with get_conn() as conn:
        rows = conn.execute("SELECT v.*, c.* FROM vehicles v LEFT JOIN condition_scores c ON c.vehicle_id=v.id").fetchall()
    decisions = [{**r, **score_vehicle(r, r)} for r in rows]
    return templates.TemplateResponse("decision.html", {"request": request, "title": "Restoration Decision Engine", "decisions": sorted(decisions, key=lambda x: x["restoration_priority_score"], reverse=True)})


@app.get("/analytics", response_class=HTMLResponse)
def analytics_page(request: Request):
    return templates.TemplateResponse("analytics.html", {"request": request, "title": "Analytics"})


@app.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request):
    return templates.TemplateResponse("reports.html", {"request": request, "title": "Reports & Export"})


@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    with get_conn() as conn:
        backups = conn.execute("SELECT * FROM backups_metadata ORDER BY created_at DESC LIMIT 10").fetchall()
    return templates.TemplateResponse("settings.html", {"request": request, "title": "Settings", "backups": backups})


@app.post("/settings/backup")
def create_backup():
    backup_database()
    return RedirectResponse(url="/settings", status_code=303)


@app.post("/settings/restore")
def restore_backup(filename: str = Form(...)):
    restore_database(filename)
    log_activity("restore", f"Restored backup {filename}")
    return RedirectResponse(url="/settings", status_code=303)


@app.get("/api/vehicles")
def api_vehicles(q: str = "", best_use: str = "", zone: str = ""):
    query = "SELECT v.*, c.rust_severity, c.chassis_integrity, c.parts_completeness FROM vehicles v LEFT JOIN condition_scores c ON c.vehicle_id=v.id WHERE 1=1"
    params: list[Any] = []
    if q:
        query += " AND (v.make LIKE ? OR v.model LIKE ? OR v.registration_plate LIKE ? OR v.internal_id LIKE ?)"
        params.extend([f"%{q}%"] * 4)
    if best_use:
        query += " AND v.best_use = ?"
        params.append(best_use)
    if zone:
        query += " AND v.yard_zone = ?"
        params.append(zone)
    query += " ORDER BY v.priority DESC, v.updated_at DESC"
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return rows


@app.get("/api/analytics")
def api_analytics():
    data = dashboard_data()
    with get_conn() as conn:
        rows = conn.execute("SELECT make, COUNT(*) as count FROM vehicles GROUP BY make ORDER BY count DESC").fetchall()
        logs = conn.execute("SELECT * FROM activity_logs ORDER BY created_at DESC LIMIT 25").fetchall()
    return {"dashboard": data, "make_breakdown": rows, "activity": logs}


@app.get("/reports/inventory.csv")
def export_inventory_csv():
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = EXPORT_DIR / "inventory_export.csv"
    with get_conn() as conn:
        rows = conn.execute("SELECT internal_id,make,model,year,yard_zone,best_use,priority,updated_at FROM vehicles").fetchall()
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    def iter_file():
        with csv_path.open("rb") as fh:
            yield from fh
    return StreamingResponse(iter_file(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=inventory_export.csv"})
