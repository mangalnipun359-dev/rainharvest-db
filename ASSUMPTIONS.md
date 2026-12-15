# Assumptions Log

This document records all assumptions made during the development of RainHarvest DB.

## Technical Assumptions

| # | Assumption | Rationale |
|---|------------|-----------|
| 1 | MySQL 8.0+ is available on localhost:3306 | Most common dev setup; configurable via .env |
| 2 | Python 3.10+ is installed and in PATH | Required for modern syntax (walrus operator, match-case) |
| 3 | Internet access for CDN resources | Bootstrap 5, Chart.js, Bootstrap Icons loaded from CDN |
| 4 | Port 5000 is free | Flask default development port |
| 5 | User has MySQL root or admin privileges | Needed for CREATE DATABASE, stored procedures, triggers |
| 6 | No authentication/authorization required | Simplifies demo; documented as limitation |
| 7 | Single-threaded Flask dev server acceptable | Production uses gunicorn (included in requirements) |

## Data Assumptions

| # | Assumption | Details |
|---|------------|---------|
| 8 | 10 Indian cities with 12 months rainfall data (2023) | Mumbai, Bangalore, Hyderabad, Pune, Chennai, Kolkata, Mysore, Surat, Coimbatore, Delhi |
| 9 | Rainfall recorded bi-monthly (1st and 15th) | 24 records per city per year = 240+ total |
| 10 | Runoff coefficients by surface type | Roof: 0.85-0.92, Terrace: 0.70-0.75, Paved: 0.60-0.70 |
| 11 | System efficiency factor = 0.85 (fixed) | Accounts for evaporation, first-flush, minor losses |
| 12 | Tank capacity is hard limit | Excess water recorded as overflow_litres |
| 13 | 12 buildings, 23 catchment areas, 22 tanks, 18 installations | Realistic but fictional seed data |
| 14 | 25 maintenance records with varied task types | Cleaning, repair, filter change, inspection |
| 15 | Currency: Indian Rupees (INR) | All cost fields in INR |
| 16 | Dates stored as DATE (no timezone) | Assumed local to installation city |
| 17 | Maintenance intervals | Cleaning: 6 months, Filter: 12 months, Inspection: 12 months |

## Formula Assumptions

| # | Assumption | Formula |
|---|------------|---------|
| 18 | Estimated collection | `rainfall_mm × area_sqm × runoff_coefficient × 0.85` |
| 19 | Overflow calculation | Cumulative estimated - tank capacity (when > 0) |
| 20 | Actual collection | MIN(cumulative estimated, tank capacity) |
| 21 | Efficiency % | `(actual_litres / estimated_litres) × 100` |
| 22 | Tank utilization % | `(actual_litres / tank_capacity) × 100` |
| 23 | Cost per litre | `installation_cost / total_actual_litres` |

## File Handling Assumptions

| # | Assumption | Value |
|---|------------|-------|
| 24 | Max upload size | 16 MB |
| 25 | Allowed extensions | .pdf, .png, .jpg, .jpeg |
| 26 | Upload storage | Local filesystem (`uploads/`) |
| 27 | Export storage | Local filesystem (`exports/`) |
| 28 | Rejected rows filename | `rejected_<table>_<timestamp>.csv` |
| 29 | Log rotation | 10 MB max, 5 backups |

## UI/UX Assumptions

| # | Assumption | Implementation |
|---|------------|----------------|
| 30 | Desktop: sidebar navigation | Fixed left 260px |
| 31 | Mobile: top hamburger menu | Toggle at 992px breakpoint |
| 32 | Theme: Blue/teal water theme | CSS variables: --water-blue, --water-teal |
| 33 | Charts: Chart.js via CDN | Version 4.4.3 |
| 34 | Icons: Bootstrap Icons via CDN | Version 1.11.1 |
| 35 | Flash messages for feedback | Bootstrap alert dismissible |

## Testing Assumptions

| # | Assumption | Details |
|---|------------|---------|
| 36 | Separate test database | `rainharvest_test` (created/dropped per session) |
| 37 | Test DB uses same credentials | Via conftest.py |
| 38 | 35 pytest tests total | Formulas, CSV, routes, DB, security |
| 39 | CI/CD not configured | Manual test run: `pytest tests/ -v` |

## Deployment Assumptions

| # | Assumption | Details |
|---|------------|---------|
| 40 | Production uses gunicorn | `gunicorn -w 4 -b 0.0.0.0:5000 app:app` |
| 41 | Reverse proxy (Nginx) for SSL | Not configured in project |
| 42 | MySQL backups manual | Not automated |
| 43 | .env file for secrets | Never committed to version control |
| 44 | Virtual environment for dependencies | `venv/` created by run scripts |

## Business Logic Assumptions

| # | Assumption | Details |
|---|------------|---------|
| 45 | One installation per building-catchment-tank combo | Enforced by UNIQUE constraint |
| 46 | Rainfall unique per city per date | Prevents duplicates |
| 47 | Water collection unique per installation per date | Prevents double-counting |
| 48 | Building deletion cascades to catchments, tanks, installations | FK ON DELETE CASCADE |
| 49 | Installation deletion cascades to water_collection, maintenance | FK ON DELETE CASCADE |
| 50 | No soft deletes | Hard DELETE with confirmation |

## Decisions Made During Development

| Decision | Alternative Considered | Reason |
|----------|------------------------|--------|
| Raw SQL vs ORM | SQLAlchemy | Requirement: "raw parameterized SQL (no ORM)" |
| Flask Blueprints vs single app | Single app.py | Modularity, separation of concerns |
| CDN vs local static | Local static files | Offline capability, but CDN simpler for demo |
| Stored procedures vs app logic | App-level Python | Performance, atomicity, demonstration |
| Trigger vs app-level overflow check | Python in service | Data integrity guarantee at DB level |
| No auth vs simple auth | Flask-Login/JWT | "No login system" requirement |
| reportlab vs weasyprint | Weasyprint (HTML→PDF) | reportlab pure Python, no system deps |
| Windows batch + Unix shell | Cross-platform Python script | Native experience on each OS |

## Known Limitations (from assumptions)

1. No multi-user support
2. No real-time weather API integration
3. No mobile app
4. No automated backup
5. Single-server file storage
6. No audit trail beyond created_at
7. Client-side only chart rendering

---

*Generated during development of RainHarvest DB v1.0.0*