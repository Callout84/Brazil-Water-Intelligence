-- AQUA NEXUS v1.4 | separate derived database: data/analytical_v14/eda.sqlite
-- Open only that database. The original water.sqlite remains untouched.
-- Source provenance (same SHA as frozen Gold observations.csv).
SELECT key, value FROM manifest ORDER BY key;

-- Per-reservoir historical summary: storage is a daily stock, never sum over time.
SELECT reservoir, capacity_hm3, data_kind, n, ROUND(mean_pct, 2) AS mean_daily_pct,
       ROUND(mean_hm3, 2) AS mean_daily_hm3, min_pct, min_pct_date,
       max_pct, max_pct_date, threshold_p10_pct AS exploratory_low_pct, low_days
FROM reservoir_summary ORDER BY reservoir_id;

-- Descriptive month and season means with sample size and no rain inference.
WITH seasonal AS (
 SELECT p.*, s.mean_pct AS historical_mean_pct FROM period_summary p
 INNER JOIN reservoir_summary s USING (reservoir_id)
)
SELECT reservoir, period_kind, period, n, ROUND(mean_pct,2) AS mean_pct,
       ROUND(mean_hm3,2) AS mean_hm3, ROUND(mean_pct-historical_mean_pct,2) AS vs_full_mean_pp
FROM seasonal ORDER BY reservoir_id, period_kind,
 CASE WHEN period_kind='month' THEN CAST(period AS INTEGER)
 WHEN period='DJF' THEN 1 WHEN period='MAM' THEN 2 WHEN period='JJA' THEN 3 ELSE 4 END;

-- Exact calendar reference changes, p.p. vs relative percent and hm3.
SELECT reservoir, date, span, reference_date, ROUND(pp,2) AS delta_pp,
       ROUND(hm3,2) AS delta_hm3, ROUND(relative_pct,2) AS relative_pct
FROM snapshot_change ORDER BY reservoir_id, CASE span WHEN '7' THEN 1 WHEN '15' THEN 2 WHEN '30' THEN 3 ELSE 4 END;

-- Rank historical low-availability episodes by duration (descriptive P10, not risk).
WITH episode_rank AS (
 SELECT *, ROW_NUMBER() OVER (PARTITION BY reservoir_id ORDER BY n_days DESC, start) AS r
 FROM low_episode
)
SELECT reservoir, start, end, n_days, min_pct, min_pct_date FROM episode_rank
WHERE r<=3 ORDER BY reservoir_id, r;

-- Correlations with local reported flow; not causality or physical balance.
SELECT reservoir, variable, lag_days, n, ROUND(pearson_r,3) AS pearson_r,
       ROUND(spearman_rho,3) AS spearman_rho FROM flow_correlation
ORDER BY reservoir_id, variable, lag_days;
