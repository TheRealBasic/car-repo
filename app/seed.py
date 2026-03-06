from __future__ import annotations

from .database import get_conn, log_activity


def seed_if_empty() -> None:
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) as c FROM vehicles").fetchone()
        if row["c"] > 0:
            return

        vehicles = [
            ("ASS-001", "BMW", "E30 325i", "Sport", 1989, "A30 BMW", "WBAAA13090E123001", "M20B25", "2.5", "Petrol", "Manual", "RWD", "Coupe", "Alpine White", "Assar", "Private Barn", "A1", "Bay 2", "indoors", 1, 1, 1, 4, 3, 1, 1, 2, 1, 1, "restore", "yes", "yes", "no", 8, 8, 7, 9, 6, 6, 7, "Classic icon with manageable rust and full driveline."),
            ("ASS-002", "Ford", "Mondeo", "LX", 2003, "MD03 ROT", "WF0NXXGBBN3R02002", "CJBA", "2.0", "Petrol", "Manual", "FWD", "Saloon", "Red", "Assar", "Auction", "C3", "Rear fence", "outdoors", 0, 1, 1, 9, 8, 0, 0, 0, 0, 0, "donor", "no", "no", "yes", 4, 2, 2, 1, 3, 9, 3, "Extensive rust, ideal as donor only."),
            ("ASS-003", "Volkswagen", "Golf", "TDI Match", 2012, "GK12 VWT", "WVWZZZ1KZCW03003", "CFFB", "2.0", "Diesel", "Manual", "FWD", "Hatchback", "Blue", "Assar", "Trade-in", "B2", "Front line", "outdoors", 1, 1, 1, 5, 4, 0, 1, 1, 1, 1, "recommission", "yes", "yes", "no", 7, 4, 3, 6, 4, 5, 4, "Nearly roadworthy daily, needs brakes and battery."),
            ("ASS-004", "Nissan", "240SX", "Shell", 1991, "", "JN1RS13U5MW04004", "", "", "Petrol", "Manual", "RWD", "Coupe", "Grey Primer", "Assar", "Project lot", "D4", "Container side", "outdoors", 0, 0, 0, 8, 7, 0, 0, 0, 0, 0, "hold", "borderline", "maybe", "maybe", 6, 7, 5, 7, 5, 8, 8, "Incomplete shell with scarce panels; long-term project."),
            ("ASS-005", "Lancia", "Delta Integrale", "16v", 1990, "L90 INT", "ZLA831AB00050005", "831D5.000", "2.0", "Petrol", "Manual", "AWD", "Hatchback", "Rosso", "Assar", "Collector", "A3", "Workshop lift", "indoors", 1, 1, 1, 4, 3, 1, 1, 2, 1, 1, "restore", "yes", "maybe", "no", 9, 10, 8, 9, 7, 4, 9, "Rare but rough; high-value restoration candidate."),
            ("ASS-006", "Volvo", "940", "Estate", 1995, "V95 BLK", "YV1944856S060006", "B230FK", "2.3", "Petrol", "Automatic", "RWD", "Estate", "Black", "Assar", "Recovery", "E1", "Blocked corner", "outdoors", 0, 1, 1, 8, 6, 0, 0, 0, 0, 0, "needs further inspection", "maybe", "maybe", "maybe", 8, 5, 6, 7, 6, 8, 5, "Blocked in outdoors with rising weather urgency."),
        ]
        for v in vehicles:
            conn.execute(
                """
                INSERT INTO vehicles(
                    internal_id,make,model,variant_trim,year,registration_plate,vin,engine_code,engine_size,fuel_type,transmission,drive_type,body_type,colour,
                    owner,purchase_source,yard_zone,specific_location,indoors_outdoors,accessible,towable,rollable,moisture_risk,rodent_risk,cover_fitted,
                    keys_present,number_of_keys,logbook_present,service_history_present,best_use,feasible_repair,put_on_road,rusty_beyond_feasible_repair,
                    priority,rarity,sentimental_value,personal_interest,theft_risk,weather_risk,parts_scarcity,notes
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                v,
            )
            vehicle_id = conn.execute("SELECT last_insert_rowid() id").fetchone()["id"]
            conn.execute(
                """
                INSERT INTO condition_scores(vehicle_id,body,rust_severity,chassis_integrity,paint,glass,interior,trim_completeness,engine,transmission,cooling,fuel_system,brakes,suspension,steering,electrical,wiring,exhaust,tyres_wheels,parts_completeness,ease_of_recommissioning,restoration_feasibility)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    vehicle_id,
                    7 if vehicle_id == 1 else 2 if vehicle_id == 2 else 6,
                    4 if vehicle_id == 1 else 9 if vehicle_id == 2 else 5 if vehicle_id == 3 else 7,
                    7 if vehicle_id == 1 else 2 if vehicle_id == 2 else 6,
                    6,
                    6,
                    6,
                    7 if vehicle_id in (1, 5) else 4,
                    7 if vehicle_id in (1, 3, 5) else 3,
                    6 if vehicle_id != 4 else 1,
                    6,
                    6,
                    5,
                    5,
                    5,
                    5,
                    5,
                    5,
                    5,
                    8 if vehicle_id in (1, 5) else 4,
                    7 if vehicle_id in (1, 5) else 3,
                    7 if vehicle_id in (1, 5) else 2 if vehicle_id == 2 else 5,
                ),
            )

        conn.execute("INSERT OR IGNORE INTO tags(name,color) VALUES ('urgent','#fb7185'),('donor','#f59e0b'),('roadworthy','#34d399'),('project','#60a5fa')")
    log_activity("seed", "Loaded demo vehicles")
