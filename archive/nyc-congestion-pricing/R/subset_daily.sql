-- Collapse raw FHVHV trips to one row per day x company x zone group.
-- {files}: list of parquet paths; {crz}: comma-separated CRZ LocationIDs.
WITH trips AS (
  SELECT
    CAST(pickup_datetime AS DATE)                                   AS date,
    CASE hvfhs_license_num WHEN 'HV0003' THEN 'Uber'
                           WHEN 'HV0005' THEN 'Lyft' ELSE 'Other' END AS company,
    CASE
      WHEN DOLocationID IN ({crz}) AND PULocationID NOT IN ({crz}) THEN 'Into zone'
      WHEN DOLocationID NOT IN ({crz}) AND PULocationID NOT IN ({crz}) THEN 'Outside zone'
      WHEN DOLocationID IN ({crz}) AND PULocationID IN ({crz}) THEN 'Within zone'
      ELSE 'Out of zone'
    END                                                              AS zone_group,
    base_passenger_fare, driver_pay, tips, trip_miles,
    date_diff('second', request_datetime, pickup_datetime) / 60.0    AS wait_min,
    COALESCE(cbd_congestion_fee, 0)                                  AS cbd_fee
  FROM read_parquet([{files}], union_by_name = true)
  WHERE pickup_datetime >= TIMESTAMP '{start}'
    AND pickup_datetime <  TIMESTAMP '{end}'
    AND base_passenger_fare > 0 AND driver_pay > 0
    AND trip_miles > 0 AND trip_miles < 100
    AND request_datetime IS NOT NULL
)
SELECT date, company, zone_group,
       COUNT(*)                         AS n_trips,
       SUM(base_passenger_fare)         AS sum_fare,
       SUM(driver_pay)                  AS sum_driver_pay,
       SUM(tips)                        AS sum_tips,
       SUM(CASE WHEN tips > 0 THEN 1 ELSE 0 END) AS n_tipped,
       SUM(trip_miles)                  AS sum_miles,
       SUM(wait_min)                    AS sum_wait_min,
       SUM(cbd_fee)                     AS sum_cbd_fee,
       SUM(CASE WHEN cbd_fee > 0 THEN 1 ELSE 0 END) AS n_cbd_charged
FROM trips
WHERE wait_min BETWEEN 0 AND 60
GROUP BY date, company, zone_group
ORDER BY date, company, zone_group
