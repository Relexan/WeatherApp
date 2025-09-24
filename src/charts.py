from datetime import date
from typing import List
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def build_temperature_figure(dates: List[date], tmax: List[float]):
    """
    Returns a weather 14-day trend figure

    :param dates: List of days
    :param tmax: Maximum temperature
    """
    # Create a figure and a single Axes in one code
    fig, ax = plt.subplots()

    # Setting chart's background color to black
    fig.patch.set_facecolor("black")
    ax.set_facecolor("black")

    # Axis lines and writings colors
    ax.tick_params(colors="white")
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")
    ax.title.set_color("white")

    # Setting line color to cyan
    ax.plot(dates, tmax, marker="o",label="Max Temperature", color="cyan", markerfacecolor="cyan")
    ax.legend()

    # Color of the chart's borders
    for spine in ax.spines.values():
        spine.set_color("white")

    # Adding the axis labels and chart's title
    ax.set_xlabel("Day",color="white")
    ax.set_ylabel(f"Max Temperature (°C)",color="white")
    ax.set_title("14 Day Temperature Trend",color="white")

    # Format x-axis to display dates clearly
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))

    # Automatically rotate and align date labels for readability
    fig.autofmt_xdate()

    # Adjusting the layout
    fig.tight_layout()
    return fig
