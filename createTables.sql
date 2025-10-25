CREATE TABLE IF NOT EXISTS station(
	vgn_code INTEGER PRIMARY KEY NOT NULL UNIQUE,
	name TEXT NOT NULL,
	latitude REAL,
	longitude REAL
);

CREATE TABLE IF NOT EXISTS station_has_transport(
	station_vgn_code INTEGER NOT NULL 
		REFERENCES station(vgn_code) ON UPDATE CASCADE ON DELETE CASCADE,
	transport_type TEXT NOT NULL
		CHECK (transport_type IN ('subway', 'tram', 'bus')),
	PRIMARY KEY(station_vgn_code, transport_type)
);

CREATE TABLE IF NOT EXISTS journey(
	id INTEGER PRIMARY KEY NOT NULL UNIQUE,
	line TEXT,
	direction INTEGER,
	destination_text TEXT,
	operating_day INTEGER,
	transport_type TEXT
		CHECK (transport_type IN ('subway', 'tram', 'bus')),
	vehicle_id TEXT,
	utilization TEXT,
	cancelled INTEGER NOT NULL
		CHECK (cancelled IN (0, 1)),
	additional_journey INTEGER
		CHECK (additional_journey IN (0, 1))
);


CREATE TABLE IF NOT EXISTS stop(
	id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL UNIQUE,
	station_vgn_code INTEGER
		REFERENCES station(vgn_code) ON UPDATE CASCADE ON DELETE RESTRICT,
	journey_id INTEGER NOT NULL
		REFERENCES journey(id) ON UPDATE CASCADE ON DELETE RESTRICT,
	stop_point TEXT,
	planned_arrival INTEGER,
	planned_departure INTEGER,
	actual_arrival INTEGER,
	actual_departure INTEGER,
	boarding Integer NOT NULL
		CHECK (boarding IN (0, 1)),
	deboarding INTEGER NOT NULL
		CHECK (deboarding IN (0, 1)),
	extra_stop INTEGER NOT NULL
		CHECK (extra_stop IN (0, 1)),
	drive_through INTEGER NOT NULL
		CHECK (drive_through IN (0, 1))
);
