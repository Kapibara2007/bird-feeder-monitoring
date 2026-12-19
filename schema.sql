CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feeders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    location TEXT NOT NULL,
    capacity_g INTEGER NOT NULL DEFAULT 500 CHECK(capacity_g > 0),
    threshold_pct INTEGER NOT NULL DEFAULT 20 CHECK(threshold_pct BETWEEN 0 AND 100)
);
CREATE TABLE IF NOT EXISTS sensors (
    id INTEGER PRIMARY KEY,
    feeder_id INTEGER NOT NULL REFERENCES feeders(id),
    serial_no TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS measurements (
    id INTEGER PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensors(id),
    measured_at DATETIME NOT NULL,
    encrypted_data BLOB NOT NULL CHECK(typeof(encrypted_data) = 'blob')
);
CREATE INDEX IF NOT EXISTS sensor_time ON measurements(sensor_id, measured_at);
