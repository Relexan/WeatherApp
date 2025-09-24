import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from pathlib import Path
from .api import RealWeatherService, WeatherService
from .models import WeatherBundle, City
from .storage import load_favorites, save_favorites, append_history
from .utils import normalize_city_input, is_valid_city_query, format_temp
from .charts import build_temperature_figure
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.style import Style

# Application Root directory
APP_ROOT = Path(__file__).resolve().parent.parent
# Folder path for the icons
ICONS = APP_ROOT / "assets" / "icons"

class App(tb.Window):
    """
    Main application for the Weather Application.Also it is for creating ttkbootstrap Interface: search, favorites,
    current info, 14-day table and chart
    """
    def __init__(self, service: WeatherService):
        # Initialize the parent tb class,creates the main application window
        super().__init__(themename="cyborg")
        # Setting title and size of the window
        self.title("Weather Application")
        self.geometry("1000x700")
        self.service = service

        # Setting the icon.ico to my program and building gui
        self.iconbitmap(ICONS/"icon.ico")
        self._build_gui()
        self.load_favorites()
        self._last_bundle = None

    # GUI Implementation
    def _build_gui(self):
        top = tb.Frame(self)
        top.pack(fill="x", padx=10, pady=10)
        self.entry = tb.Entry(top)
        self.entry.pack(side="left", fill="x", expand=True)
        tb.Button(top, text="Find", bootstyle="success", command=self.on_search).pack(side="left", padx=6)
        tb.Button(top, text="Add to Favorites", bootstyle="info", command=self.on_add_fav).pack(side="left")

        main = tb.Frame(self)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Creating Left side UI for the Favorites section
        left = tb.Frame(main)
        left.pack(side="left", fill="y")
        tb.Label(left, text="Favorites", font=("Arial", 14, "bold"),bootstyle="primary").pack(anchor="w")
        self.fav_list = tk.Listbox(left, height=18)
        self.fav_list.pack(fill="y")
        tb.Button(left, text="Select and Show", bootstyle="primary", command=self.on_show_fav).pack(pady=4)
        tb.Button(left, text="Remove", bootstyle="danger", command=self.on_remove_fav).pack()

        # Creating Right side UI for the current, table and chart sections
        right = tb.Frame(main)
        right.pack(side="left", fill="both", expand=True, padx=10)

        # Creating current labelframe
        cur = tb.Labelframe(right, text="Current",bootstyle="primary")
        cur.pack(fill="x")

        # Creating a row with the weather text on the left and Weather icon is on the right
        row = tb.Frame(cur)
        row.pack(fill="x", pady=6, padx=6)
        self.current_lbl = tb.Label(row, text="—", anchor="w", justify="left")
        self.current_lbl.pack(side="left", fill="x", expand=True)
        self.icon_lbl = tb.Label(row)
        self.icon_lbl.pack(side="right", padx=6)

        # Creating 7-day cards labelframe
        cards = tb.Labelframe(right, text="7-Day Overview", bootstyle="primary")
        cards.pack(fill="x", pady=8)

        # Horizontally scrollable canvas for the 7-day overview
        self.cards_canvas = tk.Canvas(cards, height=120, highlightthickness=0)
        self.cards_canvas.pack(side="top", fill="x", expand=True)

        # Horizontal scrollbar for the weather canvas
        xscroll = ttk.Scrollbar(cards, orient="horizontal", command=self.cards_canvas.xview)
        xscroll.pack(side="bottom", fill="x")
        self.cards_canvas.configure(xscrollcommand=xscroll.set)

        # Inside the container creating the canvas
        self.cards_inner = tb.Frame(self.cards_canvas)
        self.cards_canvas.create_window((0, 0), window=self.cards_inner, anchor="nw")

        # Update the scrollable region to fit all the contents inside
        def scrollbar(event=None):
            """Update the scrollable region to fit all the contents inside"""
            self.cards_canvas.configure(scrollregion=self.cards_canvas.bbox("all"))

        #Recalculates the scrollable region whenever inner frame is changed.<Configure> is for event that is triggered
        #when a widget's size or position changes
        self.cards_inner.bind("<Configure>", scrollbar)

        # Setting the UI for the Chart in the bottom
        chart = tb.Labelframe(right, text="Chart",bootstyle="primary")
        chart.pack(fill="both", expand=True)
        self.chart_holder = tb.Frame(chart)
        self.chart_holder.pack(fill="both", expand=True, padx=6, pady=6)

        # Button for the theme changing
        tb.Button(top, text="🌓 Theme", bootstyle="secondary",
                  command=self.toggle_theme).pack(side="left", padx=6)
        # Button for the refreshing
        self.refresh_btn = tb.Button(top, text="Refresh", bootstyle="primary", command=self.on_refresh)
        self.refresh_btn.pack(side="right", padx=5)

    # The Icon implementation for  weather
    def show_weather_image(self, description: str,target_label=None):
        """
        Displays a weather icon

        :param description: Weather condition's description
        :param target_label: Label widget for the icon
        """
        desc = (description or "").lower()

        if "mainly clear" in desc:
            image = "clear.png"
        elif "overcast" in desc or "partly cloudy" in desc:
            image = "cloudy.png"
        elif "clear sky" in desc:
            image = "sunny.png"
        elif "rain" in desc or "rain showers" in desc or "dense drizzle" in desc or "moderate drizzle" in desc:
            image = "rainy.png"
        elif "fog" in desc:
            image = "haze.png"
        elif "thunderstorm" in desc or "thunderstorm with hail" in desc:
            image = "thunder.png"
        elif "snow showers" in desc or "heavy snow showers" in desc or "light snow" in desc:
            image = "snowy.png"
        else:
            image = "main.png"

        self.set_image(image, target_label=target_label)


    def set_image(self, filename: str,target_label=None):
        """
        Load an icon image into the label if available,otherwise clear the label

        :param filename: Name of the image file for loading
        :param target_label: Label widget for the image for displaying
        :raises Exception: If loading the image fails somehow, the target label is being cleared
        """
        path = ICONS / filename
        # Loads the image and resizes it
        if path.exists():
            try:
                # Load the image from disk as a tk PhotoImage
                img = tb.PhotoImage(file=str(path))
                # Resizes the image
                img = img.subsample(2, 2)

                # That if block ensures that image references are cached so they will not be garbage collected
                if not hasattr(self, "_icon_cache"):
                    self._icon_cache = []
                self._icon_cache.append(img)

                # This if block ensures if a target label is provided it displays the image there
                if target_label is not None:
                    target_label.config(image=img)
                    target_label.image = img
                else:
                    self._icon_img = img
                    self.icon_lbl.config(image=self._icon_img)

            except Exception:
                # If loading the image fails it clears the target_label
                if target_label is not None:
                    target_label.config(image="", text="")
                else:
                    self._icon_img = None
                    self.icon_lbl.config(image="", text="")


    def pick_daily_desc(self, forecast, current_weather_desc: str) -> str:
        """
            Picks the daily weather description

            :param forecast: The DailyForecast object representing the forecast
            :param current_weather_desc: Description from the current weather conditions
            :return: Description of the day's weather
        """
        # Gets description from forecast
        desc = getattr(forecast, "description", None)
        if desc:
            return desc

        # Getting Weather code from forecast
        code = getattr(forecast, "weathercode", None)

        # Returns current weather description
        return current_weather_desc

    # Helpers
    def load_favorites(self):
        """This function loads the favorite cities from the storage and updates the list"""
        self.favorites = load_favorites()
        self.refresh_fav_list()

    def refresh_fav_list(self):
        """Refreshes the favorite cities inside listbox with the current favorite cities"""
        #This line clears all existing entries from the listbox
        self.fav_list.delete(0, tb.END)
        #Looping for the every city in favorites list
        for city in self.favorites:
            #Inserts each favorite city into the listbox
            self.fav_list.insert(tb.END, city.name)

    def normalize_and_check(self) -> str:
        """
        Normalize the city input from the search entry and validate it

        Returns: String normalized city name if valid otherwise this function returns an empty string. -> str
        is being used for the returning string at the end.
        """
        # Normalize the user input from the entry field
        name = normalize_city_input(self.entry.get())
        # Check if the coming input is empty or is not valid
        if not name or not is_valid_city_query(name):
            # Shows a warning if input is not valid
            messagebox.showwarning("Warning", "Please type a valid city with minimum 3 letters.")
            # Returning empty string to indicate invalid input
            return ""
        # Return the valid, normalized city name.I didnt add an else block there,this works fine aswell
        return name

    def show_bundle(self, bundle: WeatherBundle):
        """
        Display the weather information in the UI

        :param bundle: WeatherBundle object containing current and forecast weather data.
        """
        # Text block for the current weather
        self.current_lbl.config(text=(
            f"City: {bundle.city.name}\n"
            f"Temperature: {format_temp(bundle.current.temp_c)}\n"
            f"Status: {bundle.current.description}\n"
            f"Wind: {bundle.current.wind_kph:.1f} km/h\n"
            f"Humidity: {bundle.current.humidity:.0f}%"
        ),font=("Arial", 12, "bold"))
        self._last_bundle = bundle
        # Shows the weather image from the status which is bundle.current.description
        self.show_weather_image(bundle.current.description)
        # These print codes are being used to ensure descriptions works fine.It prints the descriptions to the terminal
        # Print the first 7 daily weather descriptions.Slicing is being used there for first 7 days
        print("daily descriptions:", [getattr(forecast, "description", None) for forecast in bundle.daily[:7]])
        # Similarly above,it prints the first 7 daily weather descriptions.Slicing is being used there for first 7 days
        print("daily weathercodes:",
              [getattr(forecast, "weathercode", getattr(forecast, "code", None)) for forecast in bundle.daily[:7]])

        # Save to history by appending to it
        append_history(bundle.city.name, bundle.current.temp_c)

        # Clear existing rows before creating new forecast cards
        for widget in self.cards_inner.winfo_children():
            widget.destroy()

        # Create a list to store image objects.Because these images may be garbage collected
        # if it's not referenced like this
        self.card_imgs = []

        for forecast in bundle.daily[:7]:
            # Create a frame card for everyday's forecast
            card = tk.Frame(
                self.cards_inner,
                bd=1,
                relief="solid",
                padx=8,
                pady=6,
                background="#1e293b"
            )
            # Pack the card to the left.As default whenever using pack it places it to top
            card.pack(side="left", padx=6, pady=4)

            # Adds label showing the day of the week.anchor="w" aligns the label to the left,w means west
            day_lbl = tb.Label(
                card,
                text=forecast.day.strftime("%A"),
                font=("Arial", 10, "bold"),
            ).pack(anchor="w")

            # Get the description for the current weather
            desc = self.pick_daily_desc(forecast, current_weather_desc=bundle.current.description)

            # Create a label inside the card to hold the weather icon
            icon_lbl = tk.Label(card, bg=card.cget("bg"))
            icon_lbl.pack(pady=(2, 2))

            # Shows the weather image
            self.show_weather_image(desc, target_label=icon_lbl)

            # Format and display the day's maximum and minimum temperatures inside the card
            temp_text = f"{forecast.tmax:.1f}°C / {forecast.tmin:.1f}°C"
            tb.Label(
                card,
                text=temp_text,
                font=("Arial", 9, "bold"),
                bootstyle="info"
            ).pack(pady=(0, 2))


        # Clear any existing chart, create a new temperature line chart from the forecast data and display it
        # inside the tkinter frame
        for widget in self.chart_holder.winfo_children():
            widget.destroy()
        # Build a new matplotlib figure using forecast days and max temperatures
        fig = build_temperature_figure([forecast.day for forecast in bundle.daily],
                                       [forecast.tmax for forecast in bundle.daily])

        # Create Tkinter canvas for the Matplotlib figure
        canvas = FigureCanvasTkAgg(fig, master=self.chart_holder)
        canvas.draw()
        # Add the canvas widget to the layout
        canvas.get_tk_widget().pack(fill="both", expand=True)


    def fetch_and_show(self, name: str):
        """
           Fetch weather data and show it in the UI

           :param name: City name
           """
        try:
            lat, lon = self.service.geocode_city(name)
            # Fetch current and forecast weather data
            bundle = self.service.fetch_weather(lat, lon, name)
        # Handle errors with exceptions
        except LookupError:
            messagebox.showerror("Error", "City not found.")
            return
        except ConnectionError as e:
            messagebox.showerror("Error", f"Failed: {e}")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")
            return
        # Update UI sections with the fetched data
        self.show_bundle(bundle)

    # Events
    def on_search(self):
        """
           Handles the Search button.Validates input then fetches and shows the weather.
        """
        name = self.normalize_and_check()
        if name:
            self.fetch_and_show(name)

    def on_add_fav(self):
        """Add the current city to favorites after validation"""
        # Normalize the input
        name = self.normalize_and_check()
        if not name:
            return
        try:
            lat, lon = self.service.geocode_city(name)
        except Exception as e:
            messagebox.showerror("Error", f"Can't add: {e}")
            return
        # Prevent duplicate entries
        if any(city.name.lower() == name.lower() for city in self.favorites):
            messagebox.showinfo("Info", f"'{name}' is already in favorites.")
            return
        # Append to the memory list
        self.favorites.append(City(name=name, lat=lat, lon=lon))
        save_favorites(self.favorites)
        # Update the list
        self.refresh_fav_list()
        messagebox.showinfo("Added", f"'{name}' saved to favorites.")

    def on_show_fav(self):
        """Fetch and display weather for the selected favorite city"""
        # Get the selected index from the favorites
        selection = self.fav_list.curselection()
        if not selection:
            messagebox.showinfo("Info", "Select a favorite city first.")
            return
        # Get the favorite city using the selected index
        city = self.favorites[selection[0]]
        try:
            bundle = self.service.fetch_weather(city.lat, city.lon, city.name)
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")
            return
        # Show the result
        self.show_bundle(bundle)

    def on_remove_fav(self):
        """Remove the selected favorite city from the list and save the change"""
        # Ensuring the user selected an item
        selected = self.fav_list.curselection()
        if not selected:
            messagebox.showinfo("Info", "Select a favorite to remove.")
            return

        # Get the city and confirm deletion
        selected_index = selected[0]
        city = self.favorites[selected_index]
        if not messagebox.askyesno("Confirm", f"Remove '{city.name}'?"):
            return

        # Removes from the memory then overwrites to the JSON file
        self.favorites.pop(selected_index)
        save_favorites(self.favorites)

        # Refreshing the list for the removing
        self.refresh_fav_list()

    def toggle_theme(self):
        """Toggle between different themes"""

        # Gets the current theme name from the style
        current = self.style.theme_use()

        # Change to the next theme
        if current == "cyborg":
            next_theme = "superhero"
        elif current == "superhero":
            next_theme = "solar"
        elif current == "solar":
            next_theme = "darkly"
        elif current == "darkly":
            next_theme = "flatly"
        else:
            next_theme = "cyborg"

        # Applies the theme
        self.style.theme_use(next_theme)
        #Adjusts text color.Foreground is for the text and "fg" means current theme's text style
        self.current_lbl.configure(foreground=self.style.colors.get("fg"))

    def on_refresh(self):
        """Refresh the displayed weather"""
        try:
            # Refreshes weather
            self.refresh_weather()
        except Exception as e:
            messagebox.showerror("Error occurred while refreshing data:", f"Error: {e}")

    def refresh_weather(self):
        """Refreshes the weather information displayed in the UI"""
        try:
            # If there is a previously shown bundle and city
            if self._last_bundle and self._last_bundle.city:
                # Reuse the last city's data to fetch weather
                city = self._last_bundle.city
                bundle = self.service.fetch_weather(city.lat, city.lon, city.name)
                # Update and show UI sections
                self.show_bundle(bundle)
            else:
                # Otherwise, fall back to the search entry
                name = self.normalize_and_check()
                if not name:
                    return
                # Fetch and show
                self.fetch_and_show(name)
        # Handle errors
        except LookupError:
            messagebox.showerror("Error", "City not found.")
        except ConnectionError as e:
            messagebox.showerror("Error", f"Failed: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")


def main():
    # Creates the Main app window
    app = App(service=RealWeatherService())
    # Starts the Tkinter event loop
    app.mainloop()


if __name__ == "__main__":
    # Run the application
    main()








