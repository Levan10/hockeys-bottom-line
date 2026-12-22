"""One row per regular-season home game: attendance, resale price and what was known beforehand.

Joins the ESPN pulls to the schedule and team-strength ratings in data/schedule_ratings.csv,
which come from the companion project, Frozen Forecast.
"""
import pathlib
import numpy as np, pandas as pd
from teams import ARENA, DIVISION, ESPN

HERE = pathlib.Path(__file__).resolve().parents[1]
DATA = HERE / "data"
MIN_LISTINGS = 50    # fewer listings than this is not a real market price

def km(a, b):
    la1, lo1, la2, lo2 = map(np.radians, (*ARENA[a][:2], *ARENA[b][:2]))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(h))

def us_holiday(d):
    """Days that behave like a weekend for ticket buyers."""
    if (d.month == 12 and d.day >= 26) or (d.month == 1 and d.day == 1):
        return 1
    third_mon = d.weekday() == 0 and 15 <= d.day <= 21 and d.month in (1, 2)       # MLK, Presidents Day
    thanksgiving_fri = d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29
    return int(third_mon or thanksgiving_fri)

snap = sorted((DATA / "price_snapshots").glob("*.csv"))[-1]
snap_date = pd.Timestamp(snap.stem)
hist, up = pd.read_csv(DATA / "attendance_raw.csv"), pd.read_csv(snap)
e = pd.concat([hist, up]).drop_duplicates("espn_id", keep="last")
e = e[e.season_type.eq(2)].copy()
for c in ("home", "away"):
    e[c] = e[c].replace(ESPN)
e = e[e.home.isin(list(ARENA)) & e.away.isin(list(ARENA))]
start = pd.to_datetime(e.start_utc)
e["date"] = start.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
e["local_hour"] = [t.tz_convert(ARENA[h][2]).hour + t.minute / 60 for t, h in zip(start, e.home)]
e["season"] = np.where(e.date.dt.month >= 8, e.date.dt.year, e.date.dt.year - 1)

g = pd.read_csv(DATA / "schedule_ratings.csv", parse_dates=["date"])
g["date"] = g.date.astype("datetime64[ns]")
e["date"] = e.date.astype("datetime64[ns]")
d = e.merge(g, on=["date", "home", "away"], how="left", validate="one_to_one")
print("ESPN games", len(e), "| matched to schedule", d.game_id.notna().sum())
d = d[d.game_id.notna()].sort_values(["date", "game_id"]).reset_index(drop=True)

# home arena only: drop neutral-site and outdoor games, which are not normal home dates
main_venue = d.groupby(["season", "home"]).venue.transform(lambda s: s.mode().iat[0])
special = d.neutral.astype(str).eq("True") | d.note.fillna("").str.contains("Series|Classic", regex=True)
d["regular_site"] = ~special & (d.venue.eq(main_venue) | d.attendance.fillna(0).lt(25000))
d["played"] = d.status.eq("STATUS_FINAL") & d.attendance.gt(0)
d["attendance"] = d.attendance.where(d.played)
ok = d.played & d.regular_site
cap = d[ok].groupby(["season", "home"]).attendance.quantile(.95).rename("capacity")
d = d.merge(cap, on=["season", "home"], how="left")
d["fill"] = (d.attendance / d.capacity).clip(upper=1.0).where(ok)

d["dow"] = d.date.dt.day_name().str[:3]
d["month"] = d.date.dt.month
d["holiday"] = d.date.map(us_holiday)
d["afternoon"] = d.local_hour.lt(17).astype(int)
d["same_div"] = [int(DIVISION[h] == DIVISION[a]) for h, a in zip(d.home, d.away)]
d["km"] = [km(h, a) for h, a in zip(d.home, d.away)]
d["nearby"] = d.km.lt(400).astype(int)
hg = d.groupby(["season", "home"])
d["home_game_no"] = hg.cumcount() + 1
d["opener"] = d.home_game_no.eq(1).astype(int)
d["finale"] = (hg.cumcount(ascending=False) == 0).astype(int)
d["days_since_home"] = hg.date.diff().dt.days.clip(upper=14).fillna(14)
d["days_out"] = (d.date - snap_date).dt.days
d["price"] = d.min_price.where(d.listings.ge(MIN_LISTINGS) & d.regular_site)
out = d.drop(columns=["season_type", "neutral", "note", "home_name", "away_name", "city", "start_utc"])
out.to_csv(DATA / "games_model.csv", index=False)
print(out.groupby("season").agg(games=("game_id", "size"), played=("played", "sum"), fill=("fill", "mean"), priced=("price", "count")))
