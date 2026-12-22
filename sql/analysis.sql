-- Demand analysis in SQL (DuckDB). Run with: python src/run_sql.py
-- `games` has one row per home game; see src/build_dataset.py.

-- name: weekday_effect
-- How do price and attendance differ by day, measured against each team's own average?
WITH priced AS (
    SELECT dow, price / AVG(price) OVER (PARTITION BY home) AS rel_price
    FROM games WHERE season = 2026 AND price IS NOT NULL
), filled AS (
    SELECT dow, fill - AVG(fill) OVER (PARTITION BY home, season) AS rel_fill,
           (fill < 0.90)::INT AS soft
    FROM games WHERE season BETWEEN 2022 AND 2026 AND fill IS NOT NULL
), p AS (SELECT dow, COUNT(*) AS priced_games, AVG(rel_price) * 100 AS price_index FROM priced GROUP BY dow),
   f AS (SELECT dow, COUNT(*) AS played_games, AVG(rel_fill) * 100 AS fill_vs_team_avg_pts,
                AVG(soft) * 100 AS pct_games_under_90_full FROM filled GROUP BY dow)
SELECT p.dow, priced_games, ROUND(price_index, 1) AS price_index, played_games,
       ROUND(fill_vs_team_avg_pts, 2) AS fill_vs_team_avg_pts,
       ROUND(pct_games_under_90_full, 1) AS pct_games_under_90_full
FROM p JOIN f USING (dow)
ORDER BY CASE dow WHEN 'Mon' THEN 1 WHEN 'Tue' THEN 2 WHEN 'Wed' THEN 3 WHEN 'Thu' THEN 4
                  WHEN 'Fri' THEN 5 WHEN 'Sat' THEN 6 ELSE 7 END;

-- name: opponent_draw
-- Which visiting teams raise or lower the price in other teams' buildings?
WITH rel AS (
    SELECT away, price / AVG(price) OVER (PARTITION BY home) AS rel_price
    FROM games WHERE season = 2026 AND price IS NOT NULL
)
SELECT RANK() OVER (ORDER BY AVG(rel_price) DESC) AS draw_rank, away AS visiting_team,
       COUNT(*) AS road_games, ROUND(AVG(rel_price) * 100, 1) AS price_index
FROM rel GROUP BY away ORDER BY draw_rank;

-- name: attendance_hides_demand
-- Teams whose building is always full still see very different prices from game to game.
WITH f AS (
    SELECT home, AVG(fill) * 100 AS avg_fill, MIN(fill) * 100 AS min_fill
    FROM games WHERE season IN (2025, 2026) AND fill IS NOT NULL GROUP BY home
), p AS (
    SELECT home, MEDIAN(price) AS median_price, QUANTILE_CONT(price, 0.1) AS p10_price,
           QUANTILE_CONT(price, 0.9) AS p90_price
    FROM games WHERE season = 2026 AND price IS NOT NULL GROUP BY home
)
SELECT home, ROUND(avg_fill, 1) AS avg_fill_pct, ROUND(min_fill, 1) AS min_fill_pct, median_price,
       ROUND(p10_price, 0) AS p10_price, ROUND(p90_price, 0) AS p90_price,
       ROUND(p90_price / p10_price, 2) AS price_spread
FROM f JOIN p USING (home) ORDER BY price_spread DESC, home;

-- name: season_trend
-- Is the league filling its buildings? (regular home arenas only)
SELECT season, COUNT(fill) AS games, ROUND(AVG(attendance)) AS avg_attendance,
       ROUND(AVG(fill) * 100, 1) AS avg_fill_pct,
       ROUND(AVG((fill < 0.90)::INT) * 100, 1) AS pct_games_under_90_full
FROM games WHERE fill IS NOT NULL GROUP BY season ORDER BY season;
