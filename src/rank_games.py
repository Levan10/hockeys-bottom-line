"""Rank every 2026-27 home game for each team by predicted gate value, and check the ranking.

gate value  = estimated get-in price x expected attendance
demand index = gate value / the team's average game x 100

Prices for upcoming games are out-of-fold predictions (the model never saw that game's own
price). Games already played had no price collected, so they are predicted from the schedule.
That gives an independent check: do games the price model rates highly also draw bigger crowds?
"""
import json, pathlib, warnings
import numpy as np, pandas as pd
from scipy.stats import pearsonr, spearmanr
import lightgbm as lgb
from attendance_model import add_history, fit, predict
from features import CAT, NUM, load, ridge
from teams import FORBES_REVENUE
warnings.filterwarnings("ignore")

HERE = pathlib.Path(__file__).resolve().parents[1]
RES = HERE / "results"
FLEX, CAPTURE, TOP_N = 0.25, 0.50, 10     # scenario assumptions, adjustable on the dashboard
EVENT = 2.0

d = add_history(load(HERE / "data" / "games_model.csv"))
cats = {c: sorted(d[c].unique()) for c in CAT}
cur = d[d.season.eq(2026) & d.regular_site].copy()

# price: average of ridge and LightGBM, as tested in price_model.py
pr = cur[cur.price.notna()]; y = np.log(pr.price)
Xl = lambda f: f[CAT + NUM].assign(**{c: pd.Categorical(f[c], categories=cats[c]) for c in CAT})
m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=8, min_child_samples=15, subsample=.8, subsample_freq=1,
                      colsample_bytree=.6, cat_smooth=5, verbose=-1, n_jobs=4, random_state=0).fit(Xl(pr), y)
cur["pred_price"] = np.exp((ridge().fit(pr, y).predict(cur) + m.predict(Xl(cur))) / 2)
oof = pd.read_csv(RES / "price_oof_predictions.csv").set_index("game_id")["Ridge + LightGBM"]
cur["pred_price"] = cur.game_id.map(oof).fillna(cur.pred_price)
# Upcoming games have a live listing too. One cheapest seat is a noisy signal and so is the model,
# so use the midpoint of the two (geometric mean, since the model works in percentages).
# One-off events (a farewell game, say) are invisible to a schedule-based model: when the listing
# is more than twice the prediction, use the listing and flag the game.
cur["model_price"] = cur.pred_price
cur["event"] = cur.price > EVENT * cur.model_price
cur["pred_price"] = np.sqrt(cur.model_price * cur.price).where(~cur.event, cur.price).fillna(cur.model_price)

# attendance: actual if played, otherwise predicted
hist = d[d.fill.notna() & d.fill_base.notna() & d.season.ne(2021)]
cur["pred_fill"] = cur.fill.fillna(pd.Series(predict(fit(hist, cats), cur, cats), index=cur.index))
cur["exp_att"] = cur.attendance.fillna(cur.pred_fill * cur.capacity).round()
cur["gate_value"] = cur.pred_price * cur.exp_att
avg = cur.groupby("home")[["gate_value", "pred_price"]].transform("mean")
cur["index"] = cur.gate_value / avg.gate_value * 100
cur["rank"] = cur.groupby("home").gate_value.rank(ascending=False).astype(int)
cur["avg_pred_price"] = avg.pred_price

# independent check on played games: attendance was never used by the price model
pl = cur[cur.played & cur.fill.notna()].copy()
room = pl.groupby("home").fill.transform("std") > .01                    # buildings that are not always full
c = pl[room]
dm = lambda s: s - s.groupby(c.home).transform("mean")
r_within = pearsonr(dm(np.log(c.pred_price)), dm(c.fill))
c = c.assign(tier=c.groupby("home").pred_price.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False)))
tiers = c.groupby("tier").fill.mean() * 100
soft = c.assign(soft=c.fill < .9).groupby("tier").soft.mean() * 100

# team-level check: does our price level line up with Forbes' estimate of team revenue?
med = pr.groupby("home").price.median()
rho = spearmanr(med, pd.Series(FORBES_REVENUE).reindex(med.index))

top = cur[cur["rank"] <= TOP_N]
upside = ((top.pred_price - top.avg_pred_price).clip(lower=0) * top.exp_att * FLEX * CAPTURE).groupby(top.home).sum()
share = cur.sort_values("rank").groupby("home").gate_value.apply(lambda s: s.head(TOP_N).sum() / s.sum() * 100)
checks = {"event_overrides": int(cur.event.sum()), "played_games_checked": int(len(c)), "teams_checked": int(c.home.nunique()),
          "within_team_corr_price_vs_fill": float(r_within.statistic), "p_value": float(r_within.pvalue),
          "fill_by_predicted_price_third": tiers.round(1).tolist(), "pct_under_90_full_by_third": soft.round(1).tolist(),
          "team_price_vs_forbes_revenue_rank_corr": float(rho.statistic),
          "scenario": {"flex": FLEX, "capture": CAPTURE, "top_n": TOP_N, "median_team_upside_usd": float(upside.median()),
                       "league_upside_usd": float(upside.sum()),
                       "upside_pct_of_gate_value": float(upside.sum() / cur.gate_value.sum() * 100), "avg_top_n_share_of_gate_value_pct": float(share.mean())}}
print(json.dumps(checks, indent=1)); print(upside.round(-3).sort_values().to_string())
json.dump(checks, open(RES / "ranking_checks.json", "w"), indent=1)
cols = ["home", "rank", "date", "dow", "away", "played", "index", "pred_price", "model_price", "event", "price", "listings", "exp_att", "capacity",
        "pred_fill", "gate_value", "holiday", "same_div", "nearby", "finale", "local_hour", "game_id"]
cur.sort_values(["home", "rank"])[cols].round({"index": 1, "pred_price": 1, "model_price": 1, "pred_fill": 3, "gate_value": 0, "local_hour": 2}
    ).to_csv(RES / "team_game_rankings_2026_27.csv", index=False)
