import requests


class AeroplanesAPI:
    """Класс для взаимодействия с API Nominatim и OpenSky Network."""

    def __init__(self):
        """Инициализация URL-адресов API и заголовков запроса."""
        self.nominatim_url = "https://nominatim." + "openstreetmap.org/search"
        self.opensky_url = "https://opensky-network.org" + "/api/states/all"
        self.headers = {"User-Agent": "CourseworkAeroplanesApp/1.0"}

    def get_country_bounds(self, country_name: str) -> dict | None:
        """
        Получает географические границы (bounding box) указанной страны.

        :param country_name: Название страны на английском языке.
        :return: Словарь с координатами границ или None, если страна не найдена.
        """
        params = {
            "country": country_name,
            "format": "json",
            "limit": 1
        }
        response = requests.get(self.nominatim_url, params=params, headers=self.headers)
        response.raise_for_status()
        data = response.json()

        if not data:
            return None

        bbox = data[0]["boundingbox"]
        return {
            "country_name": country_name,
            "lamin": float(bbox[0]),
            "lamax": float(bbox[1]),
            "lomin": float(bbox[2]),
            "lomax": float(bbox[3]),
        }

    def get_aeroplanes(self, bounds: dict) -> list[dict]:
        """
        Получает список воздушных судов, находящихся в воздухе в заданных координатах.

        :param bounds: Словарь с координатами (lamin, lamax, lomin, lomax).
        :return: Список словарей с информацией о самолётах (только с on_ground=False).
        """
        params = {
            "lamin": bounds["lamin"],
            "lamax": bounds["lamax"],
            "lomin": bounds["lomin"],
            "lomax": bounds["lomax"],
        }
        response = requests.get(self.opensky_url, params=params, headers=self.headers)
        response.raise_for_status()
        data = response.json()

        states = data.get("states") or []
        aeroplanes = []

        for state in states:
            on_ground = state[8]
            if on_ground is False:
                callsign = state[1].strip() if state[1] else None
                aeroplanes.append({
                    "icao24": state[0],
                    "callsign": callsign,
                    "origin_country": state[2],
                    "baro_altitude": state[7],
                    "velocity": state[9],
                })

        return aeroplanes
