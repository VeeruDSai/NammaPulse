import csv
import random
from datetime import datetime, timedelta

corridors = [
    ("BLR-01", "Silk Board Junction", 12.9177, 77.6238, 18.0),
    ("BLR-02", "Hebbal Flyover", 13.0354, 77.5988, 22.0),
    ("BLR-03", "ORR Marathahalli", 12.9569, 77.7011, 20.0),
    ("BLR-04", "ITPL Whitefield", 12.9855, 77.7369, 24.0),
    ("BLR-05", "Electronic City Phase 1", 12.8452, 77.6602, 28.0),
    ("BLR-06", "Peenya Industrial Area", 13.0285, 77.5197, 25.0),
    ("BLR-07", "Jayanagar 4th Block", 12.9299, 77.5824, 27.0),
    ("BLR-08", "KR Puram Hanging Bridge", 13.0012, 77.6960, 19.0),
]

start_time = datetime(2026, 11, 1, 0, 0)
rows = []

for day in range(30):
    for hour in range(24):
        ts = start_time + timedelta(days=day, hours=hour)
        ts_str = ts.strftime("%Y-%m-%dT%H:00:00")
        is_rain = 1 if random.random() < 0.15 else 0
        rain_mm = round(random.uniform(2.0, 18.0), 1) if is_rain else 0.0
        temp_c = round(21.0 + (6.0 if 11 <= hour <= 16 else 0.0) + random.uniform(-1.5, 1.5), 1)

        rush_factor = 0.55 if (8 <= hour <= 11 or 17 <= hour <= 21) else 1.0
        rain_factor = 0.72 if is_rain else 1.0

        for cid, cname, lat, lon, base_speed in corridors:
            for sensor_idx in range(1, 10):
                speed = round(max(4.0, base_speed * rush_factor * rain_factor + random.gauss(0, 3.2)), 2)
                vehicle_count = int((65 - speed) * 4.5 + random.randint(10, 40))
                rows.append([
                    f"{cid}-{day:02d}-{hour:02d}-{sensor_idx}",
                    cid, cname, lat, lon, ts_str, speed, vehicle_count, temp_c, rain_mm
                ])

for i in range(50):
    rows.append(rows[i])
    rows.append([f"ERR-{i}", "BLR-01", "Silk Board Junction", 12.91, 77.62, "2026-11-05T10:00:00", -15.0, 100, 25.0, 0.0])
    rows.append([f"NULL-{i}", "BLR-02", "Hebbal Flyover", 13.03, 77.59, "2026-11-05T11:00:00", "", 80, 24.0, 0.0])

with open("input/raw_traffic.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["record_id", "corridor_id", "corridor_name", "lat", "lon", "timestamp", "avg_speed_kmph", "vehicle_volume", "temp_c", "rain_mm"])
    writer.writerows(rows)

print(f"Generated {len(rows)} records in input/raw_traffic.csv")
