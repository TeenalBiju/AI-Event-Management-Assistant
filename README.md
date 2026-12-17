# AI Event Management Assistant

**Technologies:** Python, Streamlit, Google Gemini API, MySQL, Pandas, Plotly.

An AI-powered application for event planning, registration management, budget tracking, and feedback analysis.

## MySQL Queries

`schema.sql` contains all the database queries needed. To run it manually instead of relying on automatic setup:

```bash
mysql -u root -p < schema.sql
```

Tables: `events`, `expenses`, `attendees`, `feedback` (child tables cascade-delete with their event).

## Modules

| Page | What it does |
|------|--------------|
| Dashboard | KPIs, registration trends, schedule, ticket mix, budget vs. spending |
| Events | Create, edit, delete, search and filter events |
| AI Planner | Checklist, activities, resources and timeline from Gemini |
| AI Schedule | Day-wise timetable with time allocation and CSV export |
| Budget | Set budget, add expenses, planned vs. actual charts |
| Attendees | Register, check in, remove, search and export CSV |
| Feedback | Collect ratings, sentiment and trend charts, AI complaints analysis and reports |

## Files

- `app.py` - Streamlit interface for all modules
- `database.py` - MySQL access, automatic setup and sample data
- `ai_engine.py` - Gemini prompts and parsing
- `styles.py` - Theme and UI components
- `schema.sql` - Database schema
