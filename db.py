import psycopg2
from config import Config

def get_db_connection():
    connection = psycopg2.connect(
        dbname=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        options=f'-c search_path={Config.DB_SCHEMA}'
    )

    return connection