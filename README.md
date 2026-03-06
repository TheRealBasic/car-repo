# Assar Yard Command

A premium local vehicle yard + restoration management system for Assar's property.

## Features
- Multi-page command center experience (dashboard, inventory, vehicle detail, inspections, rust lab, roadworthiness, decision engine, analytics, reports, settings).
- Shared SQLite database across all tools/pages.
- Seeded realistic demo vehicle data.
- Built-in decision logic for saveability, donor value, road potential, and priority.
- Backup + restore helpers.
- CSV export for inventory.
- Animated premium UI with Tailwind, GSAP, and Chart.js.

## Stack
- FastAPI + Jinja templates
- SQLite (auto-created)
- Tailwind CSS + custom glassmorphism styles
- GSAP and Chart.js

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Then open <http://127.0.0.1:8000>.

## Data paths
- DB: `app/data/yard.db`
- Backups: `app/backups/`
- Exports: `app/exports/`

## Notes
This is a polished v1 architecture designed for expansion with richer media uploads, PDF generation, and role-based auth.
