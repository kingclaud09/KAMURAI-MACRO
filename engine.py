"""Kamurai Capital sentiment tracker - data engine.

Pulls the numbers, decides Up / Down / Flat, and writes data.json for the website.
Run:  python engine.py
Keys: FRED_API_KEY (required), EIA_API_KEY (oil and gas only).
"""
import csv
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone

import requests

from events import EVENTS, INDICES, SECTIONS

HERE = os.path.dirname(os.path.abspath(__file__))
FRED = "https://api.stlouisfed.org/fred/"
TREASURY = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"
            "v1/accounting/od/auctions_query")
EIA = "https://api.eia.gov/v2/seriesid/"
FF = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
TODAY = date.today()
WARNINGS = []


def path(name):
    return os.path.join(HERE, name)


def load_env():
    """Read a local .env file (only used when running on your own PC)."""
    if os.path.exists(path(".env")):
        for line in open(path(".env"), encoding="utf-8-sig"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class FetchError(Exception):
    """Never carries the request URL, because the URL holds your API key."""


def get_json(url, params=None, tries=3):
    reason = "no response"
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, timeout=30,
                             headers={"User-Agent": "kamurai-tracker/1.0"})
            if r.status_code == 200:
                return r.json()
            reason = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        except (requests.RequestException, ValueError) as e:
            reason = type(e).__name__
        time.sleep(2 * (attempt + 1))
    raise FetchError(reason)


def d(s):
    return datetime.strptime(s[:10], "%Y-%m-%d").date()


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ sources
_cache = {}


def fred(endpoint, **params):
    params.update(api_key=os.environ["FRED_API_KEY"], file_type="json")
    key = (endpoint, tuple(sorted((k, v) for k, v in params.items())))
    if key not in _cache:
        _cache[key] = get_json(FRED + endpoint, params)
        time.sleep(0.6)  # FRED allows about 120 calls a minute
    return _cache[key]


def fred_series(series):
    start = (TODAY - timedelta(days=365 * 4)).isoformat()
    obs = fred("series/observations", series_id=series, observation_start=start)["observations"]
    return [(d(o["date"]), num(o["value"])) for o in obs if num(o["value"]) is not None]


def fred_vintages(series):
    """Every version of every value, with the dates each version was live."""
    start = (TODAY - timedelta(days=365 * 3)).isoformat()
    return fred("series/observations", series_id=series, realtime_start=start,
                realtime_end="9999-12-31", observation_start=start)["observations"]


def dot_plot(records):
    year = TODAY.year + 1
    rows = sorted((o for o in records if d(o["date"]).year == year and num(o["value"]) is not None),
                  key=lambda o: o["realtime_start"])
    out = []
    for o in rows:
        v = num(o["value"])
        if not out or out[-1][1] != v:
            out.append((d(o["realtime_start"]), v))
    return out


def gdpnow(records):
    rows = [o for o in records if num(o["value"]) is not None]
    if not rows:
        return []
    quarter = max(o["date"] for o in rows)
    rows = sorted((o for o in rows if o["date"] == quarter), key=lambda o: o["realtime_start"])
    return [(d(o["realtime_start"]), num(o["value"])) for o in rows]


def gdp_estimates(series, which):
    """which = 0 advance, 1 second, 2 final. One point per quarter."""
    records = fred_vintages(series)
    releases = sorted(d(x) for x in fred("series/vintagedates", series_id=series,
                                         sort_order="desc", limit=80)["vintage_dates"])
    by_quarter = {}
    for o in records:
        by_quarter.setdefault(d(o["date"]), []).append(o)
    out = []
    for q in sorted(by_quarter):
        rows = by_quarter[q]
        next_q = date(q.year + (q.month + 2) // 12, (q.month + 2) % 12 + 1, 1)
        first_seen = min(d(o["realtime_start"]) for o in rows)
        # skip quarters whose first release is older than the history we asked for
        if first_seen > next_q + timedelta(days=150):
            continue
        dates = [r for r in releases if r >= max(next_q, first_seen) and r <= next_q + timedelta(days=130)]
        if len(dates) <= which:
            continue
        when = dates[which].isoformat()
        for o in rows:
            if o["realtime_start"] <= when <= o["realtime_end"] and num(o["value"]) is not None:
                out.append((q, num(o["value"])))
                break
    return out


def auctions(term):
    data = get_json(TREASURY, {
        "filter": f"original_security_term:eq:{term}",
        "sort": "-auction_date",
        "page[size]": 40,
    })["data"]
    out = {}
    for row in data:
        if row.get("inflation_index_security") == "Yes" or row.get("floating_rate") == "Yes":
            continue
        v = num(row.get("high_yield"))
        if v is not None:
            out[d(row["auction_date"])] = v
    return sorted(out.items())


def eia_series(series):
    key = os.environ.get("EIA_API_KEY")
    if not key:
        raise FetchError("add your EIA_API_KEY secret")
    rows = get_json(EIA + series, {"api_key": key})["response"]["data"]
    out = [(d(r["period"]), num(r.get("value"))) for r in rows]
    return sorted((a, b) for a, b in out if b is not None)[-160:]


# ------------------------------------------------------------------ maths
def months(a):
    return a.year * 12 + a.month


def transform(points, calc, scale):
    out = []
    if calc == "yoy":
        by = {months(a): v for a, v in points}
        out = [(a, (v / by[months(a) - 12] - 1) * 100) for a, v in points if by.get(months(a) - 12)]
    elif calc in ("mom", "diff"):
        for (a0, v0), (a1, v1) in zip(points, points[1:]):
            if months(a1) - months(a0) != 1:
                continue  # never compare across a gap in the data
            if calc == "mom" and v0:
                out.append((a1, (v1 / v0 - 1) * 100))
            elif calc == "diff":
                out.append((a1, (v1 - v0) * scale))
    elif calc == "wdiff":
        out = [(a1, (v1 - v0) * scale) for (a0, v0), (a1, v1) in zip(points, points[1:])
               if (a1 - a0).days <= 10]
    else:
        out = [(a, v * scale) for a, v in points]
    return out


# ------------------------------------------------------------------ manual entries
TONES = {"hawkish": 1, "neutral": 0, "dovish": -1, "raised": 1, "unchanged": 0,
         "lowered": -1, "up": 1, "flat": 0, "down": -1}


def parse_day(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s.strip(), fmt).date()
        except ValueError:
            pass
    return None


def read_manual():
    """manual.csv -> {event_id: {date: text}}. Bad lines are reported, not fatal."""
    ids = {e["id"]: e for e in EVENTS}
    out = {}
    if not os.path.exists(path("manual.csv")):
        return out
    with open(path("manual.csv"), encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.reader(f), 1):
            if not row or not row[0].strip() or row[0].strip().startswith("#"):
                continue
            row = [c.strip() for c in row]
            if row[0].lower() == "event":
                continue
            eid = row[0].lower()
            if eid not in ids:
                WARNINGS.append(f"manual.csv line {n}: unknown event '{eid}'")
                continue
            if len(row) != 3 or not row[2]:
                WARNINGS.append(f"manual.csv line {n}: need exactly event,date,actual "
                                f"(no commas inside the number)")
                continue
            day = parse_day(row[1])
            if not day:
                WARNINGS.append(f"manual.csv line {n}: date must look like 2027-01-31")
                continue
            e = ids[eid]
            text = row[2]
            if e["rule"] == "tone":
                if e["unit"] == "tone" and text.lower() not in TONES:
                    WARNINGS.append(f"manual.csv line {n}: '{text}' is not a word I know")
                    continue
            elif parse_number(text) is None:
                WARNINGS.append(f"manual.csv line {n}: '{text}' is not a number")
                continue
            out.setdefault(eid, {})[day] = text
    return out


def parse_number(text):
    m = re.fullmatch(r"([+-]?)\$?([+-]?\d+(?:\.\d+)?)\s*(?:%|[KkMmBbTt]|bbl|Bcf)?", text.strip())
    if not m:
        return None
    v = float(m.group(2))
    return -v if m.group(1) == "-" else v


# ------------------------------------------------------------------ display
def fmt(v, e):
    u, dp = e["unit"], e["dp"]
    if u == "$":
        return f"${v:,.{dp}f}"
    s = f"{v:,.{dp}f}"
    if s.startswith("-") and not s.strip("-0.,"):
        s = s[1:]
    if u.startswith("%"):
        return f"{s}{u}"
    if u.endswith("$"):
        return f"{'-' if v < 0 else ''}${s.lstrip('-')}{u[0]}"
    if u in ("K", "M"):
        return s + u
    return f"{s} {u}".strip()


def label(day, freq):
    if freq == "q":
        return f"Q{(day.month - 1) // 3 + 1} {day.year}"
    if freq == "m":
        return day.strftime("%b %Y")
    return f"{day.day} {day.strftime('%b %Y')}"


def decide(points, e):
    """Return (arrow, sentence). points are (date, value), oldest first."""
    rule = e["rule"]
    vals = [v for _, v in points]
    if not vals:
        return None, ""
    latest = vals[-1]
    if rule == "last":
        for i in range(len(vals) - 2, -1, -1):
            if vals[i] != latest:
                arrow = "up" if latest > vals[i] else "down"
                return arrow, (f"Last move: {fmt(vals[i], e)} to {fmt(latest, e)} "
                               f"on {label(points[i + 1][0], 'd')}")
        return "flat", "No change in the data window"
    if rule == "wk4":
        if len(vals) < 8:
            return None, f"Needs 8 weeks of history ({len(vals)} so far)"
        now, base = sum(vals[-4:]) / 4, sum(vals[-8:-4]) / 4
        text = f"Last 4 weeks average {fmt(now, e)} vs previous 4 weeks {fmt(base, e)}"
    elif len(vals) < 2:
        return None, "Needs at least 2 readings for an arrow"
    elif rule == "avg3":
        prior = vals[-4:-1]
        now, base = latest, sum(prior) / len(prior)
        word = "readings" if len(prior) > 1 else "reading"
        text = f"Latest {fmt(now, e)} vs average of the previous {len(prior)} {word} {fmt(base, e)}"
    else:  # prev
        now, base = latest, vals[-2]
        text = f"Latest {fmt(now, e)} vs previous {fmt(base, e)}"
    diff = round(now - base, 6)
    if abs(diff) <= e["flat"]:
        return "flat", text
    return ("up" if diff > 0 else "down"), text


def build_event(e, manual):
    out = {k: e[k] for k in ("id", "name", "section", "red")}
    out.update(value=None, arrow=None, compare="", date=None, history=[], error=None,
               manual=e["kind"] == "manual", forecasts=[], freq=e["freq"], iso=None)
    points = []
    try:
        if e["kind"] == "fred":
            raw = fred_series(e["series"])
            scale = e["scale"]
            if e["id"] == "consumer_credit" and raw:
                scale = 0.001 if raw[-1][1] > 100000 else 1.0  # millions or billions
            points = transform(raw, e["calc"], scale)
        elif e["kind"] == "vintage":
            rec = fred_vintages(e["series"])
            points = dot_plot(rec) if e["id"] == "dot_plot" else gdpnow(rec)
        elif e["kind"] == "gdp":
            points = gdp_estimates(e["series"], int(e["calc"]))
        elif e["kind"] == "eia":
            points = transform(eia_series(e["series"]), e["calc"], e["scale"])
        elif e["kind"] == "auction":
            points = auctions(e["series"])
    except FetchError as err:
        out["error"] = f"Fetch failed: {err}"
    except (KeyError, ValueError, TypeError, AttributeError) as err:
        out["error"] = f"Unexpected data ({type(err).__name__})"

    typed = manual.get(e["id"], {})
    if e["rule"] == "tone":
        items = sorted(typed.items())
        if items:
            day, text = items[-1]
            out["iso"] = day.isoformat()
            out.update(value=text.capitalize(), date=label(day, "d"))
            score = TONES.get(text.lower())
            if e["unit"] == "tone" and score is not None:
                out["arrow"] = {1: "up", -1: "down", 0: "flat"}[score]
                out["compare"] = "Arrow shows the tone of the latest entry"
            out["history"] = [{"date": label(a, "d"), "text": t.capitalize(),
                               "value": TONES.get(t.lower())} for a, t in items[-12:]]
        return out

    # typed numbers: the whole history for manual events; for automatic ones only
    # periods newer than what the source has published
    newest = points[-1][0] if points else None
    extra = [(a, parse_number(t)) for a, t in typed.items() if newest is None or a > newest]
    if extra:
        points = sorted(points + extra)
        if e["kind"] != "manual":
            out["manual"] = True
    if points:
        day, latest = points[-1]
        out["value"] = fmt(latest, e)
        out["iso"] = day.isoformat()
        out["date"] = label(day, e["freq"])
        out["arrow"], out["compare"] = decide(points, e)
        if e["rule"] == "last":  # show the change points, not every day
            shown = [points[0]] + [p for q, p in zip(points, points[1:]) if p[1] != q[1]]
            if shown[-1] != points[-1]:
                shown.append(points[-1])
        else:
            shown = points
        out["history"] = [{"date": label(a, e["freq"]), "value": round(v, 4), "text": fmt(v, e)}
                          for a, v in shown[-24:]]
    return out


# ------------------------------------------------------------------ forecasts
def update_forecasts():
    """Forex Factory only publishes the current week, so keep what we have seen."""
    saved = {}
    if os.path.exists(path("forecasts.json")):
        try:
            saved = json.load(open(path("forecasts.json"), encoding="utf-8"))
        except ValueError:
            WARNINGS.append("forecasts.json was unreadable and has been restarted")
    by_title = {t.lower(): e["id"] for e in EVENTS for t in e["ff"]}
    week = []
    try:
        for row in get_json(FF):
            if row.get("country") != "USD":
                continue
            title = row.get("title", "")
            item = {"when": row.get("date", ""), "title": title,
                    "impact": row.get("impact", ""), "forecast": row.get("forecast", ""),
                    "previous": row.get("previous", ""), "event": by_title.get(title.lower())}
            week.append(item)
            if item["event"]:
                saved[f"{item['when'][:10]}|{title}"] = item
    except (FetchError, AttributeError, TypeError) as err:
        WARNINGS.append(f"Forex Factory calendar not loaded ({err})")
        now = datetime.now(timezone.utc)
        week = [i for i in saved.values() if i["when"][:10] >= (now - timedelta(days=now.weekday())).date().isoformat()]
    cutoff = (TODAY - timedelta(days=500)).isoformat()
    saved = {k: v for k, v in sorted(saved.items()) if k[:10] >= cutoff}
    with open(path("forecasts.json"), "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=1)
    return saved, sorted(week, key=lambda i: i["when"])


def build_indices():
    out = []
    for name, series in INDICES:
        item = {"name": name, "close": None, "change": None, "date": None}
        try:
            pts = fred_series(series)
            if len(pts) > 1:
                (_, prev), (day, last) = pts[-2], pts[-1]
                item.update(close=f"{last:,.0f}", change=round((last / prev - 1) * 100, 2),
                            date=label(day, "d"))
        except (FetchError, KeyError) as err:
            WARNINGS.append(f"{name} not loaded ({err})")
        out.append(item)
    return out


def main():
    load_env()
    offline = "--offline" in sys.argv
    if not offline and not os.environ.get("FRED_API_KEY"):
        sys.exit("FRED_API_KEY is missing. GitHub: Settings > Secrets and variables > Actions.")
    manual = read_manual()

    if offline:  # builds the empty starter file, no internet needed
        for e in EVENTS:
            e["kind"] = "manual"
        saved, week, indices = {}, [], [{"name": n, "close": None, "change": None, "date": None}
                                        for n, _ in INDICES]
    else:
        indices = build_indices()
        saved, week = update_forecasts()

    events = []
    for e in EVENTS:
        item = build_event(e, manual)
        hits = [v for v in saved.values() if v.get("event") == e["id"]]
        item["forecasts"] = sorted(hits, key=lambda v: v["when"], reverse=True)[:8]
        events.append(item)
        if not offline:
            print(f"{e['id']:18} {item['value'] or '-':>16}  {item['arrow'] or '-':5} {item['error'] or ''}")

    if not offline:
        fred_events = [x for x, e in zip(events, EVENTS) if e["kind"] == "fred"]
        if all(x["error"] for x in fred_events):
            sys.exit(f"Nothing came back from FRED ({fred_events[0]['error']}). "
                     "Check the FRED_API_KEY secret. The old site was left as it is.")

    stamp = None if offline else datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(path("data.json"), "w", encoding="utf-8") as f:
        json.dump({"updated": stamp, "sections": SECTIONS, "indices": indices,
                   "events": events, "calendar": week, "warnings": WARNINGS}, f,
                  indent=1)
    for w in WARNINGS:
        print("WARNING:", w)
    print("data.json written")


if __name__ == "__main__":
    main()
