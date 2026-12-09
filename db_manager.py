import psycopg2
from config import DB_CONFIG


class DBManager:
    """Класс для управления базой данных PostgreSQL (создание, запись и выборка данных)."""

    def __init__(self, db_config: dict = DB_CONFIG):
        """
        Инициализация менеджера БД с параметрами подключения.

        :param db_config: Словарь с параметрами подключения к PostgreSQL.
        """
        self.db_config = db_config

    def _execute_query(self, query: str, params: tuple = None, fetch: bool = True):
        """
        Вспомогательный метод для выполнения SQL-запросов.

        :param query: SQL-запрос.
        :param params: Параметры для подстановки в запрос.
        :param fetch: Флаг, указывающий нужно ли возвращать результат выборки.
        :return: Список кортежей с результатами или None.
        """
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    if fetch:
                        return cur.fetchall()
        finally:
            conn.close()

    def create_tables(self) -> None:
        """Создает таблицы countries и aeroplanes, если они ещё не существуют."""
        query = """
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
        """
        self._execute_query(query, fetch=False)

    def clear_tables(self) -> None:
        """Очищает таблицы и сбрасывает счётчики первичных ключей."""
        query = "TRUNCATE TABLE aeroplanes, countries RESTART IDENTITY CASCADE;"
        self._execute_query(query, fetch=False)

    def insert_country(self, bounds: dict) -> int:
        """
        Добавляет страну в таблицу countries и возвращает её ID.

        :param bounds: Словарь с названием страны и её координатами.
        :return: Идентификатор добавленной записи (country_id).
        """
        query = """
            INSERT INTO countries (country_name, lamin, lamax, lomin, lomax)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING country_id;
        """
        params = (
            bounds["country_name"],
            bounds["lamin"],
            bounds["lamax"],
            bounds["lomin"],
            bounds["lomax"],
        )
        result = self._execute_query(query, params, fetch=True)
        return result[0][0]

    def insert_aeroplanes(self, aeroplanes: list[dict], country_id: int) -> None:
        """
        Сохраняет список самолётов в таблицу aeroplanes.

        :param aeroplanes: Список словарей с данными о самолётах.
        :param country_id: ID страны, в воздушном пространстве которой они находятся.
        """
        if not aeroplanes:
            return

        query = """
            INSERT INTO aeroplanes (
                icao24, callsign, origin_country, velocity, baro_altitude, country_id
            )
            VALUES (%s, %s, %s, %s, %s, %s);
        """
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn:
                with conn.cursor() as cur:
                    data = [
                        (
                            plane["icao24"],
                            plane["callsign"],
                            plane["origin_country"],
                            plane["velocity"],
                            plane["baro_altitude"],
                            country_id,
                        )
                        for plane in aeroplanes
                    ]
                    cur.executemany(query, data)
        finally:
            conn.close()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Возвращает список стран и количество самолётов в каждой из них."""
        query = """
            SELECT c.country_name, COUNT(a.aeroplane_id) AS aeroplanes_count
            FROM countries c
            LEFT JOIN aeroplanes a ON c.country_id = a.country_id
            GROUP BY c.country_name
            ORDER BY aeroplanes_count DESC;
        """
        return self._execute_query(query)

    def get_all_aeroplanes(self) -> list[tuple]:
        """Возвращает список всех самолётов из базы данных."""
        query = """
            SELECT c.country_name, a.icao24, a.callsign, a.origin_country, a.velocity, a.baro_altitude
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id;
        """
        return self._execute_query(query)

    def get_avg_speed(self) -> float:
        """Вычисляет и возвращает среднюю скорость всех самолётов в базе."""
        query = """
            SELECT AVG(velocity)
            FROM aeroplanes
            WHERE velocity IS NOT NULL;
        """
        result = self._execute_query(query)
        avg_speed = result[0][0]
        return round(float(avg_speed), 2) if avg_speed is not None else 0.0

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Возвращает самолёты, скорость которых превышает среднюю по базе."""
        query = """
            SELECT c.country_name, a.callsign, a.origin_country, a.velocity
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id
            WHERE a.velocity > (
                SELECT AVG(velocity)
                FROM aeroplanes
                WHERE velocity IS NOT NULL
            )
            ORDER BY a.velocity DESC;
        """
        return self._execute_query(query)

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """
        Ищет самолёты по частичному совпадению в позывном (callsign).

        :param keyword: Подстрока для поиска в позывном.
        :return: Список найденных самолётов.
        """
        query = """
            SELECT c.country_name, a.callsign, a.origin_country, a.velocity
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id
            WHERE a.callsign ILIKE %s;
        """
        return self._execute_query(query, (f"%{keyword}%",))
