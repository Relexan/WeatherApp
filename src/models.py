from dataclasses import dataclass
from datetime import date
from typing import List


@dataclass
class City:
    """
    Shows and Represents a city with its name,latitude and longitude

    Attributes:
        name (str): Name of the city
        lat (float): Latitude of the city
        lon (float): Longitude of the city
    """
    name: str
    lat: float
    lon: float


@dataclass
class CurrentWeather:
    """
    Shows and Represents the current weather conditions

    Attributes:
        temp_c (float): Current temperature
        description (str): Weather condition description
        wind_kph (float): Wind speed in kilometers per hour
        humidity (float): Humidity in percent
    """
    temp_c: float
    description: str
    wind_kph: float
    humidity: float


@dataclass
class DailyForecast:
    """
    Represents the weather forecast for a single day

    Attributes:
        day (date): The calendar date of the forecast
        tmin (float): The minimum temperature
        tmax (float): The maximum temperature
        description (str): Description of the weather
        weathercode (int): The weather code corresponding to the day's weather conditions
    """
    day: date
    tmin: float
    tmax: float
    description: str
    weathercode: int


@dataclass
class WeatherBundle:
    """
    Represents the weather for a city.Includes
    current conditions and a daily forecast

    Attributes:
        city: City information
        current: Current weather conditions
        daily: List of daily forecasts
    """
    city: City
    current: CurrentWeather
    daily: List[DailyForecast]


