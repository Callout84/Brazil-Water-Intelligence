-- SQLite: execute with sqlite3 data/gold/water.sqlite <sql/analytics_examples.sql
-- Current selected cutoff with previous 7-day delta; no aggregation double count.
SELECT t.date,t.reservoir,t.volume_hm3,t.volume_pct,
       t.volume_pct-p.volume_pct AS delta_7d_pp
FROM v_gold_observations t
LEFT JOIN v_gold_observations p
  ON t.reservoir_id=p.reservoir_id AND p.date=date(t.date,'-7 days')
WHERE t.date=(SELECT MAX(date) FROM v_gold_observations)
ORDER BY reservoir_id;

-- Complete observed component counts, missing daily inputs remain visible.
SELECT d.date,r.reservoir_id,r.reservoir,f.volume_pct
FROM dim_calendar d CROSS JOIN dim_reservoir r
LEFT JOIN fact_observations f ON f.date=d.date AND f.reservoir_id=r.reservoir_id
WHERE f.volume_pct IS NULL;

-- System historical average by calendar month of year; raw % not summed.
WITH monthly AS (SELECT *,substr(month,6,2) AS month_of_year FROM v_monthly)
SELECT month_of_year,AVG(mean_volume_pct) as mean_of_monthly_means_pct,
       COUNT(*) as observed_months
FROM monthly WHERE reservoir_id='sys' GROUP BY month_of_year ORDER BY month_of_year;

-- System-only daily reference band, not official authorization.
SELECT date,volume_pct,
 CASE WHEN volume_pct>=60 THEN 'Normal'
      WHEN volume_pct>=40 THEN 'Atenção'
      WHEN volume_pct>=30 THEN 'Alerta'
      WHEN volume_pct>=20 THEN 'Restrição'
      ELSE 'Especial' END AS referencia_faixa_por_volume
FROM v_system_volume ORDER BY date;
