import os
import json
import csv
from datetime import datetime
from typing import List
from .models import City

# Paths for the storing data
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
FAV_PATH = os.path.join(DATA_DIR, "favorites.json")
HIST_PATH = os.path.join(DATA_DIR, "history.csv")

def _ensure_data_dir() -> None:
    """
    Ensure that the data directory exists. If it doesn't exists,
    this function creates the folder automatically.
    """
    os.makedirs(DATA_DIR, exist_ok=True)


def load_favorites() -> List[City]:
    """
    Load the list of favorite cities from the favorites.json file.

    :return: A list of City objects
    :raises: Returns an empty list if the file is missing or corrupted
    """
    _ensure_data_dir()
    if not os.path.exists(FAV_PATH):
        return []
    try:
        with open(FAV_PATH, "r", encoding="utf-8") as file:
            favorites_data = json.load(file)
        return [City(entry["name"], float(entry["lat"]), float(entry["lon"])) for entry in favorites_data]
    except Exception:
        # In case of an invalid file return an empty list
        return []


def save_favorites(cities: List[City]) -> None:
    """
    Save the list of favorite cities to the favorites.json file.

    :param cities: List of City objects to save
    """
    _ensure_data_dir()
    with open(FAV_PATH, "w", encoding="utf-8") as file:
        json.dump([dict(name=city.name, lat=city.lat, lon=city.lon) for city in cities],file,ensure_ascii=False,indent=2)


def append_history(city_name: str, temp_c: float) -> None:
    """
    Append data to the history.csv file.This file contains
    the timestamp, city's name and the temperature

    :param city_name: Name of the city
    :param temp_c: Current temperature
    """
    _ensure_data_dir()
    file_exists = os.path.exists(HIST_PATH)

    with open(HIST_PATH, "a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            # if file doesn't exists,file is being created for the first time
            writer.writerow(["timestamp", "city", "temp_c"])

        writer.writerow([datetime.now().isoformat(timespec="seconds"), city_name, f"{temp_c:.1f}"])

