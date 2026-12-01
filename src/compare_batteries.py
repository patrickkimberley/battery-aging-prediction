"""
compare_batteries.py

Milestone 2: look at all four batteries side by side before deciding what
"early" and "later" should mean.

How to run (from the project folder):
    python src\\compare_batteries.py

What it makes:
    results/capacity_all_batteries.png   all four capacity curves on one graph
    results/battery_summary.csv          one row of key numbers per battery
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from battery_data import ALL_BATTERY_IDS, CUTOFF_VOLTAGE, PROJECT_FOLDER, load_discharge_cycles


END_OF_LIFE_AH = 1.4
RESULTS_FOLDER = PROJECT_FOLDER / "results"

# One color per battery, always in this order.
BATTERY_COLORS = {
    "B0005": "#257de0",  # blue
    "B0006": "#f47230",  # orange
    "B0007": "#00b894",  # aqua
    "B0018": "#f2a600",  # yellow
}
TEXT_COLOR = "#191919"
MUTED_TEXT_COLOR = "#666666"
GRID_COLOR = "#e6e6e6"


def summarize_battery(table):
    battery_id = table["battery_id"].iloc[0]
    first_capacity = table["capacity_ah"].iloc[0]
    last_capacity = table["capacity_ah"].iloc[-1]

    below = table[table["capacity_ah"] < END_OF_LIFE_AH]
    if len(below) > 0:
        first_cycle_below = int(below["cycle_number"].iloc[0])
    else:
        first_cycle_below = "never"

    return {
        "battery_id": battery_id,
        "cutoff_voltage": CUTOFF_VOLTAGE[battery_id],
        "discharge_cycles": len(table),
        "first_test_date": table["start_time"].iloc[0].date(),
        "last_test_date": table["start_time"].iloc[-1].date(),
        "first_capacity_ah": round(first_capacity, 3),
        "last_capacity_ah": round(last_capacity, 3),
        "percent_lost": round((first_capacity - last_capacity) / first_capacity * 100, 1),
        "first_cycle_below_1_4_ah": first_cycle_below,
        "rests_over_20_hours": int((table["hours_since_last"] > 20).sum()),
    }


def make_graph(tables, output_path):
    figure, axes = plt.subplots(figsize=(9, 5.4), dpi=150)

    for table in tables:
        battery_id = table["battery_id"].iloc[0]
        color = BATTERY_COLORS[battery_id]
        label = "%s (cutoff %.1f V)" % (battery_id, CUTOFF_VOLTAGE[battery_id])
        axes.plot(table["cycle_number"], table["capacity_ah"], color=color, linewidth=2, label=label)

        # Direct label at the end of each line so color is not the only clue.
        last_cycle = table["cycle_number"].iloc[-1]
        last_capacity = table["capacity_ah"].iloc[-1]
        if battery_id == "B0018":
            # B0018 ends in a crowded spot, so put its label in empty space below
            # and draw a thin line back to the end of its curve.
            axes.annotate(battery_id, xy=(last_cycle, last_capacity), xytext=(124, 1.27),
                          textcoords="data", ha="right", va="center", fontsize=9, color=TEXT_COLOR,
                          arrowprops=dict(arrowstyle="-", color=MUTED_TEXT_COLOR, linewidth=0.8))
        else:
            axes.annotate(battery_id, xy=(last_cycle, last_capacity), xytext=(6, 0),
                          textcoords="offset points", va="center", fontsize=9, color=TEXT_COLOR)

    axes.axhline(END_OF_LIFE_AH, color=MUTED_TEXT_COLOR, linestyle="--", linewidth=1)
    axes.text(2, END_OF_LIFE_AH - 0.012, "End of life: 1.4 Ah", color=MUTED_TEXT_COLOR,
              fontsize=9, va="top")

    figure.suptitle("All four NASA batteries lose capacity, but at different speeds",
                    x=0.07, ha="left", fontsize=13, color=TEXT_COLOR, fontweight="bold")
    axes.set_title("Measured capacity at each discharge, 2 A at room temperature.\n"
                   "B0005, B0006 and B0007 were tested side by side (same dates, same rest breaks); "
                   "B0018 was a separate run.",
                   loc="left", fontsize=9, color=MUTED_TEXT_COLOR, pad=10)
    axes.set_xlabel("Discharge cycle number", color=TEXT_COLOR)
    axes.set_ylabel("Measured capacity (Ah)", color=TEXT_COLOR)
    axes.legend(frameon=False, fontsize=9, loc="upper right")

    axes.grid(True, axis="y", color=GRID_COLOR, linewidth=0.8)
    axes.set_axisbelow(True)
    for side in ["top", "right"]:
        axes.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        axes.spines[side].set_color("#bbbbbb")
    axes.tick_params(colors=MUTED_TEXT_COLOR)
    axes.set_xlim(0, 182)

    figure.tight_layout()
    figure.savefig(output_path)
    plt.close(figure)


def main():
    tables = []
    summary_rows = []
    for battery_id in ALL_BATTERY_IDS:
        table = load_discharge_cycles(battery_id)
        tables.append(table)
        summary_rows.append(summarize_battery(table))

    summary = pd.DataFrame(summary_rows)
    pd.set_option("display.width", 200)
    print(summary.to_string(index=False))

    RESULTS_FOLDER.mkdir(exist_ok=True)
    summary.to_csv(RESULTS_FOLDER / "battery_summary.csv", index=False)
    make_graph(tables, RESULTS_FOLDER / "capacity_all_batteries.png")
    print("Saved: results/battery_summary.csv")
    print("Saved: results/capacity_all_batteries.png")


if __name__ == "__main__":
    main()
