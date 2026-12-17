from sqlalchemy import URL


def get_database_url():
    return URL.create(
        drivername='postgresql+psycopg2',
        username='e-a-shpak',
        password='E$a3S7p@rY1xN#pV',
        host='80.250.189.52',
        port=5432,
        database='db_e_a_shpak'
    )