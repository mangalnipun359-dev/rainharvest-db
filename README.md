# RainHarvest DB

Rainwater Harvesting Project Database - A comprehensive web application for managing rainwater harvesting installations across multiple buildings.

🌐 **Live Demo:** [https://rainharvest-db.vercel.app/](https://rainharvest-db.vercel.app/)

## 🚀 Quick Start

### Windows
```cmd
run.bat
```

### Linux/macOS
```bash
chmod +x run.sh
./run.sh
```

The scripts will:
1. Create a Python virtual environment (`venv/`)
2. Install dependencies from `requirements.txt`
3. Run `init_db.py` to set up the database (prompts for MySQL credentials on first run)
4. Start the Flask server on `http://127.0.0.1:5000`
5. Open the browser automatically

## 📋 Manual Setup

### Prerequisites
- Python 3.10+
- MySQL 8.0+ server running
- Git (optional)

### Installation
```bash
# Clone or navigate to project
cd nsp

# Create virtual environment
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize database (first run prompts for credentials)
python init_db.py

# Start application
python app.py
```

## 🔧 Configuration

### Environment Variables (`.env`)
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=rainharvest
SECRET_KEY=your-secret-key
FLASK_ENV=development
FLASK_DEBUG=1
APP_VERSION=1.0.0
```

Copy `.env.example` to `.env` and modify, or let `init_db.py` create it interactively.

### Database Auto-Setup
On every startup, `db.py`:
1. Connects to MySQL server
2. Creates database `rainharvest` if not exists
3. Runs `sql/schema.sql` if tables missing
4. Loads `sql/seed_data.sql` if tables empty
5. Creates connection pool with retry logic (3 attempts)

## 📁 Project Structure

```
nsp/
├── app.py                 # Flask app factory, blueprint registration, logging
├── config.py              # Configuration from .env
├── db.py                  # MySQL connection pool, auto-init, health checks
├── init_db.py             # Interactive DB setup, .env creation
├── generate_report.py     # PDF project report generator
├── run.bat                # Windows launcher
├── run.sh                 # Linux/macOS launcher
├── requirements.txt       # Python dependencies
├── .env.example           # Environment template
├── README.md              # This file
├── ASSUMPTIONS.md         # Project assumptions
│
├── routes/                # Flask Blueprints (Controllers)
│   ├── __init__.py
│   ├── health.py          # /health, /health/ui
│   ├── dashboard.py       # Main dashboard with metrics & charts
│   ├── buildings.py       # Building CRUD
│   ├── catchment_areas.py # Catchment CRUD
│   ├── tanks.py           # Tank CRUD
│   ├── installations.py   # Installation CRUD + AJAX for dependent dropdowns
│   ├── rainfall.py        # Rainfall records CRUD
│   ├── water_collection.py# Collection list & per-installation view
│   ├── maintenance.py     # Maintenance CRUD, mark-done, file upload
│   ├── estimator.py       # Water collection estimation
│   ├── compare.py         # Multi-installation comparison
│   └── import_export.py   # CSV import/export with validation
│
├── services/              # Business Logic Layer
│   ├── __init__.py
│   ├── base.py            # BaseService with pagination/search/sort/filter
│   ├── buildings.py
│   ├── catchment_areas.py
│   ├── tanks.py
│   ├── installations.py
│   ├── rainfall.py
│   ├── water_collection.py
│   └── maintenance.py
│
├── templates/             # Jinja2 Templates
│   ├── base.html          # Master layout with sidebar/top-nav
│   ├── dashboard.html     # Metrics, Chart.js charts, alerts
│   ├── health.html        # Health check UI
│   ├── errors/            # 404.html, 500.html
│   ├── buildings/         # list.html, form.html, view.html
│   ├── catchment_areas/   # list.html, form.html, view.html
│   ├── tanks/             # list.html, form.html, view.html
│   ├── installations/     # list.html, form.html, view.html
│   ├── rainfall/          # list.html, form.html, view.html
│   ├── water_collection/  # list.html, by_installation.html
│   ├── maintenance/       # list.html, form.html, view.html, by_installation.html
│   ├── estimator/         # index.html, results.html
│   ├── compare/           # index.html, results.html
│   └── import_export/     # index.html, import.html
│
├── static/                # Static assets (empty - uses CDN)
├── uploads/               # Maintenance attachments
├── exports/               # CSV exports & rejected rows
├── reports/               # Generated PDF reports
├── logs/                  # Rotating app.log
├── sql/
│   ├── schema.sql         # Tables, views, procedures, trigger
│   └── seed_data.sql      # 12 buildings, 18 installations, 150+ rainfall, 25 maintenance
└── tests/
    ├── conftest.py        # Pytest fixtures (test DB)
    ├── test_formulas.py   # Estimation formula, overflow, trigger
    ├── test_csv_validation.py # Import validation logic
    ├── test_routes.py     # All routes return 200
    ├── test_db_connection.py # Schema integrity tests
    └── test_security.py   # SQL injection, upload validation
```

## 🌊 Features

### Core Modules
- **Buildings** - CRUD with city/type filters, stats (catchments, tanks, installations)
- **Catchment Areas** - Surface types (roof/terrace/paved), area, runoff coefficient
- **Tanks** - Types (underground/overhead/surface/modular), materials, capacity, status
- **Installations** - Links building + catchment + tank, filter types, cost, AJAX dropdowns
- **Rainfall Records** - City/date/mm with unique constraint
- **Water Collection** - Estimated/actual/overflow per installation per date
- **Maintenance** - Task types, scheduling, file upload, mark-done with auto next-due

### Advanced Features
- **Dashboard** - 4 metric cards, monthly bar chart, top 5 doughnut chart, maintenance alerts
- **Estimator** - Pick installation + date range → calculates from rainfall → saves via stored proc
- **Compare** - Select 2-4 installations → side-by-side table + monthly charts (litres, cost/L, utilization%, efficiency%)
- **Import/Export** - CSV for all tables, validation with rejected rows download
- **Health Check** - `/health` JSON endpoint + UI page with table counts

### Technical Highlights
- **Formula**: `estimated_litres = rainfall_mm × area_sqm × runoff_coefficient × 0.85`
- **Overflow Cap**: Trigger `trg_cap_collected_water` caps `actual_litres` at tank capacity, stores excess as `overflow_litres`
- **Connection Pool**: Auto-reconnect, 3 retries with friendly errors
- **Security**: Parameterized queries only, secure filename handling, file type/size validation
- **Logging**: Rotating `logs/app.log` (10MB, 5 backups)

## 🗄️ Database Schema

### Tables (7)
| Table | Purpose | Key Constraints |
|-------|---------|-----------------|
| `buildings` | Building master | PK, ENUM type, city index |
| `catchment_areas` | Collection surfaces | FK→buildings, CHECK area>0, CHECK coeff 0-1 |
| `tanks` | Storage tanks | FK→buildings, CHECK capacity>0, ENUM type/material/status |
| `installations` | Complete systems | FK→buildings/catchments/tanks, UNIQUE combo, ENUM filter/status |
| `rainfall_records` | Historical rainfall | PK, UNIQUE city+date, CHECK mm>=0 |
| `water_collection` | Calculated collection | FK→installations, UNIQUE installation+date |
| `maintenance` | Maintenance logs | FK→installations, ENUM task_type |

### Views (3)
- `v_installation_summary` - Aggregated installation metrics
- `v_monthly_collection` - Monthly totals per installation
- `v_maintenance_due` - Maintenance with due status (overdue/upcoming/scheduled)

### Stored Procedures (2)
- `calculate_collection(installation_id, start_date, end_date)` - Bulk calculate & save
- `mark_maintenance_done(maintenance_id, next_due_date)` - Update next due date

### Trigger (1)
- `trg_cap_collected_water` - BEFORE INSERT on water_collection, caps at tank capacity

## 🧪 Testing

```bash
# Run all tests (uses separate test database: rainharvest_test)
pytest tests/ -v

# Run specific test file
pytest tests/test_formulas.py -v

# With coverage
pytest tests/ --cov=routes --cov=services
```

**Test Coverage (35 tests):**
- Formula correctness & overflow capping
- CSV validation (valid/invalid rows for all tables)
- All routes return 200 (13 routes)
- Database schema integrity (tables, views, procedures, triggers, FKs, CHECKs, indexes)
- Security (SQL injection, parameterized queries, file upload validation, no hardcoded secrets)

## 📊 Sample API Usage

### Health Check
```bash
curl http://127.0.0.1:5000/health
# {"connected": true, "tables": {...}, "version": "1.0.0"}
```

### Estimator (via UI)
1. Navigate to `/estimator/`
2. Select installation, date range
3. Click Calculate → View results with overflow
4. Click "Save Results" to persist via stored procedure

### Compare (via UI)
1. Navigate to `/compare/`
2. Select 2-4 installations, date range
2. Click Compare → Side-by-side metrics + Chart.js charts

## 🛠️ Development

### Adding a New Module
1. Create service in `services/new_module.py`
2. Create routes in `routes/new_module.py`
3. Register blueprint in `app.py`
4. Create templates in `templates/new_module/`
5. Add tests in `tests/`

### Database Changes
1. Modify `sql/schema.sql`
2. Update `sql/seed_data.sql` if needed
3. Drop test database: `DROP DATABASE rainharvest_test;`
4. Re-run tests

### Code Style
- No ORM - raw parameterized SQL via `db.execute_query()`
- Services handle business logic, routes handle HTTP
- Flash messages for user feedback
- Confirmation on delete actions

## 📦 Deployment

### Production Checklist
- [ ] Set `FLASK_ENV=production`, `FLASK_DEBUG=0`
- [ ] Use strong `SECRET_KEY`
- [ ] Configure MySQL with dedicated user (not root)
- [ ] Use gunicorn: `gunicorn -w 4 -b 0.0.0.0:5000 app:app`
- [ ] Set up reverse proxy (Nginx) with SSL
- [ ] Configure log rotation for `logs/app.log`
- [ ] Set up automated MySQL backups
- [ ] Use environment-specific `.env` files

### Docker (Optional)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

## 📝 Viva Questions & Answers

### 1. **What is the core formula for water collection estimation?**
**Answer:** `estimated_litres = rainfall_mm × catchment_area_sqm × runoff_coefficient × 0.85`. The 0.85 factor accounts for system losses (evaporation, first-flush diversion, minor leaks).

### 2. **How does the system handle overflow when collected water exceeds tank capacity?**
**Answer:** A database trigger `trg_cap_collected_water` fires BEFORE INSERT on `water_collection`. It calculates cumulative actual litres for the installation, caps `actual_litres` at `tank.capacity_litres`, and stores the excess in `overflow_litres`.

### 3. **Explain the database connection pooling and retry mechanism.**
**Answer:** `db.py` creates a `MySQLConnectionPool` (size=5). On startup, it connects to MySQL server (no DB), creates `rainharvest` DB if missing, runs schema/seed, then creates pool with target DB. Retries 3 times with 2s delay, logging friendly errors for wrong password, MySQL down, or port issues.

### 4. **How are SQL injection attacks prevented?**
**Answer:** All queries use parameterized statements via `cursor.execute(query, params)`. No string formatting or f-strings in SQL. Verified in `test_security.py` with injection payloads in search/sort params.

### 5. **Describe the CSV import validation process.**
**Answer:** Each table has required columns and ENUM constraints. Import reads CSV row-by-row, validates required fields, data types (float/int), ENUM values, and CHECK constraints (area>0, coeff 0-1, capacity>0). Valid rows batch-inserted; rejected rows written to `rejected_<table>_<timestamp>.csv` with error column.

### 6. **What is the purpose of the three database views?**
**Answer:** 
- `v_installation_summary`: Joins installations, buildings, catchments, tanks, water_collection for aggregated metrics (total collected, overflow, record count)
- `v_monthly_collection`: Groups water_collection by installation and month for trend charts
- `v_maintenance_due`: Adds computed `due_status` (overdue/upcoming/scheduled) and `days_until_due` for alerting

### 7. **How does the maintenance "Mark Done" feature work?**
**Answer:** Clicking "Mark Done" calls `POST /maintenance/<id>/mark-done` with next due date. Route executes stored procedure `mark_maintenance_done(maintenance_id, next_due_date)` which updates the `next_due_date` column. The view `v_maintenance_due` then recalculates status.

### 8. **Explain the Flask Blueprint architecture used.**
**Answer:** Each feature is a Blueprint in `routes/` (dashboard, buildings, catchment_areas, tanks, installations, rainfall, water_collection, maintenance, estimator, compare, import_export, health). Registered in `app.py` with URL prefixes. Services in `services/` contain business logic (BaseService with pagination/search/sort/filter).

### 9. **How is the UI made responsive (sidebar on desktop, top menu on mobile)?**
**Answer:** CSS media query at 992px: sidebar fixed left (260px) on desktop, `transform: translateX(-100%)` hidden on mobile with hamburger toggle. Overlay backdrop on mobile. Main content `margin-left: 260px` on desktop, `0` on mobile. Bootstrap 5 grid for internal layout.

### 10. **What does the `calculate_collection` stored procedure do?**
**Answer:** Takes `installation_id`, `start_date`, `end_date`. Fetches catchment area, runoff coefficient, tank capacity, and city. Cursors through rainfall_records for that city/date range. For each day: computes estimated, tracks cumulative, caps at capacity, calculates overflow/actual. Upserts into `water_collection`.

### 11. **How are file uploads secured?**
**Answer:** `MaintenanceService.save_attachment()` validates: extension in {pdf,png,jpg,jpeg}, size ≤ 16MB (via `MAX_CONTENT_LENGTH` and `content_length` check). Renames to `maintenance_{id}_{date}{ext}`. Stored in `uploads/` served via Flask static. Malicious extensions (php, exe, bat) rejected in `test_security.py`.

### 12. **Describe the logging strategy.**
**Answer:** `RotatingFileHandler` in `app.py` → `logs/app.log` (10MB max, 5 backups). Format includes timestamp, level, message, file:line. Console handler also added. Errors and key actions (CRUD, estimator save, import) logged. `app.logger` used throughout services/routes.

### 13. **What happens if the database is unavailable?**
**Answer:** Health check `/health` returns 503 with `connected: false`. UI shows red banner: "Database Connection Failed: <error>". Connection pool retries 3 times on startup with specific error messages (wrong password, MySQL not running, port issue). `init_db.py` prompts for credentials interactively if `.env` missing or connection fails.

### 14. **How does the comparison module calculate efficiency and cost per litre?**
**Answer:** For each selected installation in date range:
- `total_estimated = Σ(rainfall_mm) × area × coeff × 0.85`
- `total_actual = Σ(water_collection.actual_litres)`
- `efficiency = (total_actual / total_estimated) × 100`
- `cost_per_litre = installation.cost / total_actual`
- `tank_utilization = (total_actual / tank_capacity) × 100`
Monthly charts use Chart.js with data from `water_collection` grouped by month.

### 15. **What are the key assumptions made in this project?**
**Answer:** 
- MySQL 8.0+ on localhost:3306 with root access
- Python 3.10+ in PATH
- No authentication (single-user demo)
- Rainfall data pre-seeded for 10 Indian cities, 12 months (2023)
- Runoff coefficients: roof 0.85-0.92, terrace 0.70-0.75, paved 0.60-0.70
- System efficiency 0.85 fixed
- Tank capacity hard limit
- Maintenance intervals: cleaning 6mo, filter 12mo, inspection 12mo
- File uploads: 16MB max, PDF/PNG/JPG only
- Currency: INR, Timezone: local DATE only
- Seed data is fictional but realistic

## 📄 License

MIT License - Feel free to use for educational or commercial purposes.

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass: `pytest tests/ -v`
5. Submit pull request

---

**Built with ❤️ for sustainable water management**