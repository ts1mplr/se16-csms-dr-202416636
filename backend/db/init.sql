-- CSMS — PostgreSQL DDL Initialization Script
-- Khớp 100% với docs/database-design.md và backend/app/models/

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    balance NUMERIC(12, 0) NOT NULL DEFAULT 0,
    CONSTRAINT ck_users_balance_integer CHECK (balance = TRUNC(balance))
);

CREATE TABLE IF NOT EXISTS stations (
    id BIGSERIAL PRIMARY KEY,
    address VARCHAR(255) NOT NULL,
    lat NUMERIC(9, 6) NOT NULL,
    lon NUMERIC(9, 6) NOT NULL,
    price_per_hour NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS chargers (
    id BIGSERIAL PRIMARY KEY,
    station_id BIGINT NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'available',
    CONSTRAINT uq_charger_station_code UNIQUE (station_id, code)
);

CREATE TABLE IF NOT EXISTS reservations (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id),
    charger_id BIGINT NOT NULL REFERENCES chargers(id),
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    deposit_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    refund_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    status VARCHAR(20) NOT NULL DEFAULT 'booked'
);

CREATE TABLE IF NOT EXISTS sessions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NULL REFERENCES users(id),
    charger_id BIGINT NOT NULL REFERENCES chargers(id),
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NULL,
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    status VARCHAR(20) NOT NULL DEFAULT 'charging'
);

CREATE TABLE IF NOT EXISTS payment (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT NOT NULL UNIQUE REFERENCES sessions(id),
    user_id BIGINT NULL REFERENCES users(id),
    amount NUMERIC(12, 2) NOT NULL,
    paid_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS idx_stations_coords ON stations (lat, lon);
CREATE INDEX IF NOT EXISTS idx_res_charger_status_time ON reservations (charger_id, status, start_time);
CREATE INDEX IF NOT EXISTS idx_sessions_charger_status ON sessions (charger_id, status);
