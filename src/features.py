"""Shared feature lists for the price and attendance models. Everything is known before the game."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CAT = ["home", "away", "dow"]
NUM = ["elo_h", "elo_a", "a_ew_win", "holiday", "afternoon", "same_div", "nearby", "log_km",
       "opener", "finale", "days_since_home", "winter_peak", "days_to_season_end"]

def load(path):
    d = pd.read_csv(path, parse_dates=["date"])
    d["log_km"] = np.log(d.km.clip(lower=20))
    d["winter_peak"] = d.month.isin([1, 2, 3]).astype(int)
    d["days_to_season_end"] = (d.groupby("season").date.transform("max") - d.date).dt.days
    return d

def ridge(cat=CAT, num=NUM):
    prep = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])
    return make_pipeline(prep, RidgeCV(alphas=np.logspace(-2, 3, 21)))
