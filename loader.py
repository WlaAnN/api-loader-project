import datetime
import os
import psycopg2
import time
from dotenv import load_dotenv
import requests
from psycopg2.extras import Json, execute_values
from sql.queries import *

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
    try:
        with conn.cursor() as cur:
            execute_values(cur, SQL_BATCH_INSERT, batch)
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
        cur.execute(SQL_RUNNING_PROCESS_FIND)
        load_id_and_date = cur.fetchone()
        batch = []

        if load_id_and_date:
            current_load_id = load_id_and_date[0]
            run_date = load_id_and_date[1]
            if run_date == datetime.date.today():
                cur.execute(
                    SQL_LOADED_IDS_FIND
                    , (current_load_id, )
                )
                rows = cur.fetchall()
                ids_loaded = [row[0] for row in rows]
                ids_to_load = list(set(IDs) - set(ids_loaded))
            else:
                cur.execute(
                    SQL_ABANDON_LOAD
                    , (current_load_id, )
                )
                cur.execute(
                    SQL_INSERT_NEW_LOAD_PROCESS
                )
                current_load_id = cur.fetchone()[0]
                ids_to_load = IDs
        else:
            cur.execute(SQL_INSERT_NEW_LOAD_PROCESS)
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

        cur.execute(
            SQL_UPDATE_SUCCESS_STATUS
            , (current_load_id, current_load_id)
        )
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    main()
