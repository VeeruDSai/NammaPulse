raw = LOAD 'input/raw_traffic.csv' USING PigStorage(',')
    AS (record_id:chararray, corridor_id:chararray, corridor_name:chararray,
        lat:double, lon:double, ts:chararray, speed:double,
        volume:int, temp_c:double, rain_mm:double);

valid = FILTER raw BY (
    record_id != 'record_id' AND
    speed IS NOT NULL AND
    speed > 0.0 AND speed <= 120.0 AND
    volume >= 0
);

clean = DISTINCT valid;

STORE clean INTO 'clean/traffic_clean' USING PigStorage(',');

by_corridor = GROUP clean BY (corridor_id, corridor_name);
corridor_summary = FOREACH by_corridor GENERATE
    group.corridor_id AS corridor_id,
    group.corridor_name AS corridor_name,
    ROUND(AVG(clean.speed) * 100.0) / 100.0 AS mean_speed,
    SUM(clean.volume) AS total_vehicles,
    COUNT(clean) AS valid_readings;

STORE corridor_summary INTO 'clean/corridor_summary' USING PigStorage(',');
