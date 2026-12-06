-- Energy billing schema

-- Energy service (meter) of a client
CREATE TABLE services (
    id_service    INTEGER  NOT NULL,
    id_market     INTEGER  NOT NULL,
    cdi           INTEGER  NOT NULL,
    voltage_level SMALLINT NOT NULL,
    CONSTRAINT pk_services PRIMARY KEY (id_service),
    CONSTRAINT ck_services_voltage_level CHECK (voltage_level IN (1, 2, 3))
);

-- One row per service and hour
CREATE TABLE records (
    id_record        INTEGER   NOT NULL,
    id_service       INTEGER   NOT NULL,
    record_timestamp TIMESTAMP NOT NULL,
    CONSTRAINT pk_records PRIMARY KEY (id_record),
    CONSTRAINT fk_records_service
        FOREIGN KEY (id_service) REFERENCES services (id_service),
    CONSTRAINT uq_records_service_timestamp
        UNIQUE (id_service, record_timestamp)
);

-- the unique above starts with id_service, so it doesn't help
-- queries that filter only by time like the system load
CREATE INDEX ix_records_record_timestamp ON records (record_timestamp);

-- Consumed energy (kWh) per record
CREATE TABLE consumption (
    id_record INTEGER        NOT NULL,
    value     NUMERIC(12, 4) NOT NULL,
    CONSTRAINT pk_consumption PRIMARY KEY (id_record),
    CONSTRAINT fk_consumption_record
        FOREIGN KEY (id_record) REFERENCES records (id_record) ON DELETE CASCADE,
    CONSTRAINT ck_consumption_value CHECK (value >= 0)
);

-- Injected energy (kWh) per record
CREATE TABLE injection (
    id_record INTEGER        NOT NULL,
    value     NUMERIC(12, 4) NOT NULL,
    CONSTRAINT pk_injection PRIMARY KEY (id_record),
    CONSTRAINT fk_injection_record
        FOREIGN KEY (id_record) REFERENCES records (id_record) ON DELETE CASCADE,
    CONSTRAINT ck_injection_value CHECK (value >= 0)
);

-- Tariff components ($/kWh) by market, voltage level and cdi
-- cdi is only used for voltage level 1, for levels 2 and 3 is NULL
CREATE TABLE tariffs (
    id_tariff     INTEGER GENERATED ALWAYS AS IDENTITY,
    id_market     INTEGER        NOT NULL,
    voltage_level SMALLINT       NOT NULL,
    cdi           INTEGER,
    g             NUMERIC(14, 8) NOT NULL,
    t             NUMERIC(14, 8) NOT NULL,
    d             NUMERIC(14, 8) NOT NULL,
    r             NUMERIC(14, 8) NOT NULL,
    c             NUMERIC(14, 8) NOT NULL,
    p             NUMERIC(14, 8) NOT NULL,
    cu            NUMERIC(14, 8) NOT NULL,
    CONSTRAINT pk_tariffs PRIMARY KEY (id_tariff),
    CONSTRAINT uq_tariffs_market_level_cdi
        UNIQUE NULLS NOT DISTINCT (id_market, voltage_level, cdi),
    CONSTRAINT ck_tariffs_voltage_level CHECK (voltage_level IN (1, 2, 3)),
    CONSTRAINT ck_tariffs_cdi CHECK (
        (voltage_level = 1 AND cdi IS NOT NULL)
        OR (voltage_level IN (2, 3) AND cdi IS NULL)
    )
);

-- Hourly energy price from XM ($/kWh)
CREATE TABLE xm_data_hourly_per_agent (
    record_timestamp TIMESTAMP      NOT NULL,
    value            NUMERIC(16, 10) NOT NULL,
    CONSTRAINT pk_xm_data_hourly_per_agent PRIMARY KEY (record_timestamp)
);
