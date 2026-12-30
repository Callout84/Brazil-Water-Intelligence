PRAGMA foreign_keys=ON;
CREATE TABLE source_snapshots(
  snapshot_id TEXT PRIMARY KEY,
  reservoir_id TEXT NOT NULL,
  requested_start TEXT NOT NULL,
  requested_end TEXT NOT NULL,
  source_url TEXT NOT NULL,
  retrieved_at_utc TEXT NOT NULL,
  raw_sha256 TEXT NOT NULL,
  csv_sha256 TEXT NOT NULL,
  raw_rows INTEGER NOT NULL CHECK(raw_rows>0)
);
CREATE TABLE dim_reservoir(
  reservoir_id TEXT PRIMARY KEY,
  reservoir TEXT UNIQUE NOT NULL,
  capacity_hm3 REAL NOT NULL CHECK(capacity_hm3>0),
  cota_min_m REAL NOT NULL,
  cota_max_m REAL NOT NULL
);
CREATE TABLE dim_calendar(date TEXT PRIMARY KEY);
CREATE TABLE fact_observations(
  date TEXT NOT NULL REFERENCES dim_calendar(date),
  reservoir_id TEXT NOT NULL REFERENCES dim_reservoir(reservoir_id),
  volume_pct REAL,
  volume_hm3 REAL,
  cota_m REAL,
  afluencia_m3s REAL,
  defluencia_m3s REAL,
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  source_row INTEGER NOT NULL,
  PRIMARY KEY(date,reservoir_id)
);
CREATE INDEX idx_facts_reservoir_date ON fact_observations(reservoir_id,date);
CREATE VIEW v_system_volume AS
SELECT f.date,
       'Sistema Cantareira' AS reservoir,
       SUM(f.volume_hm3)/SUM(r.capacity_hm3)*100 AS volume_pct,
       ROUND(SUM(f.volume_hm3),2) AS volume_hm3,
       SUM(r.capacity_hm3) AS capacity_hm3
FROM fact_observations f JOIN dim_reservoir r USING(reservoir_id)
GROUP BY f.date
HAVING COUNT(*)=(SELECT COUNT(*) FROM dim_reservoir)
   AND COUNT(f.volume_hm3)=(SELECT COUNT(*) FROM dim_reservoir);
CREATE VIEW v_gold_observations AS
SELECT f.date,r.reservoir,f.volume_pct,f.volume_hm3,f.cota_m,
       f.afluencia_m3s,f.defluencia_m3s,f.reservoir_id,r.capacity_hm3,
       'observed' AS data_kind,f.snapshot_id,f.source_row
FROM fact_observations f JOIN dim_reservoir r USING(reservoir_id)
UNION ALL
SELECT date,reservoir,volume_pct,volume_hm3,NULL,NULL,NULL,'sys',capacity_hm3,
       'derived_observed',NULL,NULL FROM v_system_volume;
CREATE VIEW v_daily_change AS
SELECT o.*, 
    volume_pct - LAG(volume_pct) OVER(PARTITION BY reservoir_id ORDER BY date) AS delta_previous_record_pp,
    julianday(date)-julianday(LAG(date) OVER(PARTITION BY reservoir_id ORDER BY date)) AS gap_days
FROM v_gold_observations o;
CREATE VIEW v_monthly AS
SELECT substr(date,1,7) AS month,reservoir_id,reservoir,COUNT(*) AS record_days,
       COUNT(volume_pct) AS valid_days,AVG(volume_pct) AS mean_volume_pct,
       MIN(volume_pct) AS min_volume_pct,MAX(volume_pct) AS max_volume_pct
FROM v_gold_observations GROUP BY substr(date,1,7),reservoir_id,reservoir;
