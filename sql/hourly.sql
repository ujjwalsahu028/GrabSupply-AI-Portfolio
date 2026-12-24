SELECT PULocationID AS zone, date_trunc('hour', lpep_pickup_datetime) AS slot,
       count(*) AS pickups
FROM trips
WHERE PULocationID BETWEEN 1 AND 263
  AND lpep_pickup_datetime >= TIMESTAMP '2024-01-01 00:00:00'
  AND lpep_pickup_datetime < TIMESTAMP '2024-02-01 00:00:00'
GROUP BY 1, 2
ORDER BY 1, 2
