import time
import psycopg2
from config import DB_CONFIG
from api import AeroplanesAPI

def create_tables() -> None:
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS countries (
                        country_id SERIAL PRIMARY KEY,
                        country_name VARCHAR(100) UNIQUE NOT NULL,
                        lamin FLOAT NOT NULL,
                        lamax FLOAT NOT NULL,
                        lomin FLOAT NOT NULL,
                        lomax FLOAT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS aeroplanes (
                        aeroplane_id SERIAL PRIMARY KEY,
                        icao24 VARCHAR(20) NOT NULL,
                        callsign VARCHAR(20),
                        origin_country VARCHAR(100),
                        velocity FLOAT,
                        baro_altitude FLOAT,
                        country_id INT REFERENCES countries(country_id) ON DELETE CASCADE
                    );
                """)
    finally:
        conn.close()

def save_data_to_db(countries: list[str]) -> None:
    create_tables()
    api = AeroplanesAPI()
    conn = psycopg2.connect(**DB_CONFIG)

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE TABLE aeroplanes, countries RESTART IDENTITY CASCADE;")

                for country in countries:
                    print(f"Загружаем данные для страны: {country}...")
                    bounds = api.get_country_bounds(country)
                    if not bounds:
                        print(f"Не удалось найти координаты для {country}")
                        continue

                    cur.execute(
                        """
                        INSERT INTO countries (country_name, lamin, lamax, lomin, lomax)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING country_id;
                        """,
                        (
                            bounds["country_name"],
                            bounds["lamin"],
                            bounds["lamax"],
                            bounds["lomin"],
                            bounds["lomax"],
                        )
                    )
                    country_id = cur.fetchone()[0]

                    planes = api.get_aeroplanes(bounds)
                    for plane in planes:
                        cur.execute(
                            """
                            INSERT INTO aeroplanes (
                                icao24, callsign, origin_country, velocity, baro_altitude, country_id
                            )
                            VALUES (%s, %s, %s, %s, %s, %s);
                            """,
                            (
                                plane["icao24"],
                                plane["callsign"],
                                plane["origin_country"],
                                plane["velocity"],
                                plane["baro_altitude"],
                                country_id,
                            )
                        )

                    print(f"Сохранено самолетов для {country}: {len(planes)}")
                    time.sleep(1)

    finally:
        conn.close()

if __name__ == "__main__":
    selected_countries = ["Canada", "Germany", "Spain", "Japan"]
    save_data_to_db(selected_countries)
    print("Загрузка в базу данных успешно завершена!")
