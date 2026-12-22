"""What moves the price? OLS on log price with home-team and opponent fixed effects.

Each effect is the percent change in the get-in price with everything else in the model held
equal. Standard errors are clustered by home team, since a team's games are not independent.
"""
import json, pathlib
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from features import load

HERE = pathlib.Path(__file__).resolve().parents[1]
d = load(HERE / "data" / "games_model.csv")
p = d[d.price.notna()].copy()
p["lp"] = np.log(p.price)
p["day"] = p.dow.map({"Fri": "Fri", "Sat": "Sat", "Sun": "Sun"}).fillna("MonThu")
f = ("lp ~ C(home) + C(away, Sum) + C(day, Treatment('MonThu')) + holiday + afternoon + same_div + nearby"
     " + finale + C(month)")
m = smf.ols(f, p).fit(cov_type="cluster", cov_kwds={"groups": p.home.astype("category").cat.codes})
pct = lambda b: float((np.exp(b) - 1) * 100)
ci = m.conf_int()
label = {"C(day, Treatment('MonThu'))[T.Fri]": "Friday (vs Mon-Thu)", "C(day, Treatment('MonThu'))[T.Sat]": "Saturday (vs Mon-Thu)",
         "C(day, Treatment('MonThu'))[T.Sun]": "Sunday (vs Mon-Thu)", "holiday": "Holiday or holiday week",
         "afternoon": "Afternoon start", "same_div": "Division opponent", "nearby": "Opponent within 400 km",
         "finale": "Last home game of the season"}
eff = pd.DataFrame([{"driver": v, "pct": pct(m.params[k]), "lo": pct(ci.loc[k, 0]), "hi": pct(ci.loc[k, 1]), "p": float(m.pvalues[k])}
                    for k, v in label.items()])
# Sum-coded opponent effects: each is relative to the average opponent; the last level is minus the sum of the rest
lv = sorted(p.away.unique())
names = [f"C(away, Sum)[S.{a}]" for a in lv[:-1]]
L = np.vstack([np.eye(len(names)), -np.ones(len(names))])
b = L @ m.params[names].to_numpy()
se = np.sqrt(np.einsum("ij,jk,ik->i", L, m.cov_params().loc[names, names].to_numpy(), L))
opp = pd.DataFrame({"team": lv, "pct": [pct(x) for x in b], "lo": [pct(x) for x in b - 1.96 * se], "hi": [pct(x) for x in b + 1.96 * se]})
opp = opp.sort_values("pct", ascending=False)
print(eff.round(3).to_string(index=False)); print(opp.round(1).to_string(index=False)); print("R2", round(m.rsquared, 3), "n", int(m.nobs))
json.dump({"n": int(m.nobs), "r2": m.rsquared, "effects": eff.to_dict("records"), "opponents": opp.to_dict("records")},
          open(HERE / "results" / "drivers.json", "w"), indent=1)
