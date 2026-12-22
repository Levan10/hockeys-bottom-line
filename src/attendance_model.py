"""Predict how full the building will be, tested season by season (train on the past, test on the next season).

Also flags "soft" games: under 90% full.
"""
import json, pathlib, warnings
import lightgbm as lgb
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from features import CAT, NUM, load
warnings.filterwarnings("ignore")

HERE = pathlib.Path(__file__).resolve().parents[1]

def add_history(d):
    """Pre-game attendance history: the team's average fill so far this season, and last season's average."""
    d = d.sort_values(["home", "date", "game_id"]).copy()
    d["fill_sofar"] = d.groupby(["home", "season"]).fill.transform(lambda s: s.shift(1).expanding().mean())
    last = d.groupby(["home", "season"]).fill.mean().reset_index()
    last["season"] += 1
    d = d.merge(last.rename(columns={"fill": "fill_last"}), on=["home", "season"], how="left")
    d["fill_sofar"] = d.groupby(["home", "season"]).fill_sofar.ffill()      # future games use the latest known average
    d["fill_last"] = d.fill_last.fillna(d.fill_sofar)
    n = d.groupby(["home", "season"]).cumcount()
    w = n / (n + 5)                                                        # lean on last season early in the year
    d["fill_base"] = w * d.fill_sofar.fillna(d.fill_last) + (1 - w) * d.fill_last
    return d

F = CAT + NUM + ["fill_sofar", "fill_last", "fill_base"]

def X(f, cats):
    return f[F].assign(**{c: pd.Categorical(f[c], categories=cats[c]) for c in CAT})

def fit(tr, cats):
    # learn the departure from the team's own baseline
    return lgb.LGBMRegressor(n_estimators=350, learning_rate=0.03, num_leaves=15, min_child_samples=30, subsample=.8,
                             subsample_freq=1, colsample_bytree=.6, verbose=-1, n_jobs=4, random_state=0
                             ).fit(X(tr, cats), tr.fill - tr.fill_base)

def predict(m, f, cats):
    return np.clip(f.fill_base + m.predict(X(f, cats)), .3, 1)

if __name__ == "__main__":
    d = add_history(load(HERE / "data" / "games_model.csv"))
    cats = {c: sorted(d[c].unique()) for c in CAT}
    ok = d[d.fill.notna() & d.fill_base.notna() & d.season.ne(2021)]        # 2021-22 had COVID capacity limits
    out = []
    for s in (2022, 2023, 2024, 2025, 2026):
        tr, te = ok[ok.season < s], ok[ok.season == s]
        out.append(te.assign(pred=predict(fit(tr, cats), te, cats)))
    o = pd.concat(out)
    o["soft"] = (o.fill < .9).astype(int)
    r = {}
    for s, g in [*o.groupby("season"), ("all", o)]:
        r[str(s)] = {"games": len(g), "mae_model_pts": float((g.pred - g.fill).abs().mean() * 100),
                     "mae_team_avg_pts": float((g.fill_base - g.fill).abs().mean() * 100),
                     "soft_auc_model": roc_auc_score(g.soft, -g.pred), "soft_auc_team_avg": roc_auc_score(g.soft, -g.fill_base),
                     "soft_rate": float(g.soft.mean())}
    print(pd.DataFrame(r).T.round(3).to_string())
    json.dump(r, open(HERE / "results" / "attendance_model_test.json", "w"), indent=1)
