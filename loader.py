import os
import psycopg2
from dotenv import load_dotenv


def main():

    load_dotenv()

    conn = psycopg2.connect(
        host=os.environ["HOST"]
        , port=os.environ["PORT"]
        , dbname=os.environ["DBNAME"]
        , user=os.environ["USER"]
        , password=os.environ["PASSWORD"]
    )


if __name__ == "__main__":
    main()
