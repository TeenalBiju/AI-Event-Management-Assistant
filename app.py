from datetime import date, datetime, time, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_option_menu import option_menu

import ai_engine
import database as db
from styles import (
    PALETTE,
    brand,
    card_title,
    event_item,
    info_strip,
    inject_css,
    kpi_card,
    list_cards,
    page_header,
    promo,
    reg_row,
    session_row,
)

st.set_page_config(page_title="AI Event Management Assistant", page_icon="📅", layout="wide", initial_sidebar_state="expanded")
inject_css()

RANGES = {"Last 7 days": 7, "Last 30 days": 30, "Last 90 days": 90}
ICON_ROTATION = [("mic-fill", "#8B5CF6"), ("people-fill", "#3B82F6"), ("cup-hot-fill", "#F59E0B"), ("easel2-fill", "#22C55E")]


@st.cache_resource(show_spinner=False)
def bootstrap():
    db.init_db()
    return True


try:
    bootstrap()
except Exception as exc:
    st.error(f"Could not connect to MySQL: {exc}")
    st.markdown(
        "Check these values in the `.env` file next to `app.py`, make sure MySQL is running, then refresh this page:\n\n"
        "`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`"
    )
    st.stop()


def money(value):
    return f"₹{float(value):,.0f}"


def flash(message, icon="✅"):
    st.session_state["_flash"] = (message, icon)


def card(key):
    return st.container(key=f"card_{key}")


def style_fig(fig, height=300, legend=True):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color="#475569"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB", title=None)
    fig.update_yaxes(gridcolor="#EEF0F6", zeroline=False, title=None)
    return fig


def time_ago(ts):
    seconds = max(int((datetime.now() - pd.to_datetime(ts).to_pydatetime()).total_seconds()), 0)
    if seconds < 3600:
        return f"{max(seconds // 60, 1)}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def pick_event(label, key, events=None, allow_all=False):
    if events is None:
        events = db.get_events()
    if events.empty:
        st.info("No events yet. Create one on the Events page or load sample data from the sidebar.")
        return None, events
    names = {int(r["id"]): f"{r['name']} ({r['start_date']:%d %b %Y})" for _, r in events.iterrows()}
    options = list(names.keys())
    if allow_all:
        names[0] = "All events"
        options = [0] + options
    choice = st.selectbox(label, options, format_func=names.get, key=key)
    return int(choice), events


def type_index(value):
    return db.EVENT_TYPES.index(value) if value in db.EVENT_TYPES else len(db.EVENT_TYPES) - 1


def event_defaults(events, choice):
    if choice == 0:
        return {"name": "", "type": "Conference", "attendees": 200, "days": 1, "budget": 250000.0, "venue": "", "start": date.today() + timedelta(days=30)}
    row = events[events["id"] == choice].iloc[0]
    return {
        "name": row["name"],
        "type": row["event_type"],
        "attendees": int(row["expected_attendees"]),
        "days": max((row["end_date"] - row["start_date"]).days + 1, 1),
        "budget": float(row["budget"]),
        "venue": row["venue"] or "",
        "start": row["start_date"],
    }


def source_selector(events, key):
    names = {int(r["id"]): r["name"] for _, r in events.iterrows()}
    options = [0] + list(names.keys())
    return st.selectbox("Start from", options, format_func=lambda i: "Custom event" if i == 0 else names[i], key=key)


def empty_state():
    with card("empty"):
        st.markdown(card_title("Welcome to your event workspace", "No events found. Create your first event or load demo data to explore the dashboard."), unsafe_allow_html=True)
        if st.button("Load sample data", type="primary", key="seed_main"):
            db.seed_sample_data()
            flash("Sample data loaded")
            st.rerun()


def page_dashboard():
    st.markdown(page_header("Dashboard", "Overview of your events, registrations and budgets"), unsafe_allow_html=True)
    events = db.get_events()
    if events.empty:
        empty_state()
        return
    attendees = db.get_attendees()
    total_reg = len(attendees)
    checked = int(attendees["checked_in"].sum()) if total_reg else 0
    check_rate = checked / total_reg * 100 if total_reg else 0
    expected = int(events["expected_attendees"].sum())
    fill = total_reg / expected * 100 if expected else 0
    budget = float(events["budget"].sum())
    spent = float(events["spent"].sum())
    util = spent / budget * 100 if budget else 0
    upcoming = events[events["status"] == "Upcoming"].sort_values("start_date")

    cols = st.columns(4)
    cards = [
        ("calendar-event-fill", "Total Events", f"{len(events)}", f"{len(upcoming)}", "upcoming events", "#4F7CFF"),
        ("people-fill", "Total Registrations", f"{total_reg:,}", f"{fill:.1f}%", "of expected attendance", "#8B5CF6"),
        ("check-circle-fill", "Checked-In", f"{checked:,}", f"{check_rate:.1f}%", "of registrations", "#22C55E"),
        ("wallet-fill", "Budget Utilised", f"{util:.1f}%", money(spent), f"of {money(budget)}", "#F59E0B"),
    ]
    for col, args in zip(cols, cards):
        col.markdown(kpi_card(*args), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([2, 1])
    with left:
        with card("reg"):
            h1, h2 = st.columns([3, 1])
            h1.markdown(card_title("Registrations Overview"), unsafe_allow_html=True)
            window = h2.selectbox("Range", list(RANGES), index=1, label_visibility="collapsed", key="dash_range")
            days = RANGES[window]
            index = pd.date_range(date.today() - timedelta(days=days - 1), date.today())
            tmp = attendees.assign(day=pd.to_datetime(attendees["registered_at"]).dt.normalize())
            daily = (
                tmp.groupby("day")
                .agg(Registrations=("id", "count"), CheckedIn=("checked_in", "sum"))
                .reindex(index, fill_value=0)
            )
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=daily.index, y=daily["Registrations"], name="Registrations", mode="lines+markers", line=dict(color="#4F7CFF", width=2.5, shape="spline"), fill="tozeroy", fillcolor="rgba(79,124,255,0.10)"))
            fig.add_trace(go.Scatter(x=daily.index, y=daily["CheckedIn"], name="Checked-In", mode="lines+markers", line=dict(color="#22C55E", width=2.5, shape="spline"), fill="tozeroy", fillcolor="rgba(34,197,94,0.08)"))
            st.plotly_chart(style_fig(fig, 300), width="stretch", key="dash_reg_chart")
    with right:
        with card("schedule"):
            st.markdown(card_title("Event Schedule", "Next upcoming events"), unsafe_allow_html=True)
            if upcoming.empty:
                st.caption("No upcoming events.")
            else:
                rows = ""
                for i, (_, r) in enumerate(upcoming.head(4).iterrows()):
                    icon, color = ICON_ROTATION[i % len(ICON_ROTATION)]
                    rows += event_item(icon, color, r["name"], r["venue"] or r["event_type"], f"{r['start_date']:%d %b}", f"{r['start_date']:%a}")
                st.markdown(rows, unsafe_allow_html=True)

    st.write("")
    c1, c2, c3 = st.columns([1.1, 1.2, 1])
    with c1:
        with card("source"):
            st.markdown(card_title("Registrations by Ticket Type"), unsafe_allow_html=True)
            by_ticket = attendees.groupby("ticket_type").size().reset_index(name="count")
            fig = go.Figure(go.Pie(labels=by_ticket["ticket_type"], values=by_ticket["count"], hole=0.68, marker=dict(colors=PALETTE, line=dict(color="white", width=2)), textinfo="none"))
            fig.add_annotation(text=f"<b>{total_reg:,}</b><br>Total", x=0.5, y=0.5, showarrow=False, font=dict(size=18, color="#0F172A"))
            style_fig(fig, 270)
            fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left"))
            st.plotly_chart(fig, width="stretch", key="dash_ticket_chart")
    with c2:
        with card("budget"):
            st.markdown(card_title("Budget vs Spending"), unsafe_allow_html=True)
            labels = events["name"].str.slice(0, 16)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=labels, y=events["budget"], name="Budget", marker_color="#C7D2FE"))
            fig.add_trace(go.Bar(x=labels, y=events["spent"], name="Spent", marker_color="#6C5CE7"))
            fig.update_layout(barmode="group", bargap=0.35)
            st.plotly_chart(style_fig(fig, 270), width="stretch", key="dash_budget_chart")
    with c3:
        with card("recent"):
            st.markdown(card_title("Recent Registrations"), unsafe_allow_html=True)
            rows = "".join(reg_row(r["name"], r["event_name"], r["ticket_type"], time_ago(r["registered_at"])) for _, r in attendees.head(5).iterrows())
            st.markdown(rows or "<div class='ev-sub'>No registrations yet.</div>", unsafe_allow_html=True)

    focus = upcoming.iloc[0] if not upcoming.empty else events.sort_values("start_date", ascending=False).iloc[0]
    st.markdown(
        info_strip(
            [
                ("calendar-event", "Event Name", focus["name"]),
                ("calendar-date", "Event Date", f"{focus['start_date']:%d %b %Y} - {focus['end_date']:%d %b %Y}"),
                ("geo-alt-fill", "Venue", focus["venue"] or "To be decided"),
                ("people", "Expected Attendees", f"{int(focus['expected_attendees']):,}"),
                ("tag", "Status", focus["status"]),
            ]
        ),
        unsafe_allow_html=True,
    )


def event_form_fields(prefix, defaults):
    c1, c2 = st.columns(2)
    name = c1.text_input("Event name *", value=defaults["name"], key=f"{prefix}_name")
    etype = c2.selectbox("Event type", db.EVENT_TYPES, index=type_index(defaults["type"]), key=f"{prefix}_type")
    description = st.text_area("Description", value=defaults["description"], key=f"{prefix}_desc")
    c3, c4 = st.columns(2)
    start = c3.date_input("Start date", value=defaults["start"], key=f"{prefix}_start")
    end = c4.date_input("End date", value=defaults["end"], key=f"{prefix}_end")
    c5, c6, c7 = st.columns(3)
    venue = c5.text_input("Venue", value=defaults["venue"], key=f"{prefix}_venue")
    expected = c6.number_input("Expected attendees", min_value=0, max_value=1000000, value=int(defaults["expected"]), step=10, key=f"{prefix}_expected")
    budget = c7.number_input("Budget (₹)", min_value=0.0, max_value=1000000000.0, value=float(defaults["budget"]), step=5000.0, key=f"{prefix}_budget")
    status = st.selectbox("Status", db.STATUSES, index=db.STATUSES.index(defaults["status"]), key=f"{prefix}_status")
    return (name.strip(), etype, description, start, end, venue, int(expected), float(budget), status)


def page_events():
    st.markdown(page_header("Events", "Create, update and track all of your events"), unsafe_allow_html=True)
    tab_all, tab_add, tab_edit = st.tabs(["All Events", "Create Event", "Edit or Delete"])
    events = db.get_events()

    with tab_all:
        if events.empty:
            empty_state()
        else:
            f1, f2 = st.columns([3, 1])
            search = f1.text_input("Search events", placeholder="Search by name or venue", label_visibility="collapsed", key="ev_search")
            status = f2.selectbox("Status", ["All"] + db.STATUSES, label_visibility="collapsed", key="ev_status")
            view = events.copy()
            if search:
                mask = view["name"].str.contains(search, case=False, na=False) | view["venue"].fillna("").str.contains(search, case=False)
                view = view[mask]
            if status != "All":
                view = view[view["status"] == status]
            table = view[["name", "event_type", "start_date", "end_date", "venue", "expected_attendees", "registrations", "budget", "spent", "status"]]
            st.dataframe(
                table,
                hide_index=True,
                width="stretch",
                column_config={
                    "name": "Event",
                    "event_type": "Type",
                    "start_date": st.column_config.DateColumn("Start", format="DD MMM YYYY"),
                    "end_date": st.column_config.DateColumn("End", format="DD MMM YYYY"),
                    "venue": "Venue",
                    "expected_attendees": st.column_config.NumberColumn("Expected"),
                    "registrations": st.column_config.NumberColumn("Registered"),
                    "budget": st.column_config.NumberColumn("Budget", format="₹%.0f"),
                    "spent": st.column_config.NumberColumn("Spent", format="₹%.0f"),
                    "status": "Status",
                },
            )
            up = int((events["status"] == "Upcoming").sum())
            done = int((events["status"] == "Completed").sum())
            st.caption(f"{len(view)} shown  |  {up} upcoming  |  {done} completed")

    with tab_add:
        with st.form("create_event_form", clear_on_submit=True):
            defaults = {"name": "", "type": "Conference", "description": "", "start": date.today() + timedelta(days=14), "end": date.today() + timedelta(days=14), "venue": "", "expected": 100, "budget": 100000.0, "status": "Upcoming"}
            values = event_form_fields("new", defaults)
            submitted = st.form_submit_button("Create event", type="primary")
        if submitted:
            if not values[0]:
                st.error("Enter an event name.")
            elif values[4] < values[3]:
                st.error("End date cannot be before the start date.")
            else:
                db.add_event(values)
                flash(f"Created {values[0]}")
                st.rerun()

    with tab_edit:
        eid, _ = pick_event("Select event", "edit_event_select", events)
        if eid is not None:
            row = events[events["id"] == eid].iloc[0]
            defaults = {
                "name": row["name"],
                "type": row["event_type"],
                "description": row["description"] or "",
                "start": row["start_date"],
                "end": row["end_date"],
                "venue": row["venue"] or "",
                "expected": int(row["expected_attendees"]),
                "budget": float(row["budget"]),
                "status": row["status"],
            }
            with st.form(f"edit_event_form_{eid}"):
                values = event_form_fields(f"edit{eid}", defaults)
                confirm = st.checkbox("Confirm deletion of this event and all its data", key=f"confirm_del_{eid}")
                b1, b2, _ = st.columns([1, 1, 4])
                update = b1.form_submit_button("Save changes", type="primary")
                delete = b2.form_submit_button("Delete event")
            if update:
                if not values[0]:
                    st.error("Enter an event name.")
                elif values[4] < values[3]:
                    st.error("End date cannot be before the start date.")
                else:
                    db.update_event(eid, values)
                    flash("Event updated")
                    st.rerun()
            if delete:
                if confirm:
                    db.delete_event(eid)
                    flash("Event deleted", "🗑️")
                    st.rerun()
                else:
                    st.warning("Tick the confirmation box before deleting.")


def page_planner():
    st.markdown(page_header("AI Event Planner", "Generate checklists, activities, resources and preparation timelines"), unsafe_allow_html=True)
    events = db.get_events()
    choice = source_selector(events, "planner_src") if not events.empty else 0
    d = event_defaults(events, choice)
    p = f"pl{choice}"
    with st.form("planner_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Event name", value=d["name"], key=f"{p}_name")
        etype = c2.selectbox("Event type", db.EVENT_TYPES, index=type_index(d["type"]), key=f"{p}_type")
        c3, c4, c5, c6 = st.columns(4)
        attendees = c3.number_input("Expected attendees", min_value=1, max_value=1000000, value=max(d["attendees"], 1), step=10, key=f"{p}_att")
        days = c4.number_input("Duration (days)", min_value=1, max_value=30, value=int(min(d["days"], 30)), key=f"{p}_days")
        budget = c5.number_input("Budget (₹)", min_value=0.0, max_value=1000000000.0, value=float(d["budget"]), step=5000.0, key=f"{p}_budget")
        start = c6.date_input("Start date", value=d["start"], key=f"{p}_start")
        venue = st.text_input("Venue", value=d["venue"], key=f"{p}_venue")
        requirements = st.text_area("Event requirements", placeholder="Theme, audience, must-have sessions, sponsors, accessibility needs...", key=f"{p}_req")
        go_btn = st.form_submit_button("Generate plan", type="primary")
    if go_btn:
        if not name.strip():
            st.error("Enter an event name.")
        else:
            with st.spinner("Gemini is planning your event..."):
                try:
                    plan = ai_engine.generate_event_plan({"name": name.strip(), "type": etype, "attendees": int(attendees), "days": int(days), "budget": float(budget), "start": start, "venue": venue, "requirements": requirements})
                    st.session_state["plan_result"] = {"name": name.strip(), "plan": plan}
                except ai_engine.AIError as exc:
                    st.error(str(exc))
    result = st.session_state.get("plan_result")
    if result:
        plan = result["plan"]
        tabs = st.tabs(["Checklist", "Activities", "Resources", "Timeline"])
        for tab, key in zip(tabs, ["checklist", "activities", "resources", "timeline"]):
            with tab:
                with card(f"plan_{key}"):
                    st.markdown(plan[key])
        full = f"# {result['name']} - Event Plan\n\n## Planning Checklist\n{plan['checklist']}\n\n## Suggested Activities\n{plan['activities']}\n\n## Required Resources\n{plan['resources']}\n\n## Preparation Timeline\n{plan['timeline']}\n"
        st.download_button("Download plan", full, file_name="event_plan.md", mime="text/markdown", type="primary")


def page_schedule():
    st.markdown(page_header("AI Schedule Generator", "Build day-wise timetables with sessions, breaks and time allocation"), unsafe_allow_html=True)
    events = db.get_events()
    choice = source_selector(events, "sched_src") if not events.empty else 0
    d = event_defaults(events, choice)
    p = f"sc{choice}"
    with st.form("schedule_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Event name", value=d["name"], key=f"{p}_name")
        etype = c2.selectbox("Event type", db.EVENT_TYPES, index=type_index(d["type"]), key=f"{p}_type")
        c3, c4, c5, c6 = st.columns(4)
        days = c3.number_input("Duration (days)", min_value=1, max_value=7, value=int(min(d["days"], 7)), key=f"{p}_days")
        day_start = c4.time_input("Daily start", value=time(9, 0), key=f"{p}_ds")
        day_end = c5.time_input("Daily end", value=time(18, 0), key=f"{p}_de")
        per_day = c6.number_input("Sessions per day", min_value=2, max_value=20, value=6, key=f"{p}_spd")
        tracks = st.text_input("Tracks or themes", placeholder="e.g. AI, Cloud, Design (leave blank for a single track)", key=f"{p}_tracks")
        breaks = st.checkbox("Include breaks and meals", value=True, key=f"{p}_breaks")
        requirements = st.text_area("Extra requirements", placeholder="Opening ceremony, panel discussion, sponsor slot...", key=f"{p}_req")
        go_btn = st.form_submit_button("Generate schedule", type="primary")
    if go_btn:
        if not name.strip():
            st.error("Enter an event name.")
        elif day_end <= day_start:
            st.error("Daily end time must be after the start time.")
        else:
            with st.spinner("Gemini is building your timetable..."):
                try:
                    sessions = ai_engine.generate_schedule({"name": name.strip(), "type": etype, "days": int(days), "day_start": day_start.strftime("%H:%M"), "day_end": day_end.strftime("%H:%M"), "sessions_per_day": int(per_day), "tracks": tracks, "breaks": breaks, "requirements": requirements})
                    df = pd.DataFrame(sessions)
                    for col in ["day", "start_time", "end_time", "title", "session_type", "location", "description"]:
                        if col not in df.columns:
                            df[col] = ""
                    df["day"] = pd.to_numeric(df["day"], errors="coerce").fillna(1).astype(int)
                    df = df.sort_values(["day", "start_time"]).reset_index(drop=True)
                    st.session_state["schedule_result"] = {"name": name.strip(), "df": df}
                except ai_engine.AIError as exc:
                    st.error(str(exc))
    result = st.session_state.get("schedule_result")
    if result:
        df = result["df"]
        day_numbers = sorted(df["day"].unique())
        tabs = st.tabs([f"Day {n}" for n in day_numbers])
        for tab, n in zip(tabs, day_numbers):
            with tab:
                with card(f"sched_day_{n}"):
                    day_df = df[df["day"] == n]
                    st.markdown(card_title(f"Day {n} Timetable", f"{len(day_df)} sessions"), unsafe_allow_html=True)
                    st.markdown("".join(session_row(r["start_time"], r["end_time"], r["title"], r["session_type"], r["location"], r["description"]) for _, r in day_df.iterrows()), unsafe_allow_html=True)
        export = df.rename(columns={"day": "Day", "start_time": "Start", "end_time": "End", "title": "Session", "session_type": "Type", "location": "Location", "description": "Description"})
        st.download_button("Download schedule (CSV)", export.to_csv(index=False).encode("utf-8"), file_name="event_schedule.csv", mime="text/csv", type="primary")


def page_budget():
    st.markdown(page_header("Budget Management", "Set budgets, record expenses and compare planned against actual spending"), unsafe_allow_html=True)
    eid, events = pick_event("Select event", "budget_event")
    if eid is None:
        return
    ev = events[events["id"] == eid].iloc[0]
    expenses = db.get_expenses(eid)
    planned = float(ev["budget"])
    spent = float(expenses["amount"].sum()) if not expenses.empty else 0.0
    remaining = planned - spent
    util = spent / planned * 100 if planned else 0

    cols = st.columns(4)
    cards = [
        ("piggy-bank-fill", "Planned Budget", money(planned), "", "allocated", "#4F7CFF"),
        ("receipt", "Total Expenses", money(spent), f"{len(expenses)}", "expense entries", "#8B5CF6"),
        ("cash-stack", "Remaining", money(remaining), "Over budget" if remaining < 0 else "On track", "", "#EF4444" if remaining < 0 else "#22C55E"),
        ("speedometer2", "Utilisation", f"{util:.1f}%", "", "of planned budget", "#F59E0B"),
    ]
    for col, args in zip(cols, cards):
        col.markdown(kpi_card(*args), unsafe_allow_html=True)
    st.progress(min(util / 100, 1.0))
    if util > 100:
        st.warning(f"Spending is {money(spent - planned)} over the planned budget.")

    st.write("")
    left, right = st.columns([1, 1.2])
    with left:
        tab_add, tab_set = st.tabs(["Add Expense", "Set Budget"])
        with tab_add:
            with st.form("expense_form", clear_on_submit=True):
                category = st.selectbox("Category", db.EXPENSE_CATEGORIES)
                description = st.text_input("Description")
                c1, c2 = st.columns(2)
                amount = c1.number_input("Amount (₹)", min_value=0.0, max_value=1000000000.0, value=0.0, step=500.0)
                when = c2.date_input("Date", value=date.today())
                add = st.form_submit_button("Add expense", type="primary")
            if add:
                if amount <= 0:
                    st.error("Enter an amount greater than zero.")
                else:
                    db.add_expense(eid, category, description.strip(), float(amount), when)
                    flash("Expense added")
                    st.rerun()
        with tab_set:
            with st.form(f"budget_form_{eid}"):
                new_budget = st.number_input("Planned budget (₹)", min_value=0.0, max_value=1000000000.0, value=planned, step=5000.0)
                save = st.form_submit_button("Save budget", type="primary")
            if save:
                db.update_budget(eid, float(new_budget))
                flash("Budget updated")
                st.rerun()
    with right:
        with card("budget_chart"):
            st.markdown(card_title("Spending by Category"), unsafe_allow_html=True)
            if expenses.empty:
                st.caption("No expenses recorded yet.")
            else:
                by_cat = expenses.groupby("category")["amount"].sum().reset_index()
                fig = go.Figure(go.Pie(labels=by_cat["category"], values=by_cat["amount"], hole=0.62, marker=dict(colors=PALETTE + ["#0EA5E9", "#14B8A6", "#A855F7"], line=dict(color="white", width=2)), textinfo="percent"))
                fig.add_annotation(text=f"<b>{money(spent)}</b><br>Spent", x=0.5, y=0.5, showarrow=False, font=dict(size=15, color="#0F172A"))
                style_fig(fig, 290)
                fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left"))
                st.plotly_chart(fig, width="stretch", key="budget_cat_chart")

    st.write("")
    with card("budget_compare"):
        st.markdown(card_title("Planned vs Actual Spending", "All events"), unsafe_allow_html=True)
        labels = events["name"].str.slice(0, 22)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=labels, y=events["budget"], name="Planned", marker_color="#C7D2FE"))
        fig.add_trace(go.Bar(x=labels, y=events["spent"], name="Actual", marker_color="#6C5CE7"))
        fig.update_layout(barmode="group", bargap=0.35)
        st.plotly_chart(style_fig(fig, 290), width="stretch", key="budget_compare_chart")

    st.markdown("#### Expense records")
    if expenses.empty:
        st.caption("No expenses recorded for this event.")
    else:
        st.dataframe(
            expenses.drop(columns=["id"]),
            hide_index=True,
            width="stretch",
            column_config={
                "category": "Category",
                "description": "Description",
                "amount": st.column_config.NumberColumn("Amount", format="₹%.2f"),
                "expense_date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
            },
        )
        labels = {int(r["id"]): f"{r['category']} - {r['description'] or 'No description'} - {money(r['amount'])}" for _, r in expenses.iterrows()}
        d1, d2 = st.columns([3, 1])
        target = d1.selectbox("Remove an expense", list(labels.keys()), format_func=labels.get, key="expense_remove")
        d2.write("")
        d2.write("")
        if d2.button("Remove", key="expense_remove_btn"):
            db.delete_expense(int(target))
            flash("Expense removed", "🗑️")
            st.rerun()


def page_attendees():
    st.markdown(page_header("Attendee Management", "Manage registrations, check-ins and attendee records"), unsafe_allow_html=True)
    eid, events = pick_event("Select event", "att_event", allow_all=True)
    if eid is None:
        return
    att = db.get_attendees(eid if eid else None)
    total = len(att)
    checked = int(att["checked_in"].sum()) if total else 0
    rate = checked / total * 100 if total else 0
    if eid:
        expected = int(events[events["id"] == eid].iloc[0]["expected_attendees"])
    else:
        expected = int(events["expected_attendees"].sum())
    fill = total / expected * 100 if expected else 0
    vips = int((att["ticket_type"] == "VIP").sum()) if total else 0

    cols = st.columns(4)
    cards = [
        ("people-fill", "Total Registrations", f"{total:,}", f"{fill:.1f}%", "of expected", "#8B5CF6"),
        ("check-circle-fill", "Checked-In", f"{checked:,}", f"{rate:.1f}%", "of registrations", "#22C55E"),
        ("hourglass-split", "Not Yet Arrived", f"{total - checked:,}", "", "awaiting check-in", "#F59E0B"),
        ("star-fill", "VIP Guests", f"{vips:,}", "", "premium tickets", "#EC4899"),
    ]
    for col, args in zip(cols, cards):
        col.markdown(kpi_card(*args), unsafe_allow_html=True)

    st.write("")
    tab_list, tab_add = st.tabs(["Attendee List", "Add Attendee"])
    with tab_list:
        if att.empty:
            st.info("No attendees registered yet.")
        else:
            f1, f2 = st.columns([3, 1])
            search = f1.text_input("Search", placeholder="Search by name or email", label_visibility="collapsed", key="att_search")
            ticket = f2.selectbox("Ticket", ["All tickets"] + db.TICKET_TYPES, label_visibility="collapsed", key="att_ticket")
            view = att[["id", "name", "email", "phone", "ticket_type", "event_name", "registered_at", "checked_in"]].copy()
            if search:
                mask = view["name"].str.contains(search, case=False, na=False) | view["email"].fillna("").str.contains(search, case=False)
                view = view[mask]
            if ticket != "All tickets":
                view = view[view["ticket_type"] == ticket]
            view["checked_in"] = view["checked_in"].astype(bool)
            view["remove"] = False
            edited = st.data_editor(
                view,
                hide_index=True,
                width="stretch",
                height=420,
                key=f"att_editor_{eid}_{search}_{ticket}",
                disabled=["name", "email", "phone", "ticket_type", "event_name", "registered_at"],
                column_config={
                    "id": None,
                    "name": "Name",
                    "email": "Email",
                    "phone": "Phone",
                    "ticket_type": "Ticket",
                    "event_name": "Event",
                    "registered_at": st.column_config.DatetimeColumn("Registered", format="DD MMM YYYY, HH:mm"),
                    "checked_in": st.column_config.CheckboxColumn("Checked in"),
                    "remove": st.column_config.CheckboxColumn("Remove"),
                },
            )
            b1, b2, _ = st.columns([1, 1, 4])
            if b1.button("Save changes", type="primary", key="att_save"):
                to_remove = edited.loc[edited["remove"], "id"].tolist()
                changed = edited[(edited["checked_in"] != view["checked_in"]) & (~edited["remove"])]
                db.set_checkins([(1 if row["checked_in"] else 0, int(row["id"])) for _, row in changed.iterrows()])
                if to_remove:
                    db.delete_attendees(to_remove)
                flash("Attendee records updated")
                st.rerun()
            export = view.drop(columns=["id", "remove"]).rename(columns={"name": "Name", "email": "Email", "phone": "Phone", "ticket_type": "Ticket", "event_name": "Event", "registered_at": "Registered", "checked_in": "Checked In"})
            b2.download_button("Export CSV", export.to_csv(index=False).encode("utf-8"), file_name="attendees.csv", mime="text/csv", key="att_export")
    with tab_add:
        add_eid, _ = pick_event("Register for event", "att_add_event", events)
        if add_eid is not None:
            with st.form("attendee_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                name = c1.text_input("Full name *")
                email = c2.text_input("Email")
                c3, c4 = st.columns(2)
                phone = c3.text_input("Phone")
                ticket_type = c4.selectbox("Ticket type", db.TICKET_TYPES)
                add = st.form_submit_button("Register attendee", type="primary")
            if add:
                if not name.strip():
                    st.error("Enter the attendee's name.")
                elif db.add_attendee(add_eid, name.strip(), email.strip(), phone.strip(), ticket_type):
                    flash(f"Registered {name.strip()}")
                    st.rerun()
                else:
                    st.error("This email is already registered for the selected event.")


def page_feedback():
    st.markdown(page_header("AI Feedback Analyzer", "Collect feedback, spot trends and generate performance reports"), unsafe_allow_html=True)
    eid, events = pick_event("Select event", "fb_event")
    if eid is None:
        return
    ev = events[events["id"] == eid].iloc[0]
    fb = db.get_feedback(eid)
    registered = len(db.get_attendees(eid))
    total = len(fb)
    avg = float(fb["rating"].mean()) if total else 0.0
    positive = int((fb["sentiment"] == "Positive").sum()) if total else 0
    negative = int((fb["sentiment"] == "Negative").sum()) if total else 0
    response_rate = min(total / registered * 100, 100) if registered else 0

    cols = st.columns(4)
    cards = [
        ("star-fill", "Average Rating", f"{avg:.2f} / 5", "", f"from {total} responses", "#F59E0B"),
        ("reply-fill", "Response Rate", f"{response_rate:.0f}%", "", "of registered attendees", "#4F7CFF"),
        ("emoji-smile-fill", "Positive", f"{positive / total * 100 if total else 0:.0f}%", f"{positive}", "responses", "#22C55E"),
        ("emoji-frown-fill", "Negative", f"{negative / total * 100 if total else 0:.0f}%", f"{negative}", "responses", "#EF4444"),
    ]
    for col, args in zip(cols, cards):
        col.markdown(kpi_card(*args), unsafe_allow_html=True)

    st.write("")
    tab_stats, tab_collect, tab_ai = st.tabs(["Analytics", "Collect Feedback", "AI Analysis and Report"])

    with tab_stats:
        if fb.empty:
            st.info("No feedback collected for this event yet.")
        else:
            c1, c2, c3 = st.columns(3)
            with c1:
                with card("fb_dist"):
                    st.markdown(card_title("Rating Distribution"), unsafe_allow_html=True)
                    dist = fb["rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
                    fig = go.Figure(go.Bar(x=[f"{i} star" for i in dist.index], y=dist.values, marker_color=["#EF4444", "#F97316", "#F59E0B", "#84CC16", "#22C55E"]))
                    st.plotly_chart(style_fig(fig, 260, legend=False), width="stretch", key="fb_dist_chart")
            with c2:
                with card("fb_sent"):
                    st.markdown(card_title("Sentiment Split"), unsafe_allow_html=True)
                    sent = fb["sentiment"].value_counts()
                    colors = {"Positive": "#22C55E", "Neutral": "#F59E0B", "Negative": "#EF4444"}
                    fig = go.Figure(go.Pie(labels=list(sent.index), values=list(sent.values), hole=0.65, marker=dict(colors=[colors[s] for s in sent.index], line=dict(color="white", width=2)), textinfo="percent"))
                    style_fig(fig, 260)
                    fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left"))
                    st.plotly_chart(fig, width="stretch", key="fb_sent_chart")
            with c3:
                with card("fb_trend"):
                    st.markdown(card_title("Rating Trend", "Average rating per day"), unsafe_allow_html=True)
                    trend = fb.assign(day=pd.to_datetime(fb["created_at"]).dt.normalize()).groupby("day")["rating"].mean().reset_index()
                    fig = go.Figure(go.Scatter(x=trend["day"], y=trend["rating"], mode="lines+markers", line=dict(color="#6C5CE7", width=2.5, shape="spline"), fill="tozeroy", fillcolor="rgba(108,92,231,0.10)"))
                    fig.update_yaxes(range=[0, 5])
                    st.plotly_chart(style_fig(fig, 260, legend=False), width="stretch", key="fb_trend_chart")
            st.markdown("#### All feedback")
            st.dataframe(
                fb.drop(columns=["id"]),
                hide_index=True,
                width="stretch",
                column_config={
                    "attendee_name": "Attendee",
                    "rating": st.column_config.NumberColumn("Rating", format="%d ★"),
                    "comment": "Comment",
                    "sentiment": "Sentiment",
                    "created_at": st.column_config.DatetimeColumn("Submitted", format="DD MMM YYYY, HH:mm"),
                },
            )

    with tab_collect:
        with st.form(f"feedback_form_{eid}", clear_on_submit=True):
            c1, c2 = st.columns([2, 1])
            attendee = c1.text_input("Attendee name", placeholder="Leave blank for anonymous")
            rating = c2.select_slider("Rating", options=[1, 2, 3, 4, 5], value=4)
            comment = st.text_area("Comment", placeholder="What did you like, and what could be better?")
            add = st.form_submit_button("Submit feedback", type="primary")
        if add:
            db.add_feedback(eid, attendee.strip(), rating, comment.strip())
            flash("Feedback recorded")
            st.rerun()

    with tab_ai:
        if fb.empty:
            st.info("Collect some feedback first, then Gemini can analyse it.")
        else:
            key = f"fb_ai_{eid}"
            if st.button("Analyse feedback with Gemini", type="primary", key=f"fb_btn_{eid}"):
                stats = {
                    "event": ev["name"],
                    "type": ev["event_type"],
                    "date": str(ev["start_date"]),
                    "venue": ev["venue"],
                    "registrations": registered,
                    "expected_attendees": int(ev["expected_attendees"]),
                    "budget_inr": float(ev["budget"]),
                    "spent_inr": float(ev["spent"]),
                    "feedback_responses": total,
                    "average_rating": round(avg, 2),
                    "positive": positive,
                    "neutral": int((fb["sentiment"] == "Neutral").sum()),
                    "negative": negative,
                    "response_rate_percent": round(response_rate, 1),
                }
                comments = [(int(r["rating"]), r["comment"]) for _, r in fb.iterrows() if r["comment"]]
                with st.spinner("Gemini is analysing the feedback..."):
                    try:
                        st.session_state[key] = ai_engine.analyze_feedback(ev["name"], stats, comments)
                    except ai_engine.AIError as exc:
                        st.error(str(exc))
            res = st.session_state.get(key)
            if res:
                with card("fb_summary"):
                    st.markdown(card_title("Overall Summary"), unsafe_allow_html=True)
                    st.write(res["summary"])
                a, b, c = st.columns(3)
                a.markdown(card_title("What attendees liked") + list_cards(res["positives"], "good"), unsafe_allow_html=True)
                b.markdown(card_title("Common complaints") + list_cards(res["complaints"], "bad"), unsafe_allow_html=True)
                c.markdown(card_title("Suggested improvements") + list_cards(res["suggestions"], "tip"), unsafe_allow_html=True)
                with card("fb_report"):
                    st.markdown(card_title("Event Performance Report"), unsafe_allow_html=True)
                    st.markdown(res["report"])
                st.download_button("Download report", f"# {ev['name']} - Performance Report\n\n{res['report']}\n", file_name="event_performance_report.md", mime="text/markdown", type="primary")


PAGES = {
    "Dashboard": page_dashboard,
    "Events": page_events,
    "AI Planner": page_planner,
    "AI Schedule": page_schedule,
    "Budget": page_budget,
    "Attendees": page_attendees,
    "Feedback": page_feedback,
}

with st.sidebar:
    st.markdown(brand(), unsafe_allow_html=True)
    selected = option_menu(
        None,
        list(PAGES.keys()),
        icons=["grid-1x2-fill", "calendar-event", "stars", "clock-history", "wallet2", "people", "chat-square-heart"],
        default_index=0,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "icon": {"font-size": "16px"},
            "nav-link": {"font-size": "14px", "font-weight": "500", "color": "#334155", "border-radius": "10px", "margin": "3px 0", "padding": "10px 14px", "--hover-color": "#EEF0FF"},
            "nav-link-selected": {"background": "linear-gradient(135deg, #7C6CF0, #5B4BDB)", "color": "white", "font-weight": "600"},
        },
    )
    st.markdown(promo(), unsafe_allow_html=True)
    with st.expander("Database tools"):
        if st.button("Load sample data", key="seed_sidebar"):
            if db.seed_sample_data():
                flash("Sample data loaded")
                st.rerun()
            else:
                st.info("Sample data loads only into an empty database.")

if "_flash" in st.session_state:
    message, icon = st.session_state.pop("_flash")
    st.toast(message, icon=icon)

PAGES[selected]()
