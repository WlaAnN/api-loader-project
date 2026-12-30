--Создание базы

CREATE DATABASE api_loader;

-- Тут нужно создать query tool конкретно для этой базы и потом переходить к следующим запросам

--Создание логирующих таблиц
DROP TABLE IF EXISTS load_run CASCADE;
CREATE TABLE load_run(
	load_id BIGSERIAL PRIMARY KEY
	, table_name TEXT NOT NULL
	, run_date DATE
	, started_at TIMESTAMPTZ DEFAULT NOW()
	, finished_at TIMESTAMPTZ
	, status TEXT NOT NULL DEFAULT 'running'
);

DROP INDEX IF EXISTS ux_load_run_running;
CREATE UNIQUE INDEX ux_load_run_running
    ON load_run (table_name)
    WHERE status = 'running';

DROP TABLE IF EXISTS load_step;
CREATE TABLE load_step(
	load_id BIGINT NOT NULL REFERENCES load_run(load_id)
	, step TEXT NOT NULL
	, status VARCHAR(20) NOT NULL DEFAULT 'running'
	, started_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
	, finished_at TIMESTAMPTZ
	, amount_of_rows INT
	, PRIMARY KEY (load_id, step)
);

--Создание raw таблиц
DROP TABLE IF EXISTS raw_pokemon;
CREATE TABLE raw_pokemon(
	load_id BIGINT NOT NULL REFERENCES load_run(load_id)
	, pokemon_id BIGINT NOT NULL
	, http_status INT NOT NULL
	, payload JSONB
	, loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
	, PRIMARY KEY (load_id, pokemon_id)
);

--Создание stg таблиц
DROP TABLE IF EXISTS stg_pokemon;
CREATE TABLE stg_pokemon(
	load_id BIGINT NOT NULL
	, pokemon_id BIGINT PRIMARY KEY
	, name TEXT
	, height INT
	, weight INT
	, species_name TEXT
);

DROP TABLE IF EXISTS stg_pokemon_type;
CREATE TABLE stg_pokemon_type(
	load_id BIGINT NOT NULL
	, pokemon_id BIGINT NOT NULL
	, slot INT
	, type_name TEXT NOT NULL
	, PRIMARY KEY(pokemon_id, type_name)
);
