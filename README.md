# AI Event Management Assistant

Python, Streamlit, Gemini API, MySQL, Pandas, Plotly.

## Run it (3 steps)

1. Install Python 3.10+ and MySQL 8 (or MariaDB), and make sure MySQL is running.
2. Open `.env` and set `DB_PASSWORD` (your MySQL root password) and `GEMINI_API_KEY` (free key from https://aistudio.google.com/apikey).
3. Double-click `run.bat` on Windows, or run `./run.sh` on Linux/macOS. Manual alternative:

```
pip install -r requirements.txt
streamlit run app.py
```

The database and all tables are created automatically on first launch. Use "Database tools" in the sidebar, or the button on an empty dashboard, to load demo data.

## MySQL queries

`schema.sql` contains every query needed. To run it manually instead of relying on auto-setup:

```
mysql -u root -p < schema.sql
```

Tables: `events`, `expenses`, `attendees`, `feedback` (child tables cascade-delete with their event).

## Modules

| Page | What it does |
|------|--------------|
| Dashboard | KPIs, registrations trend, schedule, ticket mix, budget vs spend |
| Events | Create, edit, delete, search and filter events |
| AI Planner | Checklist, activities, resources and timeline from Gemini |
| AI Schedule | Day-wise timetable with time allocation, CSV export |
| Budget | Set budget, add expenses, planned vs actual charts |
| Attendees | Register, check in, remove, search, export CSV |
| Feedback | Collect ratings, sentiment and trend charts, AI complaints analysis and report |

## Files

- `app.py` - Streamlit interface for all modules
- `database.py` - MySQL access, auto-setup, sample data
- `ai_engine.py` - Gemini prompts and parsing
- `styles.py` - theme and UI components
- `schema.sql` - database schema
- `.env` - database and API settings
