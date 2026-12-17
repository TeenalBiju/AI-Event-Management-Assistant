import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent / ".env")


class AIError(Exception):
    pass


def _client():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key.startswith("your_"):
        raise AIError("Gemini API key missing. Add GEMINI_API_KEY to the .env file and restart the app.")
    return genai.Client(api_key=key)


def _generate_json(prompt):
    client = _client()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.6),
        )
    except Exception as exc:
        raise AIError(f"Gemini request failed: {exc}") from exc
    text = (response.text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIError("Gemini returned an unreadable response. Please try again.") from exc


def _as_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, dict):
                lines.append("- " + "; ".join(f"{k}: {v}" for k, v in item.items()))
            else:
                lines.append(f"- {item}")
        return "\n".join(lines)
    if isinstance(value, dict):
        return "\n".join(f"**{k}**\n{_as_text(v)}\n" for k, v in value.items())
    return str(value)


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def generate_event_plan(details):
    prompt = f"""You are an expert event planner. Create a practical, detailed plan for this event.

Event name: {details['name']}
Event type: {details['type']}
Expected attendees: {details['attendees']}
Duration: {details['days']} day(s)
Start date: {details['start']}
Budget: INR {details['budget']:,.0f}
Venue: {details['venue'] or 'Not decided'}
Extra requirements: {details['requirements'] or 'None'}

Return a JSON object with exactly these keys: "checklist", "activities", "resources", "timeline".
Each value must be a markdown string.
- checklist: planning checklist grouped by phase (bold phase headings, bullet items).
- activities: 8 to 12 suggested activities or sessions suited to this event, each with a one-line reason.
- resources: required resources grouped by category (Venue, Technology, Staffing, Catering, Marketing, Logistics), with sensible quantities for the attendee count.
- timeline: a markdown table with columns Timeframe | Milestone | Owner, running from early preparation through post-event follow-up, scaled to the time left before the start date."""
    data = _generate_json(prompt)
    if not isinstance(data, dict):
        raise AIError("Gemini returned an unexpected format. Please try again.")
    return {key: _as_text(data.get(key)) for key in ("checklist", "activities", "resources", "timeline")}


def generate_schedule(details):
    prompt = f"""You are an expert event programmer. Build a day-wise schedule.

Event name: {details['name']}
Event type: {details['type']}
Number of days: {details['days']}
Daily start time: {details['day_start']}
Daily end time: {details['day_end']}
Sessions per day (approximate): {details['sessions_per_day']}
Parallel tracks / themes: {details['tracks'] or 'Single track'}
Include breaks and meals: {'yes' if details['breaks'] else 'no'}
Extra requirements: {details['requirements'] or 'None'}

Return a JSON array. Each element is an object with keys:
"day" (integer starting at 1), "start_time" (HH:MM, 24-hour), "end_time" (HH:MM, 24-hour), "title", "session_type" (one of Registration, Keynote, Talk, Workshop, Panel, Networking, Break, Closing), "location", "description" (max 20 words).
Cover every day, keep sessions in chronological order, avoid overlaps on the same track, and stay within the daily start and end times."""
    data = _generate_json(prompt)
    if isinstance(data, dict):
        data = data.get("sessions") or next((v for v in data.values() if isinstance(v, list)), [])
    if not isinstance(data, list) or not data:
        raise AIError("Gemini returned an unexpected format. Please try again.")
    return data


def analyze_feedback(event_name, stats, comments):
    sample = "\n".join(f"- ({rating}/5) {text}" for rating, text in comments[:150] if text)
    prompt = f"""You are an event analytics expert. Analyse attendee feedback for the event "{event_name}".

Statistics:
{json.dumps(stats, indent=2, default=str)}

Feedback comments:
{sample or 'No written comments were provided.'}

Return a JSON object with exactly these keys:
"summary": 3 to 4 sentence overall summary,
"positives": list of the main things attendees liked,
"complaints": list of the most common complaints, most frequent first,
"suggestions": list of concrete improvements for the next event,
"report": a complete event performance report in markdown with sections Overview, Attendance, Budget, Feedback Highlights, Issues and Recommendations."""
    data = _generate_json(prompt)
    if not isinstance(data, dict):
        raise AIError("Gemini returned an unexpected format. Please try again.")
    return {
        "summary": _as_text(data.get("summary")),
        "positives": _as_list(data.get("positives")),
        "complaints": _as_list(data.get("complaints")),
        "suggestions": _as_list(data.get("suggestions")),
        "report": _as_text(data.get("report")),
    }
