"""Write the small CSV files the dashboard reads."""
import json, pathlib
import pandas as pd
from teams import NAMES

HERE = pathlib.Path(__file__).resolve().parents[1]
RES, OUT = HERE / "results", HERE / "dashboard"
OUT.mkdir(exist_ok=True)
names = NAMES
r = pd.read_csv(RES / "team_game_rankings_2026_27.csv")
r["team_name"], r["opponent"] = r.home.map(names), r.away.map(names)
r["games"] = r.groupby("home").game_id.transform("size")
r["avg_price"] = r.groupby("home").pred_price.transform("mean").round(1)
r["market_price"] = r.price
r["game_id"] = r.game_id.astype(int)
r["fill_pct"] = (r.pred_fill * 100).round(1)
r[["game_id", "home", "team_name", "rank", "games", "date", "dow", "away", "opponent", "played", "index", "pred_price", "avg_price",
   "market_price", "event", "exp_att", "fill_pct", "gate_value"]].rename(columns={"index": "demand_index"}).to_csv(OUT / "games.csv", index=False)
dr = json.loads((RES / "drivers.json").read_text())
pd.DataFrame(dr["effects"]).round(4).to_csv(OUT / "drivers.csv", index=False)
o = pd.DataFrame(dr["opponents"]).round(2); o["team_name"] = o.team.map(names); o.to_csv(OUT / "opponents.csv", index=False)
s = pd.read_csv(RES / "sql_attendance_hides_demand.csv"); s["team_name"] = s.home.map(names); s.to_csv(OUT / "spread.csv", index=False)
pm = json.loads((RES / "price_model_test.json").read_text())
pd.DataFrame([{"model": m, "test": t, **{k: round(v, 3) for k, v in x.items()}} for t in ("cross_validation", "leave_one_month_out")
              for m, x in pm[t].items()]).to_csv(OUT / "model_tests.csv", index=False)
ck = json.loads((RES / "ranking_checks.json").read_text()); at = json.loads((RES / "attendance_model_test.json").read_text())["all"]
g = pm["gain_vs_team_weekday"]
pd.DataFrame([{"third": t, "avg_fill": f, "soft_pct": s} for t, f, s in zip(("Lowest third", "Middle third", "Highest third"),
              ck["fill_by_predicted_price_third"], ck["pct_under_90_full_by_third"])]).to_csv(OUT / "played_check.csv", index=False)
pd.DataFrame([{"priced_games": pm["n_games"], "err_cut": round(g["cross_validation"]["error_reduction_pct"], 1),
    "err_lo": round(g["cross_validation"]["ci95"][0], 1), "err_hi": round(g["cross_validation"]["ci95"][1], 1),
    "month_cut": round(g["leave_one_month_out"]["error_reduction_pct"], 1), "month_lo": round(g["leave_one_month_out"]["ci95"][0], 1),
    "month_hi": round(g["leave_one_month_out"]["ci95"][1], 1), "att_mae": round(at["mae_model_pts"], 1), "att_base": round(at["mae_team_avg_pts"], 1),
    "att_auc": round(at["soft_auc_model"], 2), "att_games": at["games"], "checked_games": ck["played_games_checked"], "checked_teams": ck["teams_checked"],
    "price_date": sorted((HERE / "data" / "price_snapshots").glob("*.csv"))[-1].stem}]).to_csv(OUT / "summary.csv", index=False)
print(*(f"{p.name} {p.stat().st_size // 1024} KB" for p in OUT.glob("*.csv")), sep="\n")
