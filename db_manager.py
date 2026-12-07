import psycopg2
from config import DB_CONFIG


class DBManager:

    def __init__(self, db_config: dict = DB_CONFIG):
        self.db_config = db_config

    def _execute_query(self, query: str, params: tuple = None) -> list[tuple]:
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    return cur.fetchall()
        finally:
            conn.close()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        query = """
            SELECT c.country_name, COUNT(a.aeroplane_id) AS aeroplanes_count
            FROM countries c
            LEFT JOIN aeroplanes a ON c.country_id = a.country_id
            GROUP BY c.country_name
            ORDER BY aeroplanes_count DESC;
        """
        return self._execute_query(query)

    def get_all_aeroplanes(self) -> list[tuple]:
        query = """
            SELECT c.country_name, a.icao24, a.callsign, a.origin_country, a.velocity, a.baro_altitude
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id;
        """
        return self._execute_query(query)

    def get_avg_speed(self) -> float:
        query = """
            SELECT AVG(velocity)
            FROM aeroplanes
            WHERE velocity IS NOT NULL;
        """
        result = self._execute_query(query)
        avg_speed = result[0][0]
        return round(float(avg_speed), 2) if avg_speed is not None else 0.0

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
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
        query = """
            SELECT c.country_name, a.callsign, a.origin_country, a.velocity
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id
            WHERE a.callsign ILIKE %s;
        """
        return self._execute_query(query, (f"%{keyword}%",))
