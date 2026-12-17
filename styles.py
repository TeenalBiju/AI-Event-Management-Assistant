import html

import streamlit as st

PALETTE = ["#6C5CE7", "#22C55E", "#F59E0B", "#3B82F6", "#EC4899", "#94A3B8"]

TYPE_COLORS = {
    "Registration": "#0EA5E9",
    "Keynote": "#6C5CE7",
    "Talk": "#3B82F6",
    "Workshop": "#F59E0B",
    "Panel": "#EC4899",
    "Networking": "#22C55E",
    "Break": "#94A3B8",
    "Closing": "#EF4444",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
@import url('https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css');

html, body, .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: #F4F6FB; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; padding-bottom: 2.5rem; max-width: 1500px; }

section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E8EBF3; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }

.brand { display: flex; align-items: center; gap: 12px; padding: 4px 6px 18px 6px; }
.brand-logo { width: 42px; height: 42px; border-radius: 12px; background: linear-gradient(135deg, #7C6CF0, #5B4BDB); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 20px; box-shadow: 0 8px 18px rgba(108, 92, 231, 0.35); }
.brand-name { font-size: 15px; font-weight: 700; color: #0F172A; line-height: 1.2; }
.brand-sub { font-size: 12px; color: #64748B; }

.promo { margin-top: 18px; border-radius: 16px; padding: 18px; text-align: center; color: #fff; background: linear-gradient(160deg, #5B6CF0 0%, #6C4BE0 100%); box-shadow: 0 10px 22px rgba(91, 75, 219, 0.28); }
.promo i { font-size: 26px; color: #FCD34D; }
.promo-title { font-size: 14px; font-weight: 600; margin-top: 6px; line-height: 1.35; }
.promo-sub { font-size: 12px; opacity: 0.85; margin-top: 4px; }

.page-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }
.page-title { font-size: 26px; font-weight: 700; color: #0F172A; letter-spacing: -0.3px; }
.page-sub { font-size: 14px; color: #64748B; margin-top: 2px; }
.page-chip { background: #fff; border: 1px solid #E4E7F1; border-radius: 999px; padding: 8px 16px; font-size: 13px; font-weight: 500; color: #5B4BDB; display: flex; align-items: center; gap: 8px; }

.kpi { display: flex; align-items: center; gap: 16px; background: #fff; border: 1px solid #EEF0F6; border-radius: 18px; padding: 20px 22px; box-shadow: 0 2px 12px rgba(30, 41, 90, 0.05); height: 100%; }
.kpi-icon { width: 54px; height: 54px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 23px; flex-shrink: 0; }
.kpi-label { font-size: 13px; color: #64748B; font-weight: 500; }
.kpi-value { font-size: 27px; font-weight: 700; color: #0F172A; line-height: 1.25; }
.kpi-sub { font-size: 12px; color: #64748B; }
.kpi-delta { color: #16A34A; font-weight: 600; }

[class*="st-key-card_"] { background: #fff; border: 1px solid #EEF0F6; border-radius: 18px; padding: 18px 20px; box-shadow: 0 2px 12px rgba(30, 41, 90, 0.05); }
.card-title { font-size: 16px; font-weight: 600; color: #0F172A; margin-bottom: 6px; }
.card-sub { font-size: 12px; color: #64748B; margin-bottom: 8px; }

.ev-item { display: flex; align-items: center; gap: 12px; padding: 11px 0; border-bottom: 1px solid #F1F3F9; }
.ev-item:last-child { border-bottom: none; }
.ev-icon { width: 40px; height: 40px; border-radius: 11px; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 17px; flex-shrink: 0; }
.ev-main { flex: 1; min-width: 0; }
.ev-title { font-size: 14px; font-weight: 600; color: #0F172A; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ev-sub { font-size: 12px; color: #64748B; }
.ev-time { font-size: 12px; font-weight: 600; color: #334155; text-align: right; white-space: nowrap; }

.avatar { width: 34px; height: 34px; border-radius: 50%; background: #EEF0FF; color: #5B4BDB; display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 13px; flex-shrink: 0; }
.badge { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 600; background: #EEF0FF; color: #5B4BDB; }
.badge.vip { background: #FEF3C7; color: #B45309; }
.badge.student { background: #DCFCE7; color: #15803D; }
.badge.speaker { background: #FCE7F3; color: #BE185D; }
.badge.sponsor { background: #E0F2FE; color: #0369A1; }

.strip { display: flex; flex-wrap: wrap; gap: 28px; background: #fff; border: 1px solid #EEF0F6; border-radius: 18px; padding: 16px 24px; box-shadow: 0 2px 12px rgba(30, 41, 90, 0.05); margin-top: 6px; }
.strip-item { display: flex; align-items: center; gap: 12px; }
.strip-item i { font-size: 20px; color: #6C5CE7; }
.strip-label { font-size: 12px; color: #64748B; }
.strip-value { font-size: 14px; font-weight: 600; color: #0F172A; }

.session { display: flex; gap: 16px; padding: 14px 0; border-bottom: 1px solid #F1F3F9; }
.session:last-child { border-bottom: none; }
.session-time { width: 110px; font-size: 13px; font-weight: 600; color: #334155; flex-shrink: 0; }
.session-bar { width: 4px; border-radius: 4px; flex-shrink: 0; }
.session-title { font-size: 14px; font-weight: 600; color: #0F172A; }
.session-meta { font-size: 12px; color: #64748B; margin-top: 2px; }
.session-desc { font-size: 13px; color: #475569; margin-top: 4px; }

.list-card { background: #F8FAFF; border: 1px solid #E8ECF8; border-radius: 12px; padding: 10px 14px; margin-bottom: 8px; font-size: 13px; color: #334155; }
.list-card.good { background: #F0FDF4; border-color: #DCFCE7; }
.list-card.bad { background: #FEF2F2; border-color: #FEE2E2; }
.list-card.tip { background: #FFFBEB; border-color: #FEF3C7; }

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, #7C6CF0, #5B4BDB); border: none; color: #fff; border-radius: 10px; font-weight: 600; padding: 0.5rem 1.3rem; box-shadow: 0 6px 14px rgba(108, 92, 231, 0.3);
}
button[data-testid="stBaseButton-secondary"], button[data-testid="stBaseButton-secondaryFormSubmit"] { border-radius: 10px; font-weight: 500; }

.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #E5E7EB; }
.stTabs [data-baseweb="tab"] { font-weight: 500; padding: 8px 16px; }
.stTabs [aria-selected="true"] { color: #5B4BDB; font-weight: 600; }

div[data-baseweb="input"] > div, div[data-baseweb="select"] > div, div[data-baseweb="textarea"] { border-radius: 10px; }
[data-testid="stForm"] { background: #fff; border: 1px solid #EEF0F6; border-radius: 18px; padding: 22px; box-shadow: 0 2px 12px rgba(30, 41, 90, 0.05); }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border-radius: 12px; overflow: hidden; border: 1px solid #EEF0F6; }
[data-testid="stPlotlyChart"] { margin-top: -6px; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value):
    return html.escape("" if value is None else str(value))


def brand():
    return (
        '<div class="brand"><div class="brand-logo"><i class="bi bi-calendar-check-fill"></i></div>'
        '<div><div class="brand-name">Event Management</div><div class="brand-sub">AI Assistant</div></div></div>'
    )


def promo():
    return (
        '<div class="promo"><i class="bi bi-trophy-fill"></i>'
        '<div class="promo-title">Make Your Event<br>A Big Success!</div>'
        '<div class="promo-sub">Plan smarter with Gemini AI</div></div>'
    )


def page_header(title, subtitle):
    return (
        f'<div class="page-head"><div><div class="page-title">{esc(title)}</div><div class="page-sub">{esc(subtitle)}</div></div>'
        '<div class="page-chip"><i class="bi bi-stars"></i> Powered by Gemini</div></div>'
    )


def kpi_card(icon, label, value, delta, sub, color):
    return (
        f'<div class="kpi"><div class="kpi-icon" style="background:{color};box-shadow:0 8px 18px {color}55"><i class="bi bi-{icon}"></i></div>'
        f'<div><div class="kpi-label">{esc(label)}</div><div class="kpi-value">{esc(value)}</div>'
        f'<div class="kpi-sub"><span class="kpi-delta">{esc(delta)}</span> {esc(sub)}</div></div></div>'
    )


def card_title(title, sub=""):
    out = f'<div class="card-title">{esc(title)}</div>'
    if sub:
        out += f'<div class="card-sub">{esc(sub)}</div>'
    return out


def event_item(icon, color, title, subtitle, right_top, right_bottom=""):
    return (
        f'<div class="ev-item"><div class="ev-icon" style="background:{color}"><i class="bi bi-{icon}"></i></div>'
        f'<div class="ev-main"><div class="ev-title">{esc(title)}</div><div class="ev-sub">{esc(subtitle)}</div></div>'
        f'<div class="ev-time">{esc(right_top)}<br><span style="font-weight:400;color:#64748B">{esc(right_bottom)}</span></div></div>'
    )


def reg_row(name, event, ticket, when):
    initials = "".join(part[0] for part in str(name).split()[:2]).upper() or "?"
    badge_class = str(ticket).lower() if str(ticket).lower() in ("vip", "student", "speaker", "sponsor") else ""
    return (
        f'<div class="ev-item"><div class="avatar">{esc(initials)}</div>'
        f'<div class="ev-main"><div class="ev-title">{esc(name)}</div><div class="ev-sub">{esc(event)}</div></div>'
        f'<div class="ev-time"><span class="badge {badge_class}">{esc(ticket)}</span><br>'
        f'<span style="font-weight:400;color:#64748B">{esc(when)}</span></div></div>'
    )


def info_strip(items):
    parts = "".join(
        f'<div class="strip-item"><i class="bi bi-{icon}"></i><div><div class="strip-label">{esc(label)}</div><div class="strip-value">{esc(value)}</div></div></div>'
        for icon, label, value in items
    )
    return f'<div class="strip">{parts}</div>'


def session_row(start, end, title, session_type, location, description):
    color = TYPE_COLORS.get(session_type, "#6C5CE7")
    return (
        f'<div class="session"><div class="session-time">{esc(start)} - {esc(end)}</div>'
        f'<div class="session-bar" style="background:{color}"></div>'
        f'<div><div class="session-title">{esc(title)}</div>'
        f'<div class="session-meta"><span class="badge" style="background:{color}22;color:{color}">{esc(session_type)}</span> &nbsp;{esc(location)}</div>'
        f'<div class="session-desc">{esc(description)}</div></div></div>'
    )


def list_cards(items, kind):
    return "".join(f'<div class="list-card {kind}">{esc(item)}</div>' for item in items)
