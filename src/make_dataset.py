"""
make_dataset.py

Milestone 3, step 1: turn the battery measurements into a table of
prediction examples.

The exact question each example asks:
    "We are standing at discharge cycle k, early in the battery's life.
     Using ONLY measurements from cycles 1..k, how much capacity will the
     battery lose over the NEXT 50 cycles?"

Each row of the table is one battery at one cycle k. It has:
    - three "features": numbers we know at cycle k (the inputs)
    - one "target": the capacity it actually lost from k to k + 50 (the answer)

How to run (from the project folder):
    python src\\make_dataset.py
It saves results/prediction_table.csv so you can open it in Excel and look.
"""

import numpy as np
import pandas as pd

from battery_data import ALL_BATTERY_IDS, PROJECT_FOLDER, load_discharge_cycles


# ----- The definitions of "early" and "later" -----
FIRST_PREDICTION_CYCLE = 20   # need 20 cycles of history before predicting
LAST_PREDICTION_CYCLE = 50    # "early life" = we only predict from cycles 20..50
CYCLES_AHEAD = 50             # "later" = the next 50 discharge cycles

# ----- Settings for the features -----
SMOOTHING_CYCLES = 5          # average 5 cycles so one rest-recovery bump counts less
SLOPE_WINDOW_CYCLES = 20      # recent trend = straight line through the last 20 cycles

FEATURE_COLUMNS = [
    "recent_slope_ah_per_cycle",
    "capacity_lost_so_far_ah",
    "change_in_seconds_to_3_5v",
]
TARGET_COLUMN = "capacity_lost_next_50_ah"

RESULTS_FOLDER = PROJECT_FOLDER / "results"


def average_of_cycles(values, first_cycle, last_cycle):
    """
    Average of a column from first_cycle to last_cycle (both included).
    Cycle numbers start at 1, but Python list positions start at 0,
    so cycle c is at position c - 1.
    """
    start_position = first_cycle - 1
    end_position = last_cycle  # slicing stops just before this position
    return float(np.mean(values[start_position:end_position]))


def straight_line_slope(cycle_numbers, capacities):
    """
    Fits the best straight line through the points and returns its slope:
    how many Ah the capacity changes per cycle. A negative slope means fading.
    """
    slope, intercept = np.polyfit(cycle_numbers, capacities, 1)
    return float(slope)


def build_rows_for_battery(table):
    battery_id = table["battery_id"].iloc[0]
    capacities = table["capacity_ah"].to_numpy()
    seconds_to_3_5v = table["seconds_to_3_5v"].to_numpy()
    total_cycles = len(table)

    # Baseline values from the battery's first few cycles (known from the start).
    starting_capacity = average_of_cycles(capacities, 1, SMOOTHING_CYCLES)
    starting_seconds = average_of_cycles(seconds_to_3_5v, 1, SMOOTHING_CYCLES)

    rows = []
    for k in range(FIRST_PREDICTION_CYCLE, LAST_PREDICTION_CYCLE + 1):
        later_cycle = k + CYCLES_AHEAD
        if later_cycle > total_cycles:
            break  # not enough future data to know the true answer

        # --- Features: only use cycles 1..k (things we would really know) ---
        first_recent_cycle = k - SMOOTHING_CYCLES + 1
        capacity_now = average_of_cycles(capacities, first_recent_cycle, k)
        seconds_now = average_of_cycles(seconds_to_3_5v, first_recent_cycle, k)

        first_slope_cycle = k - SLOPE_WINDOW_CYCLES + 1
        slope_cycles = list(range(first_slope_cycle, k + 1))
        slope_capacities = capacities[first_slope_cycle - 1:k]
        recent_slope = straight_line_slope(slope_cycles, slope_capacities)

        # --- Target: uses future cycles, so it is ONLY the answer, never an input ---
        first_later_cycle = later_cycle - SMOOTHING_CYCLES + 1
        capacity_later = average_of_cycles(capacities, first_later_cycle, later_cycle)

        row = {
            "battery_id": battery_id,
            "prediction_cycle": k,
            "capacity_now_ah": capacity_now,
            "recent_slope_ah_per_cycle": recent_slope,
            "capacity_lost_so_far_ah": starting_capacity - capacity_now,
            "change_in_seconds_to_3_5v": seconds_now - starting_seconds,
            "capacity_later_ah": capacity_later,
            TARGET_COLUMN: capacity_now - capacity_later,
        }
        rows.append(row)

    return rows


def build_prediction_table():
    all_rows = []
    for battery_id in ALL_BATTERY_IDS:
        table = load_discharge_cycles(battery_id)
        battery_rows = build_rows_for_battery(table)
        for row in battery_rows:
            all_rows.append(row)
    return pd.DataFrame(all_rows)


def main():
    prediction_table = build_prediction_table()

    RESULTS_FOLDER.mkdir(exist_ok=True)
    output_path = RESULTS_FOLDER / "prediction_table.csv"
    prediction_table.to_csv(output_path, index=False, float_format="%.5f")

    print("Prediction examples per battery:")
    print(prediction_table.groupby("battery_id").size().to_string())
    print()
    print("Average capacity lost over the next %d cycles, per battery (Ah):" % CYCLES_AHEAD)
    print(prediction_table.groupby("battery_id")[TARGET_COLUMN].mean().round(3).to_string())
    print()
    print("Saved:", output_path.relative_to(PROJECT_FOLDER))


if __name__ == "__main__":
    main()
