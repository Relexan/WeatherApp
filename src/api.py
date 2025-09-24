from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol, Tuple, List, Dict
import requests
from .models import City, CurrentWeather, DailyForecast, WeatherBundle

# Setting WeatherService Protocol
class WeatherService(Protocol):
    """
    Weather Protocol for the interface services

    geocode_city: Converts the city's name into latitude and longitude.
    fetch_weather: Fetches the weather for the city
    """

    def geocode_city(self, name: str) -> Tuple[float, float]:
        """
        Converts the city's information as latitude and longitude.

        :param name: City name as a string
        :return: Tuple containing latitude and longitude
        :raises LookupError: if the city cannot be found raises LookupError
        :raises ConnectionError: if the geocoding service is unreachable raises ConnectionError
        """
        ...

    def fetch_weather(self, lat: float, lon: float, name_hint: str) -> WeatherBundle:
        """
        Fetches the weather for the city

        :param lat: Latitude of the city's location
        :param lon: Longitude of the city's location
        :param name_hint: Name of the city
        :return: Returns WeatherBundle contains current and forecasted weather
        :raises ConnectionError: Gives ConnectionError if connection is unreachable or fails
        """
        ...


# API Implementation
@dataclass
class RealWeatherService:
    """
    Weather service implementation
    """
    #Creates session for the API requests
    session: requests.Session = requests.Session()

    # API endpoints as URL's
    GEO_URL: str = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL: str = "https://api.open-meteo.com/v1/forecast"

    # Timeout in seconds for API requests
    TIMEOUT: float = 10.0

    # Code_Map is mapping from weather codes to descriptions
    CODE_MAP: Dict[int, str] = None

    def __post_init__(self):
        """Initialize the weather code map if it has not been set before"""
        if self.CODE_MAP is None:
            self.CODE_MAP = {
                0: "Clear sky",
                1: "Mainly clear",
                2: "Partly cloudy",
                3: "Overcast",
                45: "Fog",
                48: "Depositing rime fog",
                51: "Light drizzle",
                53: "Moderate drizzle",
                55: "Dense drizzle",
                61: "Slight rain",
                63: "Moderate rain",
                65: "Heavy rain",
                71: "Slight snow",
                73: "Moderate snow",
                75: "Heavy snow",
                80: "Rain showers",
                81: "Rain showers",
                82: "Heavy rain showers",
                95: "Thunderstorm",
                96: "Thunderstorm with slight hail",
                99: "Thunderstorm with heavy hail",
            }

    def weather_description_from_code(self, code: int) -> str:
        """
            Returns a readable weather description from code.It basically returns
            a weather condition as readable string instead of numeric weather code.

            :param code: Weather condition code
            :return: Returns weather description
            :raises Exception: Returns "partly cloudy" in case something goes wrong
            """
        try:
            return self.CODE_MAP.get(int(code), f"Code {code}")
        except (ValueError, TypeError):
            return "partly cloudy"


    def geocode_city(self, name: str) -> Tuple[float, float]:
        """
        Convert a city name into latitude and longitude using the Weather API.

        :param name: Parameter is city's name
        :return: returns a tuple containing latitude and longitude
        :raises LookupError: if the city cannot be found or matched
        :raises ConnectionError: if the geocoding service is unreachable or connection fails
        """
        normalized_name = name.strip().lower()
        # Query parameters for the geocoding API request
        params = {
            "name": name,
            "count": 1,
            "language": "en",
            "format": "json",
            "min_population": 5000
        }

        # Sending request to Weather GEO API and parsing the JSON response.If the request fails raise a ConnectionError
        try:
            response = self.session.get(self.GEO_URL, params=params, timeout=self.TIMEOUT)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException:
            raise ConnectionError("Could not connect to the geocoding service.")
        #Getting results
        results = data.get("results") or []
        if not results:
            raise LookupError("City not found.")
        # Getting the first result and saving it as top
        top = results[0]
        candidate = str(top.get("name", "")).lower()

        # Strict match for the exact name equality.Ensures city name is exactly the same.
        if candidate != normalized_name:
            raise LookupError("City not found,please enter the exact city name.")
        # Setting lat,lon and returning it
        lat = float(top["latitude"])
        lon = float(top["longitude"])
        return lat, lon

    def fetch_weather(self, lat: float, lon: float, name_hint: str) -> WeatherBundle:
        """
        Fetch current and forecasted weather data for the city using
        the Weather API.

        :param lat: Latitude of the city
        :param lon: Longitude of the city
        :param name_hint: City name to be associated with the weather data
        :return: Returns WeatherBundle object containing
                 City's name,latitude and longitude
                 CurrentWeather parameters such as temperature, wind speed, description and humidity
                 List of DailyForecast 14 day min/max temperature forecast
        :raises LookupError: if the forecast data cannot be parsed or is missing
        :raises ConnectionError: if the weather service is unreachable or request fails
        """
        # Query parameters for the weather API request
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": "true",
            "daily": "temperature_2m_max,temperature_2m_min,weathercode",
            "hourly": "relativehumidity_2m",
            "timezone": "auto",
            "forecast_days": 14,
        }

        # Sending request to FORECAST API and parsing the JSON response.If the request fails raise a ConnectionError
        try:
            response = self.session.get(self.FORECAST_URL, params=params, timeout=self.TIMEOUT)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException:
            raise ConnectionError("Could not connect to the weather service.")

        # Fetching the current weather data,for safety using 'or' and setting safe default values
        cur = data.get("current_weather") or {}
        temp_c = float(cur.get("temperature") or 0.0)
        wind_kph = float(cur.get("windspeed") or 0.0)
        cur_code = int(cur.get("weathercode") or 0)
        cur_desc = self.weather_description_from_code(cur_code)

        # Fetching the hourly and humidity data
        hourly = data.get("hourly", {})
        humidity_list = hourly.get("relativehumidity_2m", [0.0])
        humidity = float(humidity_list[0])

        # Fetching daily weather data,dates,tmax,tmin,codes and for safety using 'or' and setting safe default values
        daily = data.get("daily") or {}
        dates = daily.get("time") or []
        tmax = daily.get("temperature_2m_max") or []
        tmin = daily.get("temperature_2m_min") or []
        codes = daily.get("weathercode") or []

        # Build the list of daily forecasts for minimum 14 days
        days_num = min(14, len(dates), len(tmax), len(tmin))

        # Crete an empty list to hold the daily forecasts
        daily_list: List[DailyForecast] = []
        # Iterate through the number of forecasted days
        for i in range(days_num):
            day = datetime.strptime(dates[i], "%Y-%m-%d").date()
            #Get the weather code
            if i < len(codes):
                weather_code = codes[i]
            else:
                weather_code = None
            # Convert the weather_code to an integer
            if weather_code is not None:
                weather_code = int(weather_code)
            else:
                weather_code = None
            # If a weather code exists, convert it into readable description
            if weather_code is not None:
                day_description = self.weather_description_from_code(weather_code)
            else:
                day_description = cur_desc


            # Create a DailyForecast object with the parsed data
            daily_list.append(
                DailyForecast(
                    day=day,
                    tmin=float(tmin[i]),
                    tmax=float(tmax[i]),
                    description=day_description,
                    weathercode=weather_code
                )
            )

        # If for some reason there is no forecast data is available at the moment,today's temperature is set up instead
        if not daily_list:
            daily_list = [DailyForecast(
                day=date.today(),
                tmin=float(temp_c),
                tmax=float(temp_c),
                description=cur_desc,
                weathercode=cur_code
            )]

        # Wraps everything into the model objects
        city = City(name=name_hint, lat=lat, lon=lon)
        current = CurrentWeather(temp_c=temp_c, description=cur_desc, wind_kph=wind_kph, humidity=humidity)
        return WeatherBundle(city=city, current=current, daily=daily_list)


