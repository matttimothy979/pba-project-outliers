-- Share of post-toll trips charged the CBD fee, by drop-off zone.
-- Used to check that crz_zones.csv matches where the toll is actually charged.
SELECT DOLocationID,
       COUNT(*) AS n_trips,
       AVG(CASE WHEN COALESCE(cbd_congestion_fee, 0) > 0 THEN 1.0 ELSE 0.0 END) AS share_charged
FROM read_parquet([{files}], union_by_name = true)
WHERE pickup_datetime >= TIMESTAMP '2025-01-06'
  AND PULocationID NOT IN ({crz})
GROUP BY DOLocationID
ORDER BY DOLocationID
