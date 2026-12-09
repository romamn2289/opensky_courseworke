import time
from api import AeroplanesAPI
from db_manager import DBManager


def save_data_to_db(countries: list[str], api: AeroplanesAPI, db_manager: DBManager) -> dict[str, int]:
    """
    Загружает данные о странах и самолётах из API и сохраняет их в базу данных.

    :param countries: Список названий стран для загрузки.
    :param api: Экземпляр клиента AeroplanesAPI.
    :param db_manager: Экземпляр менеджера базы данных DBManager.
    :return: Словарь формата {страна: количество_загруженных_самолётов}.
    """
    db_manager.create_tables()
    db_manager.clear_tables()

    stats = {}

    for country in countries:
        bounds = api.get_country_bounds(country)
        if not bounds:
            stats[country] = 0
            continue

        country_id = db_manager.insert_country(bounds)
        planes = api.get_aeroplanes(bounds)
        db_manager.insert_aeroplanes(planes, country_id)

        stats[country] = len(planes)
        time.sleep(1)

    return stats
