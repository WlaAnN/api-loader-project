import datetime
import os
import psycopg2
import time
from dotenv import load_dotenv
import requests
from psycopg2.extras import Json, execute_values
from sql.queries import *

load_dotenv()

PGHOST=os.environ["PGHOST"]
PGPORT=os.environ["PGPORT"]
PGDBNAME=os.environ["PGDBNAME"]
PGUSER=os.environ["PGUSER"]
PGPASSWORD=os.environ["PGPASSWORD"]
TABLENAME="raw_pokemon"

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
            time.sleep(2**attempt)
            continue
        else:
            raise RuntimeError(f"pokemon {pokemon_id}: неожиданный статус {resp.status_code}")
    raise RuntimeError(f"pokemon {pokemon_id}: не удалось после 5 попыток")

def batch_insert(conn, batch):
    try:
        with conn.cursor() as cur:
            execute_values(cur, SQL_BATCH_INSERT, batch)
        conn.commit()
        return cur.rowcount
    except Exception:
        conn.rollback()
        raise

def main():

    conn = psycopg2.connect(
        host=PGHOST
        , port=PGPORT
        , dbname=PGDBNAME
        , user=PGUSER
        , password=PGPASSWORD
    )
    try:
        session = requests.Session()
        cur = conn.cursor()

        #проверка, создан ли процесс
        cur.execute(SQL_RUNNING_PROCESS_FIND, (TABLENAME, ))
        load_run_id = cur.fetchone()

        if not load_run_id:
            raise Exception("Нет теущего процесса")

        load_id = load_run_id[0]
        load_date = load_run_id[1]
        if load_date != datetime.date.today():
            cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
            cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
            conn.commit()
            raise Exception("Последний процесс датируется другой датой. "
                            "Данный процесс был переведен в статус abandoned, "
                            "создайте новый процесс")


        cur.execute(SQL_STEP_FIND, (load_id, "api to raw"))
        step_id_date_status = cur.fetchone()
        batch = []
        rows_inserted = 0
        if step_id_date_status:
            current_step_status =  step_id_date_status[1]
            if current_step_status == "success":
                raise Exception("В рамках текущего процесса данный этап уже отработал. "
                                "Cоздайте новый процесс, чтобы заново выполнить данный этап")


            if current_step_status == 'running':
                cur.execute(
                    SQL_LOADED_IDS_FIND
                    , (load_id, )
                )
                rows = cur.fetchall()
                ids_loaded = [row[0] for row in rows]
                ids_to_load = list(set(IDs) - set(ids_loaded))
            else:
                cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
                cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
                conn.commit()
                raise Exception("В рамках текущего процесса данный этап был прерван,"
                                "для полноты данных перезапустите процесс")
        else:
            cur.execute(SQL_INSERT_NEW_LOAD_STEP, (load_id, "api to raw"))
            ids_to_load = IDs

        for pokemon_id in ids_to_load:
            status_code, payload = fetch_pokemon(session, pokemon_id)
            batch.append([load_id, pokemon_id, status_code,
                              Json(payload) if payload else None])
            if len(batch) == BATCH_SIZE:
                rows_inserted += batch_insert(conn, batch)
                batch = []

        if batch:
            rows_inserted += batch_insert(conn, batch)

        cur.execute(
            SQL_UPDATE_SUCCESS_STATUS
            , (rows_inserted, load_id, "api to raw")
        )
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    main()
