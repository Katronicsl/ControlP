from sqlalchemy import URL
from config import Config


def get_database_url():
    return URL.create(
        drivername='postgresql+psycopg2',
        username=Config.DB_USER,
        password=Config.DB_PASSWORD,
        host=Config.DB_HOST,
        port=int(Config.DB_PORT),
        database=Config.DB_NAME
    )