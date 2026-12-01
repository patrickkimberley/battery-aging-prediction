"""
battery_data.py

Reads one NASA battery file (for example data/raw/B0005.mat) and turns the
discharge tests into a pandas table with ONE ROW PER DISCHARGE CYCLE.

Why this file exists:
    The .mat file is a MATLAB file. Inside it, every test the battery went
    through is stored in one long list called "cycle". That list mixes three
    kinds of tests together: "charge", "discharge", and "impedance".
    Only the discharge tests have a measured capacity, so this code walks
    through the list, keeps the discharges, and numbers them 1, 2, 3, ...
"""

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from scipy.io import loadmat


# The project folder is one level above this src/ folder.
PROJECT_FOLDER = Path(__file__).resolve().parent.parent
RAW_DATA_FOLDER = PROJECT_FOLDER / "data" / "raw"

ALL_BATTERY_IDS = ["B0005", "B0006", "B0007", "B0018"]

# Voltage where NASA stopped each discharge (from NASA's dataset description).
# For the same cell, a lower cutoff squeezes a little more charge out.
CUTOFF_VOLTAGE = {"B0005": 2.7, "B0006": 2.5, "B0007": 2.2, "B0018": 2.5}

# We record how long each discharge takes to fall to this voltage.
# Every battery passes 3.5 V long before its cutoff, so this is a fair
# comparison across all four, even though their cutoffs are different.
CHECK_VOLTAGE = 3.5


def seconds_until_voltage_below(times, voltages, check_voltage):
    """
    Walks through one discharge's measurements in order and returns the time
    (in seconds from the start of the discharge) of the first reading below
    check_voltage. A worn-out battery's voltage sags sooner, so this number
    tends to get smaller as the battery ages.
    """
    for index in range(len(voltages)):
        if voltages[index] < check_voltage:
            return float(times[index])
    return float("nan")  # never dropped below (should not happen in this data)


def matlab_time_to_datetime(time_vector):
    """
    NASA stores the start time of each test as six numbers:
        [year, month, day, hour, minute, seconds]
    Example: [2008, 4, 2, 15, 25, 41.593] means April 2, 2008 at 3:25:41 PM.
    This turns those six numbers into a normal Python datetime.
    """
    year = int(time_vector[0])
    month = int(time_vector[1])
    day = int(time_vector[2])
    hour = int(time_vector[3])
    minute = int(time_vector[4])
    seconds = float(time_vector[5])

    start_of_minute = datetime(year, month, day, hour, minute)
    return start_of_minute + timedelta(seconds=seconds)


def load_discharge_cycles(battery_id):
    """
    Loads one battery and returns a pandas DataFrame with these columns:

        battery_id          e.g. "B0005"
        cycle_number        1 for the first discharge, 2 for the second, ...
        capacity_ah         measured capacity for that discharge (amp-hours)
        start_time          when that discharge started
        hours_since_last    hours between this discharge and the one before it
        ambient_temp_c      room temperature during the test (degrees C)
        seconds_to_3_5v     how long the voltage took to fall below 3.5 V
    """
    mat_path = RAW_DATA_FOLDER / (battery_id + ".mat")
    if not mat_path.exists():
        raise FileNotFoundError(
            "Could not find " + str(mat_path) + ". "
            "See data/README.md for where to download the NASA files."
        )

    # simplify_cells=True turns MATLAB structs into normal Python dicts/lists.
    mat_contents = loadmat(mat_path, simplify_cells=True)
    all_tests = mat_contents[battery_id]["cycle"]

    rows = []
    discharge_count = 0

    for test in all_tests:
        if test["type"] != "discharge":
            continue  # skip charge and impedance tests

        discharge_count = discharge_count + 1
        measurements = test["data"]

        row = {
            "battery_id": battery_id,
            "cycle_number": discharge_count,
            "capacity_ah": float(measurements["Capacity"]),
            "start_time": matlab_time_to_datetime(test["time"]),
            "ambient_temp_c": test["ambient_temperature"],
            "seconds_to_3_5v": seconds_until_voltage_below(
                measurements["Time"], measurements["Voltage_measured"], CHECK_VOLTAGE),
        }
        rows.append(row)

    table = pd.DataFrame(rows)

    # .diff() subtracts each row's start time from the row above it.
    # The first row has nothing above it, so it gets a blank (NaN).
    time_gaps = table["start_time"].diff()
    table["hours_since_last"] = time_gaps.dt.total_seconds() / 3600

    return table
