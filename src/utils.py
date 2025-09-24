import re

# Regex for the cleaning unwanted characters.So like that Only letters, digits, whitespace, dash, dot and comma stays
# ^ here negates the terms inside bracket
_CITY_CLEAN_RE = re.compile(r"[^\w\s\-\.,]", flags=re.UNICODE)

# Validates city names.There should be at least 4 characters.Allows only letters(including Turkish), spaces or dash
# r here means raw string literal,that r tells Python not to treat backslashes \ as escape characters
_ONLY_NAME_RE = re.compile(r"^[A-Za-zÇĞİÖŞÜçğıöşü\-\s]{4,}$")


def normalize_city_input(city: str) -> str:
    """
    Cleans the user input for city names

    :param city: The city name entered by the user
    :return: cleaned and normalized string(which in our case is a city)
    """
    # Remove whitespace from the input
    cleaned = city.strip()
    # Remove all characters that are not allowed
    cleaned = _CITY_CLEAN_RE.sub("", cleaned)
    # Replace two or more whitespace characters with a single space.Let's say if user wrote "New   York" with 3 spaces
    # this code below makes it "New York" so we don't have to worry about spaces anymore
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned


def is_valid_city_query(city: str) -> bool:
    """
    Validate a cleaned city name.
    Must contain at least 4 valid characters as letters,spaces or a dash

    :param city: The cleaned string(again,its city on our case)
    :return: returns True if valid it's valid,false otherwise
    """
    return bool(_ONLY_NAME_RE.match(city))


def format_temp(celsius: float) -> str:
    """
    Format a temperature value in Celsius with 1 decimal place

    :param celsius: Temperature in Celsius(which is a float)
    :return: Returns the formatted temperature in Celsius
    """
    return f"{celsius:.1f} °C"

