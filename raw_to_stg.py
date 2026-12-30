import datetime
import os
import psycopg2
from dotenv import load_dotenv
from sql.queries import *

load_dotenv()

PGHOST=os.environ["PGHOST"]
PGPORT=os.environ["PGPORT"]
PGDBNAME=os.environ["PGDBNAME"]
PGUSER=os.environ["PGUSER"]
PGPASSWORD=os.environ["PGPASSWORD"]
TABLENAME="raw_pokemon"

def stg_check(cur, load_id):

    cur.execute(SQL_UNIQUE_ID_CHECK)
    if cur.fetchone():
        return False

    cur.execute(SQL_ID_IS_NOT_NULL_CHECK)
    if cur.fetchone():
        return False

    cur.execute(SQL_ID_TYPE_UNIQUE_CHECK)
    if cur.fetchone():
        return False

    cur.execute(SQL_STG_AMOUNT)
    stg_amount = cur.fetchone()[0]

    cur.execute(SQL_RAW_SUCCESS_AMOUNT, (load_id, ))
    raw_amount = cur.fetchone()[0]
    if stg_amount != raw_amount:
        return False

    cur.execute(SQL_LOAD_ID_CHECK, (load_id, ))
    if cur.fetchone():
        return False

    cur.execute(SQL_EVERY_POKEMON_TYPE_CHECK)
    if cur.fetchone():
        return False

    cur.execute(SQL_TYPE_WITH_NO_POKEMON)
    if cur.fetchone():
        return False

    return True


def main():

    conn = psycopg2.connect(
        host=PGHOST
        , port=PGPORT
        , dbname=PGDBNAME
        , user=PGUSER
        , password=PGPASSWORD
    )

    try:
        cur = conn.cursor()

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
        prev_step = cur.fetchone()
        if not prev_step:
            cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
            cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
            conn.commit()
            raise Exception("Предыдущий этап отсутствует. "
                            "Данный процесс был переведен в статус abandoned, "
                            "Для чистоты данных создайте новый процесс")

        if prev_step[1] != "success":
            cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
            cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
            conn.commit()
            raise Exception("Предыдущий этап не был завершен. "
                            "Данный процесс был переведен в статус abandoned, "
                            "Для чистоты данных создайте новый процесс")

        cur.execute(SQL_STEP_FIND, (load_id, "raw to stg"))
        step_info = cur.fetchone()
        if step_info:
            current_step_status =  step_info[1]
            if current_step_status == "success":
                raise Exception("В рамках текущего процесса данный этап уже отработал. "
                                "Cоздайте новый процесс, чтобы заново выполнить данный этап")

            if current_step_status == "running":
                cur.execute(SQL_INSERT_STG_POKEMON, (load_id, ))
                raws_inserted = cur.rowcount
                cur.execute(SQL_INSERT_STG_POKEMON_TYPE, (load_id, ))

                if not stg_check(cur, load_id):
                    conn.rollback()
                    cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
                    cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
                    conn.commit()
                    raise Exception("В данных есть ошибки. Для получения чистых данных, перезапустите процесс")

                cur.execute(SQL_UPDATE_SUCCESS_STATUS, (raws_inserted, load_id, "raw to stg"))
                conn.commit()
            else:
                cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
                cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
                conn.commit()
                raise Exception("В рамках текущего процесса данный этап был прерван,"
                                "для полноты данных перезапустите процесс")

        else:
            #Создаем новый этап
            cur.execute(SQL_INSERT_NEW_LOAD_STEP, (load_id, "raw to stg"))
            conn.commit()

            #Заполняем stg таблицы
            cur.execute(SQL_INSERT_STG_POKEMON, (load_id, ))
            raws_inserted = cur.rowcount
            cur.execute(SQL_INSERT_STG_POKEMON_TYPE, (load_id, ))

            if not stg_check(cur, load_id):
                conn.rollback()
                cur.execute(SQL_ABANDON_PROCESS, (load_id, ))
                cur.execute(SQL_ABANDON_ALL_STEPS, (load_id, ))
                conn.commit()
                raise Exception("В данных есть ошибки. Для получения чистых данных, перезапустите процесс")

            #Обновляем статус этапа
            cur.execute(SQL_UPDATE_SUCCESS_STATUS, (raws_inserted, load_id, "raw to stg"))
            conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    main()