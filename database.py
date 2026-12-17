import os
import random
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BASE_DIR = Path(__file__).parent
DB_NAME = os.getenv("DB_NAME", "event_management")

EVENT_TYPES = ["Conference", "Workshop", "Seminar", "Hackathon", "Networking", "Webinar", "Festival", "Corporate Meetup", "Wedding", "Other"]
STATUSES = ["Upcoming", "Completed", "Cancelled"]
TICKET_TYPES = ["General", "VIP", "Student", "Speaker", "Sponsor"]
EXPENSE_CATEGORIES = ["Venue", "Catering", "Marketing", "Speakers", "Equipment", "Staffing", "Decoration", "Travel", "Miscellaneous"]


def _config(with_db=True):
    cfg = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
    }
    if with_db:
        cfg["database"] = DB_NAME
    return cfg


def init_db():
    conn = mysql.connector.connect(**_config(False))
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cur.execute(f"USE `{DB_NAME}`")
    script = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
    for statement in script.split(";"):
        statement = statement.strip()
        if statement and not statement.upper().startswith(("CREATE DATABASE", "USE")):
            cur.execute(statement)
    conn.commit()
    cur.close()
    conn.close()


def get_conn():
    return mysql.connector.connect(**_config())


def query_df(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        columns = list(cur.column_names)
        cur.close()
    finally:
        conn.close()
    df = pd.DataFrame(rows, columns=columns)
    for col in df.columns:
        if df[col].map(lambda v: isinstance(v, Decimal)).any():
            df[col] = pd.to_numeric(df[col].map(lambda v: float(v) if v is not None else None))
    return df


def execute(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        last_id = cur.lastrowid
        cur.close()
        return last_id
    finally:
        conn.close()


def execute_many(sql, rows):
    if not rows:
        return
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.executemany(sql, rows)
        conn.commit()
        cur.close()
    finally:
        conn.close()


def scalar(sql, params=None):
    df = query_df(sql, params)
    if df.empty:
        return 0
    value = df.iloc[0, 0]
    return 0 if value is None or pd.isna(value) else value


def get_events():
    return query_df(
        """
        SELECT e.*,
               (SELECT COUNT(*) FROM attendees a WHERE a.event_id = e.id) AS registrations,
               (SELECT COALESCE(SUM(x.amount), 0) FROM expenses x WHERE x.event_id = e.id) AS spent
        FROM events e
        ORDER BY e.start_date DESC
        """
    )


def add_event(values):
    return execute(
        """
        INSERT INTO events (name, event_type, description, start_date, end_date, venue, expected_attendees, budget, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        values,
    )


def update_event(event_id, values):
    execute(
        """
        UPDATE events
        SET name = %s, event_type = %s, description = %s, start_date = %s, end_date = %s,
            venue = %s, expected_attendees = %s, budget = %s, status = %s
        WHERE id = %s
        """,
        (*values, event_id),
    )


def delete_event(event_id):
    execute("DELETE FROM events WHERE id = %s", (event_id,))


def update_budget(event_id, budget):
    execute("UPDATE events SET budget = %s WHERE id = %s", (budget, event_id))


def get_expenses(event_id):
    return query_df(
        "SELECT id, category, description, amount, expense_date FROM expenses WHERE event_id = %s ORDER BY expense_date DESC, id DESC",
        (event_id,),
    )


def add_expense(event_id, category, description, amount, expense_date):
    execute(
        "INSERT INTO expenses (event_id, category, description, amount, expense_date) VALUES (%s, %s, %s, %s, %s)",
        (event_id, category, description, amount, expense_date),
    )


def delete_expense(expense_id):
    execute("DELETE FROM expenses WHERE id = %s", (expense_id,))


def get_attendees(event_id=None):
    sql = "SELECT a.*, e.name AS event_name FROM attendees a JOIN events e ON e.id = a.event_id"
    params = ()
    if event_id:
        sql += " WHERE a.event_id = %s"
        params = (event_id,)
    sql += " ORDER BY a.registered_at DESC, a.id DESC"
    return query_df(sql, params)


def add_attendee(event_id, name, email, phone, ticket_type):
    try:
        execute(
            "INSERT INTO attendees (event_id, name, email, phone, ticket_type) VALUES (%s, %s, %s, %s, %s)",
            (event_id, name, email or None, phone or None, ticket_type),
        )
        return True
    except mysql.connector.errors.IntegrityError:
        return False


def set_checkins(updates):
    execute_many("UPDATE attendees SET checked_in = %s WHERE id = %s", updates)


def delete_attendees(ids):
    execute_many("DELETE FROM attendees WHERE id = %s", [(int(i),) for i in ids])


def sentiment_for(rating):
    if rating >= 4:
        return "Positive"
    if rating == 3:
        return "Neutral"
    return "Negative"


def get_feedback(event_id):
    return query_df(
        "SELECT id, attendee_name, rating, comment, sentiment, created_at FROM feedback WHERE event_id = %s ORDER BY created_at DESC, id DESC",
        (event_id,),
    )


def add_feedback(event_id, attendee_name, rating, comment):
    execute(
        "INSERT INTO feedback (event_id, attendee_name, rating, comment, sentiment) VALUES (%s, %s, %s, %s, %s)",
        (event_id, attendee_name or "Anonymous", int(rating), comment, sentiment_for(int(rating))),
    )


FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Kabir", "Arjun", "Sai", "Neha", "Priya", "Ananya", "Diya", "Kavya", "Meera", "Riya", "Sneha", "Pooja", "Tanvi", "Aisha", "Nikhil"]
LAST_NAMES = ["Sharma", "Verma", "Patil", "Deshmukh", "Kulkarni", "Gupta", "Reddy", "Nair", "Iyer", "Joshi", "Mehta", "Singh", "Khan", "Bose", "Chopra"]

POSITIVE_COMMENTS = [
    "Excellent speakers and very well organised sessions.",
    "Great networking opportunities and valuable content.",
    "Loved the venue and the smooth check-in process.",
    "Content was inspiring and highly relevant to my work.",
    "Food and hospitality were fantastic.",
]
NEUTRAL_COMMENTS = [
    "Good event overall but some sessions ran over time.",
    "Content was fine, though a few topics felt repetitive.",
]
NEGATIVE_COMMENTS = [
    "Registration queues were too long at the entrance.",
    "Wi-Fi was unreliable throughout the sessions.",
    "Some sessions felt too futuristic and lacked immediate relevance.",
    "Not enough seating and the venue was crowded.",
    "Lunch was delayed and the options were limited.",
]


def seed_sample_data():
    if scalar("SELECT COUNT(*) FROM events") > 0:
        return False
    rnd = random.Random(42)
    today = date.today()
    now = datetime.now()
    events = [
        ("Tech Summit 2026", "Conference", "Two-day flagship technology conference with keynotes, workshops and an expo floor.", today + timedelta(days=20), today + timedelta(days=21), "India Expo Centre, Noida", 600, 850000, "Upcoming"),
        ("AI Hackathon 2026", "Hackathon", "24-hour hackathon for students and startups building applied AI products.", today + timedelta(days=45), today + timedelta(days=46), "Innovation Hub, Bengaluru", 250, 320000, "Upcoming"),
        ("Annual UX Global Conference", "Conference", "Annual gathering of designers and researchers with talks and hands-on workshops.", today - timedelta(days=35), today - timedelta(days=34), "Convention Centre, Mumbai", 450, 600000, "Completed"),
        ("Startup Pitch Night", "Networking", "Evening of founder pitches followed by investor networking.", today - timedelta(days=12), today - timedelta(days=12), "T-Hub, Hyderabad", 180, 150000, "Completed"),
    ]
    ids = [add_event(e) for e in events]
    attendee_counts = [210, 95, 320, 150]
    ticket_weights = [55, 15, 22, 5, 3]
    for idx, event_id in enumerate(ids):
        event = events[idx]
        budget = event[7]
        factor = 0.35 if event[8] == "Upcoming" else 0.94
        shares = {"Venue": 0.28, "Catering": 0.22, "Marketing": 0.12, "Speakers": 0.14, "Equipment": 0.10, "Staffing": 0.08, "Miscellaneous": 0.06}
        expense_rows = []
        for category, share in shares.items():
            amount = round(budget * share * factor * rnd.uniform(0.85, 1.1), 2)
            when = event[3] - timedelta(days=rnd.randint(0, 25))
            expense_rows.append((event_id, category, f"{category} expenses for {event[0]}", amount, when))
        execute_many("INSERT INTO expenses (event_id, category, description, amount, expense_date) VALUES (%s, %s, %s, %s, %s)", expense_rows)
        attendee_rows = []
        for n in range(attendee_counts[idx]):
            first, last = rnd.choice(FIRST_NAMES), rnd.choice(LAST_NAMES)
            ticket = rnd.choices(TICKET_TYPES, weights=ticket_weights)[0]
            if event[8] == "Upcoming":
                registered = now - timedelta(days=rnd.randint(0, 40), hours=rnd.randint(0, 23))
                checked = 1 if rnd.random() < 0.05 else 0
            else:
                registered = datetime.combine(event[3], datetime.min.time()) - timedelta(days=rnd.randint(3, 30), hours=rnd.randint(0, 23))
                checked = 1 if rnd.random() < 0.86 else 0
            attendee_rows.append((event_id, f"{first} {last}", f"{first.lower()}.{last.lower()}{n}@example.com", f"+91 9{rnd.randint(100000000, 999999999)}", ticket, registered, checked))
        execute_many("INSERT INTO attendees (event_id, name, email, phone, ticket_type, registered_at, checked_in) VALUES (%s, %s, %s, %s, %s, %s, %s)", attendee_rows)
        if event[8] == "Completed":
            feedback_rows = []
            for _ in range(70 if idx == 2 else 45):
                rating = rnd.choices([1, 2, 3, 4, 5], weights=[4, 8, 14, 40, 34])[0]
                pool = POSITIVE_COMMENTS if rating >= 4 else NEUTRAL_COMMENTS if rating == 3 else NEGATIVE_COMMENTS
                submitted = datetime.combine(event[4], datetime.min.time()) + timedelta(days=rnd.randint(0, 5), hours=rnd.randint(8, 20))
                feedback_rows.append((event_id, f"{rnd.choice(FIRST_NAMES)} {rnd.choice(LAST_NAMES)}", rating, rnd.choice(pool), sentiment_for(rating), submitted))
            execute_many("INSERT INTO feedback (event_id, attendee_name, rating, comment, sentiment, created_at) VALUES (%s, %s, %s, %s, %s, %s)", feedback_rows)
    return True
