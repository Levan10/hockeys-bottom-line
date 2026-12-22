"""Predict the resale get-in price of a game from the schedule, and test it on held-out games.

Target: log(lowest listed Vivid Seats price). Working in logs means effects read as percentages.
Tests
  1. repeated 5-fold cross-validation (games held out at random)
  2. leave-one-month-out (harder: a whole stretch of the calendar is unseen)
"""
import json, pathlib, warnings
import lightgbm as lgb
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import RepeatedKFold
from features import CAT, NUM, load, ridge
warnings.filterwarnings("ignore")

HERE = pathlib.Path(__file__).resolve().parents[1]
RES = HERE / "results"; RES.mkdir(exist_ok=True)
d = load(HERE / "data" / "games_model.csv")
p = d[d.price.notna()].reset_index(drop=True)
y = np.log(p.price)

def lgbm():
    return lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=8, min_child_samples=15,
                             subsample=.8, subsample_freq=1, colsample_bytree=.6, cat_smooth=5, verbose=-1, n_jobs=2, random_state=0)

def predict_all(tr, te):
    ytr = np.log(tr.price)
    out = {"League average": np.full(len(te), ytr.mean())}
    out["Home team average"] = te.home.map(ytr.groupby(tr.home).mean()).fillna(ytr.mean()).to_numpy()
    out["Team + weekday"] = ridge(["home", "dow"], ["holiday"]).fit(tr, ytr).predict(te)
    out["Ridge regression"] = ridge().fit(tr, ytr).predict(te)
    X = lambda f: f[CAT + NUM].assign(**{c: pd.Categorical(f[c], categories=sorted(p[c].unique())) for c in CAT})
    out["LightGBM"] = lgbm().fit(X(tr), ytr).predict(X(te))
    out["Ridge + LightGBM"] = (out["Ridge regression"] + out["LightGBM"]) / 2
    return out

def score(df, name):
    e = df[name] - df.y
    within = [spearmanr(g[name], g.y).statistic for _, g in df.groupby("home") if g[name].nunique() > 1]
    hits = [len(set(g.nlargest(5, name).index) & set(g.nlargest(5, "y").index)) / 5 for _, g in df.groupby("home")]
    dem = df.y - df.groupby("home").y.transform("mean")
    return {"mae_usd": float(np.abs(np.exp(df[name]) - np.exp(df.y)).mean()),
            "median_abs_pct_err": float((np.exp(np.abs(e)) - 1).median() * 100),
            "r2_log": float(1 - (e ** 2).sum() / ((df.y - df.y.mean()) ** 2).sum()),
            "r2_within_team": float(1 - (e ** 2).sum() / (dem ** 2).sum()),
            "rank_corr_within_team": float(np.mean(within)) if within else 0.0,
            "top5_hit_rate": float(np.mean(hits))}

rkf = RepeatedKFold(n_splits=5, n_repeats=5, random_state=0)
acc = None
for tr, te in rkf.split(p):
    o = pd.DataFrame(predict_all(p.iloc[tr], p.iloc[te]), index=p.index[te])
    acc = o if acc is None else acc.add(o, fill_value=0)
oof = (acc / 5).assign(y=y, home=p.home)
names = [c for c in oof if c not in ("y", "home")]
cv = {n: score(oof, n) for n in names}

parts = []
for m in sorted(p.month.unique()):
    tr, te = p[p.month != m], p[p.month == m]
    parts.append(pd.DataFrame(predict_all(tr, te), index=te.index))
mo = pd.concat(parts).sort_index().assign(y=y, home=p.home)
month = {n: score(mo, n) for n in names}
# is the chosen model really better than the simple team + weekday rule? bootstrap whole teams
best, simple = "Ridge + LightGBM", "Team + weekday"
gain = {}
for k, f in {"cross_validation": oof, "leave_one_month_out": mo}.items():
    diff = ((f[simple] - f.y).abs() - (f[best] - f.y).abs()).groupby(f.home).agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(0)
    b = [(lambda s: s[:, 0].sum() / s[:, 1].sum())(diff[rng.integers(0, len(diff), len(diff))]) for _ in range(4000)]
    base = (f[simple] - f.y).abs().mean()
    gain[k] = {"error_reduction_pct": float(diff[:, 0].sum() / diff[:, 1].sum() / base * 100),
               "ci95": [float(np.percentile(b, q) / base * 100) for q in (2.5, 97.5)]}
print(gain)
print(pd.DataFrame(cv).T.round(3).to_string()); print("leave-one-month-out"); print(pd.DataFrame(month).T.round(3).to_string())
json.dump({"n_games": len(p), "chosen": best, "gain_vs_team_weekday": gain, "cross_validation": cv, "leave_one_month_out": month}, open(RES / "price_model_test.json", "w"), indent=1)
p[["game_id", "date", "home", "away", "price"]].assign(**{n: np.exp(oof[n]).round(1) for n in names}).to_csv(RES / "price_oof_predictions.csv", index=False)
