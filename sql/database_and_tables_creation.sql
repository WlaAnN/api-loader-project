CREATE DATABASE api_loader;

-- Тут нужно создать query tool конкретно для этой базы и потом переходить к следующим запросам

CREATE TABLE load_log(
	load_id BIGSERIAL PRIMARY KEY
	, status VARCHAR(20) NOT NULL DEFAULT 'running'
	, started_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
	, finished_at TIMESTAMPTZ
	, run_date DATE NOT NULL
	, amount_of_rows INT
);

CREATE TABLE raw_pokemon(
	load_id BIGINT NOT NULL REFERENCES load_log(load_id)
	, pokemon_id BIGINT NOT NULL
	, http_status INT NOT NULL
	, payload JSONB
	, loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
	, PRIMARY KEY (load_id, pokemon_id)
);