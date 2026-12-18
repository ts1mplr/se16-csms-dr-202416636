CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE stations (
	id BIGSERIAL NOT NULL,
	address VARCHAR(255) NOT NULL,
	lat NUMERIC(9, 6) NOT NULL,
	lon NUMERIC(9, 6) NOT NULL,
	price_per_hour NUMERIC(10, 2) NOT NULL,
	PRIMARY KEY (id),
	CHECK (price_per_hour > 0)
);
CREATE INDEX idx_stations_coords ON stations (lat, lon);
CREATE TABLE users (
	id BIGSERIAL NOT NULL,
	bonus_seconds BIGINT DEFAULT '0' NOT NULL,
	paid_seconds BIGINT DEFAULT '0' NOT NULL,
	username VARCHAR(100) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	is_admin BOOLEAN DEFAULT false NOT NULL,
	balance NUMERIC(12, 0) DEFAULT 0 NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT ck_users_balance_integer CHECK (balance >= 0 AND bonus_seconds >= 0 AND paid_seconds BETWEEN 0 AND 17999),
	UNIQUE (username)
);
CREATE TABLE chargers (
	id BIGSERIAL NOT NULL,
	station_id BIGINT NOT NULL,
	code VARCHAR(50) NOT NULL,
	status_reason VARCHAR(255),
	status VARCHAR(20) DEFAULT 'available' NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_charger_station_code UNIQUE (station_id, code),
	FOREIGN KEY(station_id) REFERENCES stations (id) ON DELETE CASCADE
);
CREATE TABLE reservations (
	id BIGSERIAL NOT NULL,
	user_id BIGINT NOT NULL,
	charger_id BIGINT NOT NULL,
	start_time TIMESTAMP WITH TIME ZONE NOT NULL,
	end_time TIMESTAMP WITH TIME ZONE NOT NULL,
	price_per_hour NUMERIC(12, 2) NOT NULL,
	deposit_amount NUMERIC(12, 2) DEFAULT 0.00 NOT NULL,
	refund_amount NUMERIC(12, 2) DEFAULT 0.00 NOT NULL,
	status VARCHAR(20) DEFAULT 'booked' NOT NULL,
	PRIMARY KEY (id),
	CHECK (start_time < end_time AND price_per_hour > 0),
	CONSTRAINT distinct_charger_slots EXCLUDE USING gist (charger_id WITH =, tstzrange(start_time, end_time) WITH &&) WHERE (status = 'booked'),
	CONSTRAINT distinct_user_slots EXCLUDE USING gist (user_id WITH =, tstzrange(start_time, end_time) WITH &&) WHERE (status = 'booked'),
	FOREIGN KEY(user_id) REFERENCES users (id),
	FOREIGN KEY(charger_id) REFERENCES chargers (id)
);
CREATE INDEX idx_res_charger_status_time ON reservations (charger_id, status, start_time);
CREATE TABLE sessions (
	id BIGSERIAL NOT NULL,
	user_id BIGINT NOT NULL,
	charger_id BIGINT NOT NULL,
	start_time TIMESTAMP WITH TIME ZONE NOT NULL,
	processed_at TIMESTAMP WITH TIME ZONE,
	refund_amount NUMERIC(14, 0) DEFAULT 0 NOT NULL,
	end_time TIMESTAMP WITH TIME ZONE,
	total_amount NUMERIC(12, 2) DEFAULT 0.00 NOT NULL,
	status VARCHAR(20) DEFAULT 'charging' NOT NULL,
	reservation_id BIGINT,
	price_per_hour NUMERIC(12, 2) NOT NULL,
	paid_seconds BIGINT DEFAULT '0' NOT NULL,
	used_bonus BIGINT DEFAULT '0' NOT NULL,
	earned_bonus BIGINT DEFAULT '0' NOT NULL,
	reason VARCHAR(24),
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id),
	FOREIGN KEY(charger_id) REFERENCES chargers (id),
	UNIQUE (reservation_id),
	FOREIGN KEY(reservation_id) REFERENCES reservations (id)
);
CREATE UNIQUE INDEX one_active_charger ON sessions (charger_id) WHERE status='charging';
CREATE UNIQUE INDEX one_active_user ON sessions (user_id) WHERE status='charging';
CREATE TABLE wallet_transactions (
	id BIGSERIAL NOT NULL,
	user_id BIGINT NOT NULL,
	session_id BIGINT,
	reservation_id BIGINT,
	external_ref VARCHAR(64),
	kind VARCHAR(24) NOT NULL,
	status VARCHAR(16) NOT NULL,
	amount NUMERIC(14, 0) NOT NULL,
	paid_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (kind, session_id),
	UNIQUE (kind, reservation_id),
	FOREIGN KEY(user_id) REFERENCES users (id),
	FOREIGN KEY(session_id) REFERENCES sessions (id),
	FOREIGN KEY(reservation_id) REFERENCES reservations (id),
	UNIQUE (external_ref)
);
