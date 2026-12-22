"""Bundle the results into site/data.js for the standalone website. Run after export_dashboard.py."""
import json, pathlib
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parents[1]
D, R = HERE / "dashboard", HERE / "results"
g = pd.read_csv(D / "games.csv")
teams = {}
for t, x in g.sort_values("date").groupby("home"):
    teams[t] = {"name": x.team_name.iat[0], "avg": float(x.avg_price.iat[0]), "games": [
        [r.date, r.away, round(r.demand_index), r.pred_price, None if pd.isna(r.market_price) else int(r.market_price),
         int(r.exp_att), int(r.played), int(r.event), int(r["rank"])] for _, r in x.iterrows()]}
rec = lambda name: json.loads(pd.read_csv(D / name).to_json(orient="records"))
out = {"teams": teams, "drivers": rec("drivers.csv"), "opponents": rec("opponents.csv"), "spread": rec("spread.csv"),
       "played": rec("played_check.csv"), "tests": rec("model_tests.csv"), "summary": rec("summary.csv")[0],
       "checks": json.loads((R / "ranking_checks.json").read_text()),
       "weekday": json.loads(pd.read_csv(R / "sql_weekday_effect.csv").to_json(orient="records"))}
(HERE / "site" / "data.js").write_text("window.DATA=" + json.dumps(out, separators=(",", ":"), ensure_ascii=False) + ";\n")
print("site/data.js", (HERE / "site" / "data.js").stat().st_size // 1024, "KB")
