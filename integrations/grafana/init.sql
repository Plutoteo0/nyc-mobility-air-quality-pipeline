CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE TABLE IF NOT EXISTS weather(
    time timestamptz PRIMARY KEY,
    temp_c NUMERIC(4,1),
    precip_mm NUMERIC(5,2),
    temp_f NUMERIC(4,1),
    is_cold BOOLEAN,
    is_raining BOOLEAN
);
SELECT create_hypertable('weather', 'time', if_not_exists => TRUE);