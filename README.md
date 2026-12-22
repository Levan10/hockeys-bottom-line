# Hockey's Bottom Line

**Which NHL home games are worth the most to each team, and what should the team do about it?**

Created by Evan Lerman.

A team's 10 best home games are 24% of its schedule but about 34% of its gate value. Six teams report a full building every night, yet their cheapest resale ticket costs 1.4 to 2.9 times as much at a high-demand game as at a low-demand one.

[Website preview](https://claude.ai/artifact/NSgBheuXMQ1Mee3S2SJNWN) · [Dashboard](https://claude.ai/artifact/NX3enRKVxqqToutnoMsCaw) · [Executive summary](https://claude.ai/artifact/Q1VU6Ns6ovU4SxgvxrTPGH) · [Plain-English guide](https://claude.ai/artifact/F1ZC1Gnhr78kSs5Mj8QX86) (all private for now)

```
src/        data collection, models, ranking and exports (Python)
sql/        demand analysis (DuckDB)
data/       collected attendance, ticket prices and schedule
results/    model tests, price effects and every team's ranking
dashboard/  tables behind the dashboard
site/       the website (static HTML and JavaScript)
```

## 1. Business problem
Which home games are worth the most and least to each NHL team, and what should the team do about it? Teams don't publish revenue by game, so games are ranked by **gate value**: estimated resale get-in price × expected attendance.

## 2. Data

| Data | Source | Coverage | Reliability |
|---|---|---|---|
| Attendance | ESPN scoreboard feed | 11,982 regular-season games since 2016-17 (no 2020-21) | Tickets distributed, not people through the door. Many teams report a sellout every night. |
| Resale price | Cheapest Vivid Seats listing, from the same feed | 741 upcoming 2026-27 games, collected Dec 21, 2026 | One day's asking price for the cheapest seat, not a sale price. Games with under 50 listings are dropped. |
| Schedule, team strength | NHL API and MoneyPuck, through [Frozen Forecast](https://frozen-forecast.jumping-zaika.workers.dev), a companion project that predicts games | All games | Same data its win model uses. |

Neutral-site and outdoor games are left out of the rankings.

## 3. Analysis
- `sql/analysis.sql` (DuckDB): weekday effect, visiting-team draw, price range against attendance, season trend.
- `src/drivers.py`: regression of log price with home-team, visitor and month effects, clustered by home team. R² 0.78.

| Driver | Effect on price | 95% interval |
|---|---|---|
| Saturday (vs Mon-Thu) | +57% | +46% to +68% |
| Friday | +35% | +24% to +47% |
| Sunday | +29% | +17% to +43% |
| Opponent within 400 km | +19% | +6% to +35% |
| Holiday or holiday week | +17% | +7% to +28% |
| Division opponent | +6% | 0% to +11% |

## 4. Model
Target: log of the get-in price. Final model: the average of ridge regression and LightGBM.

| Held-out test | Typical error | Rank match within team | Error cut vs team + weekday rule |
|---|---|---|---|
| Repeated 5-fold | 17% | 0.73 | 17.9% (95% interval 12.0 to 24.0) |
| Whole months held out | 20% | 0.59 | 6.8% (95% interval 1.0 to 13.2) |

**Independent check.** The price model never sees attendance. On 401 games already played, 30% of the games it rated in each team's lowest third were under 90% full, against 6% in the highest third.

**Attendance model.** LightGBM, trained on past seasons and tested on the next (5,796 games): off by 2.8 points of capacity, against 3.5 for the team's own average.

## 5. Business implications
- A team's 10 best games are 24% of its schedule and about 34% of its gate value.
- **Top games:** raise single-game prices, hold back late inventory, sell hospitality and sponsor activations, anchor multi-game packs.
- **Bottom games:** bundle with a top game rather than cut the public price, and aim group sales and giveaways here. Tuesdays make up 64 of the league's 160 bottom-five games.
- **Full buildings:** use resale price, not attendance, to set price tiers. Six teams report a full building every night, yet their price still moves 1.4x to 2.9x between low and high games.

## 6. Limits
- Demand, not booked revenue. Season tickets are sold in advance at fixed prices, and team price lists aren't public.
- Costs are assumed to be about the same each night, so ranking by value stands in for ranking by profit.
- One price snapshot. Days until the game and time of season can't be separated until more snapshots are collected.
- Played games have no price, so theirs is a prediction. No Thanksgiving weekend game was priced, so those values lean on other holidays.
- No promotions, giveaways or TV income in the data.
- Upcoming games use the midpoint of prediction and listing. If the listing is over twice the prediction (14 games), the listing is used alone. That rule is a judgment call and has not been tested.

## Run it
```bash
pip install -r requirements.txt
python src/fetch_espn.py history     # about 1 minute
python src/fetch_espn.py prices      # saves today's snapshot in data/price_snapshots/
python src/build_dataset.py          # joins prices and attendance to data/schedule_ratings.csv
python src/run_sql.py
python src/drivers.py
python src/price_model.py
python src/attendance_model.py
python src/rank_games.py
python src/export_dashboard.py
python src/export_site.py            # writes site/data.js for the website
```
To view the website locally: `python -m http.server -d site 8000`.
The collected data is committed, so everything from `build_dataset.py` on runs without downloading anything.
