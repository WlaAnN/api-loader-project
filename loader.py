import os
import psycopg2
import time
from dotenv import load_dotenv
import requests
from psycopg2.extras import Json, execute_values

load_dotenv()

HOST=os.environ["HOST"]
PORT=os.environ["PORT"]
DBNAME=os.environ["DBNAME"]
USER=os.environ["USER"]
PASSWORD=os.environ["PASSWORD"]

API_BASE_URL=os.environ["API_BASE_URL"]
IDs = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
    11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
    21, 22, 23, 24, 25, 26, 27, 28, 29, 30,
    31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
    41, 42, 43, 44, 45, 46, 47, 48, 49, 50,
    99999999,
]
BATCH_SIZE = 10


def fetch_pokemon(session, pokemon_id):
    for attempt in range(5):
        resp = session.get(f"{API_BASE_URL}/pokemon/{pokemon_id}", timeout=10)
        if resp.status_code == 200:
            return (200, resp.json())
        elif resp.status_code == 404:
            return (404, None)
        elif resp.status_code == 403:
            raise PermissionError("Нет доступа к API")
        elif resp.status_code in (429, 500, 502, 503, 504):
            time.sleep(2)
            continue
        else:
            raise RuntimeError(f"pokemon {pokemon_id}: неожиданный статус {resp.status_code}")
    raise RuntimeError(f"pokemon {pokemon_id}: не удалось после 5 попыток")

def batch_insert(conn, batch):
    sql = """
        INSERT INTO raw_pokemon(
            load_id
            , pokemon_id
            , http_status
            , payload
            )
        VALUES %s
        ON CONFLICT (load_id, pokemon_id) DO NOTHING
    """

    try:
        with conn.cursor() as cur:
            execute_values(cur, sql, batch)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

def main():

    conn = psycopg2.connect(
        host=HOST
        , port=PORT
        , dbname=DBNAME
        , user=USER
        , password=PASSWORD
    )
    try:
        session = requests.Session()
        cur = conn.cursor()
        cur.execute(
            """
                SELECT
                    load_id
                FROM load_log
                WHERE status = 'running';
            """
        )
        load_id = cur.fetchone()
        batch = []

        if load_id:
            current_load_id = load_id[0]
            cur.execute(
                """
                    SELECT
                        pokemon_id
                    FROM raw_pokemon
                    WHERE load_id = %s
                """
                , (current_load_id, )
            )
            rows = cur.fetchall()
            ids_loaded = [row[0] for row in rows]
            ids_to_load = list(set(IDs) - set(ids_loaded))
        else:
            cur.execute(
                """
                    INSERT INTO load_log(
                        run_date
                        )
                    VALUES
                        (current_date)
                    RETURNING load_id;
                """
            )
            current_load_id = cur.fetchone()[0]
            ids_to_load = IDs

        for pokemon_id in ids_to_load:
            status_code, payload = fetch_pokemon(session, pokemon_id)
            batch.append([current_load_id, pokemon_id, status_code,
                              Json(payload) if payload else None])
            if len(batch) == BATCH_SIZE:
                batch_insert(conn, batch)
                batch = []
            else:
                continue
        batch_insert(conn, batch)

        print("iam here")
        cur.execute(
            """
                UPDATE load_log
                SET 
                    status = 'success'
                    , finished_at = NOW()
                    , amount_of_rows = (SELECT COUNT(*) FROM raw_pokemon WHERE load_id = %s)
                WHERE load_id = %s;  
            """
            , (current_load_id, current_load_id)
        )
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    main()
