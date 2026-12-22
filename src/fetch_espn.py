"""Collect game attendance (past games) and resale ticket prices (upcoming games) from ESPN.

ESPN's public scoreboard feed carries two things this project needs:
- `attendance` on finished games
- a Vivid Seats summary on upcoming games: the lowest listed price ("get-in price")
  and the number of tickets listed

Past dates never change, so they are cached. Upcoming dates are saved as a dated
snapshot, because resale prices move and old prices cannot be looked up later.

Usage: python fetch_espn.py history | prices
"""
import concurrent.futures as cf
import csv, datetime as dt, json, pathlib, re, sys, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parents[1]
DATA = HERE / "data"
CACHE = DATA / "espn_cache"
URL = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates={}"
UA = {"User-Agent": "Mozilla/5.0 (student portfolio project)"}
SEASONS = {2016: ("2016-10-12", "2017-04-09"), 2017: ("2017-10-04", "2018-04-08"),
           2018: ("2018-10-03", "2019-04-06"), 2019: ("2019-10-02", "2020-03-11"),
           2021: ("2021-10-12", "2022-05-01"), 2022: ("2022-10-07", "2023-04-14"),
           2023: ("2023-10-10", "2024-04-18"), 2024: ("2024-10-04", "2025-04-17"),
           2025: ("2025-10-07", "2026-04-16"), 2026: ("2026-09-29", "2027-04-10")}
FIELDS = ["espn_id", "season_type", "start_utc", "status", "home", "away", "home_name", "away_name",
          "attendance", "venue", "city", "neutral", "national_tv", "note",
          "min_price", "listings"]

def get(day):
    req = urllib.request.Request(URL.format(day.strftime("%Y%m%d")), headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

def rows(payload):
    out = []
    for e in payload.get("events", []):
        c = e["competitions"][0]
        side = {t["homeAway"]: t["team"] for t in c["competitors"]}
        t = (c.get("tickets") or [{}])[0]
        price = re.search(r"\$([\d,]+)", t.get("summary", ""))
        nat = [n for b in c.get("broadcasts", []) if b.get("market") == "national" for n in b["names"]]
        out.append({
            "espn_id": e["id"], "season_type": e["season"]["type"], "start_utc": e["date"],
            "status": e["status"]["type"]["name"],
            "home": side["home"].get("abbreviation"), "away": side["away"].get("abbreviation"),
            "home_name": side["home"].get("displayName"), "away_name": side["away"].get("displayName"),
            "attendance": c.get("attendance"), "venue": (c.get("venue") or {}).get("fullName"),
            "city": ((c.get("venue") or {}).get("address") or {}).get("city"),
            "neutral": c.get("neutralSite"), "national_tv": "|".join(nat),
            "note": "|".join(n.get("headline", "") for n in c.get("notes", [])),
            "min_price": int(price.group(1).replace(",", "")) if price else None,
            "listings": t.get("numberAvailable")})
    return out

def days(a, b):
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    return [a + dt.timedelta(i) for i in range((b - a).days + 1)]

def write(path, records):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(records)

def history(today):
    CACHE.mkdir(parents=True, exist_ok=True)
    def one(day):
        p = CACHE / f"{day}.json"
        if p.exists():
            return json.loads(p.read_text())
        r = rows(get(day))
        if day < today - dt.timedelta(2):
            p.write_text(json.dumps(r))
        return r
    todo = [d for s in SEASONS.values() for d in days(*s) if d < today]
    with cf.ThreadPoolExecutor(8) as ex:
        recs = [r for rs in ex.map(one, todo) for r in rs]
    write(DATA / "attendance_raw.csv", recs)
    print("history", len(todo), "days", len(recs), "games")

def prices(today):
    todo = [d for d in days(*SEASONS[2026]) if d >= today]
    with cf.ThreadPoolExecutor(8) as ex:
        recs = [r for rs in ex.map(lambda d: rows(get(d)), todo) for r in rs]
    out = DATA / "price_snapshots"; out.mkdir(parents=True, exist_ok=True)
    write(out / f"{today}.csv", recs)
    print("prices", len(recs), "games,", sum(r["min_price"] is not None for r in recs), "priced")

if __name__ == "__main__":
    today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date()   # Pacific date
    {"history": history, "prices": prices}[sys.argv[1]](today)
