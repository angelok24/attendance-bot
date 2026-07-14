"""
Вспомогательный скрипт для проверки геокодера Яндекса.
Получает адрес по координатам "долгота,широта".

API-ключ берётся из файла .env (переменная YANDEX_API_KEY),
поэтому его безопасно не хранить в коде.
"""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")


def get_address(coordinat):
    """Возвращает адрес по координатам через геокодер Яндекса."""
    params = {
        "apikey": YANDEX_API_KEY,
        "format": "json",
        "lang": "ru_RU",
        "kind": "house",
        "geocode": coordinat,
    }
    try:
        r = requests.get("https://geocode-maps.yandex.ru/1.x/", params=params)
        data = r.json()
        return (
            data["response"]["GeoObjectCollection"]["featureMember"][0]
            ["GeoObject"]["metaDataProperty"]["GeocoderMetaData"]
            ["AddressDetails"]["Country"]["AddressLine"]
        )
    except Exception:
        return "error"


if __name__ == "__main__":
    # пример: координаты в формате "долгота,широта"
    print(get_address("37.617585,55.751903"))
