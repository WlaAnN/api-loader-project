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

INSERT INTO load_log(
	run_date
)
VALUES
(CURRENT_DATE)
RETURNING load_id;

ALTER USER postgres WITH PASSWORD 'postgres';

SELECT
	*
FROM load_log

SELECT 
	payload
FROM raw_pokemon
LIMIT 5
WHERE load_id = 9

UPDATE load_log 
SET run_date = '2026-12-12'
WHERE load_id = 8

TRUNCATE raw_pokemon, load_log RESTART IDENTITY;

SELECT
	r.pokemon_id
	, (p.payload ->> 'slot')::INT AS slot
	, (p.payload -> 'type' ->> 'name')::VARCHAR(50) AS type
FROM raw_pokemon r
CROSS JOIN LATERAL jsonb_array_elements(r.payload -> 'types') as p(payload)

CREATE TABLE stg_pokemone(
	load_id BIGINT NOT NULL
	, pokemon_id BIGINT PRIMARY KEY
	, name VARCHAR(50) 
	, height INT
	, weight INT
	, species_name VARCHAR(50)
)

INSERT INTO load_run(
	table_name
	, run_date
)
VALUES
	('raw_pokemon', CURRENT_DATE)


SELECT
	*
FROM load_run

SELECT
	*
FROM load_step

SELECT
	*
FROM raw_pokemon

SELECT
	pokemon_id
FROM stg_pokemon
GROUP BY pokemon_id
HAVING COUNT(*) > 1

SELECT
	load_id
FROM stg_pokemon
WHERE pokemon_id IS NULL

SELECT
	pokemon_id
	, type_name
FROM stg_pokemon_type
GROUP BY pokemon_id, type_name
HAVING COUNT(*) > 1

SELECT
	COUNT(*)
FROM raw_pokemon
WHERE load_id = 1 AND http_status = 200

SELECT
	*
FROM stg_pokemon p
LEFT JOIN stg_pokemon_type t
ON p.pokemon_id = t.pokemon_id
WHERE t.type_name IS NULL









	
