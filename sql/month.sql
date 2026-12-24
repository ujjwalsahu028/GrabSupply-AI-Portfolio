SELECT PULocationID AS zone, date_trunc('hour',lpep_pickup_datetime) AS slot, count(*) AS pickups
FROM trips
WHERE PULocationID BETWEEN 1 AND 263
AND lpep_pickup_datetime >= TIMESTAMP '{start}'
AND lpep_pickup_datetime < TIMESTAMP '{end}'
GROUP BY 1,2
