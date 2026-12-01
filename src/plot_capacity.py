"""
plot_capacity.py

Milestone 1: graph measured capacity against cycle number for one battery.

How to run (from the project folder, in Command Prompt or PowerShell):
    python src/plot_capacity.py            (uses battery B0005)
    python src/plot_capacity.py B0006      (pick a different battery)

What it makes:
    results/capacity_<battery>.png   the graph
    results/capacity_<battery>.csv   the numbers behind the graph
It also prints a short summary in the terminal.
"""

import sys

import matplotlib
matplotlib.use("Agg")  # draw straight to a file, no pop-up window needed
import matplotlib.pyplot as plt

from battery_data import PROJECT_FOLDER, load_discharge_cycles


# Numbers from NASA's description of this experiment.
RATED_CAPACITY_AH = 2.0      # capacity the battery is sold as
END_OF_LIFE_AH = 1.4         # NASA stopped testing at a 30% drop: 2.0 -> 1.4 Ah

RESULTS_FOLDER = PROJECT_FOLDER / "results"

# Chart colors: one series, so one color. Text and grid stay gray.
POINT_COLOR = "#257de0"
TEXT_COLOR = "#191919"
MUTED_TEXT_COLOR = "#666666"
GRID_COLOR = "#e6e6e6"


def print_summary(table):
    first_capacity = table["capacity_ah"].iloc[0]
    last_capacity = table["capacity_ah"].iloc[-1]
    percent_lost = (first_capacity - last_capacity) / first_capacity * 100

    print("Battery:", table["battery_id"].iloc[0])
    print("Discharge cycles:", len(table))
    print("Test dates:", table["start_time"].iloc[0].date(), "to",
          table["start_time"].iloc[-1].date())
    print("First capacity: %.3f Ah" % first_capacity)
    print("Last capacity:  %.3f Ah" % last_capacity)
    print("Lost from first to last: %.1f%%" % percent_lost)

    below_end_of_life = table[table["capacity_ah"] < END_OF_LIFE_AH]
    if len(below_end_of_life) > 0:
        first_cycle_below = below_end_of_life["cycle_number"].iloc[0]
        print("First cycle below %.1f Ah: cycle %d" % (END_OF_LIFE_AH, first_cycle_below))
    else:
        print("Never dropped below %.1f Ah" % END_OF_LIFE_AH)


def find_biggest_jump_up(table):
    """
    Returns the row where capacity went UP the most compared to the cycle
    before it. Batteries can recover a little capacity after a long rest.
    """
    change_from_previous = table["capacity_ah"].diff()
    row_index = change_from_previous.idxmax()
    return table.loc[row_index], change_from_previous.loc[row_index]


def make_graph(table, output_path):
    battery_id = table["battery_id"].iloc[0]
    cycles = table["cycle_number"]
    capacities = table["capacity_ah"]

    figure, axes = plt.subplots(figsize=(9, 5.2), dpi=150)

    # One dot per discharge test, with a thin line so the trend is easy to follow.
    axes.plot(cycles, capacities, color=POINT_COLOR, linewidth=1, alpha=0.5, zorder=2)
    axes.scatter(cycles, capacities, s=22, color=POINT_COLOR,
                 edgecolors="white", linewidths=0.6, zorder=3)

    # End-of-life line.
    axes.axhline(END_OF_LIFE_AH, color=MUTED_TEXT_COLOR, linestyle="--", linewidth=1, zorder=1)
    axes.text(2, END_OF_LIFE_AH + 0.012,
              "End of life: %.1f Ah (30%% below the %.1f Ah rating)" % (END_OF_LIFE_AH, RATED_CAPACITY_AH),
              color=MUTED_TEXT_COLOR, fontsize=9, ha="left", va="bottom")

    # Label the first point.
    first_cycle = cycles.iloc[0]
    first_capacity = capacities.iloc[0]
    axes.annotate("Cycle %d: %.2f Ah" % (first_cycle, first_capacity),
                  xy=(first_cycle, first_capacity), xytext=(14, 4),
                  textcoords="offset points", fontsize=9, color=TEXT_COLOR, va="bottom")

    # Label the last point.
    last_cycle = cycles.iloc[-1]
    last_capacity = capacities.iloc[-1]
    axes.annotate("Cycle %d: %.2f Ah" % (last_cycle, last_capacity),
                  xy=(last_cycle, last_capacity), xytext=(0, -34),
                  textcoords="offset points", fontsize=9, color=TEXT_COLOR, ha="right", va="top",
                  arrowprops=dict(arrowstyle="-", color=MUTED_TEXT_COLOR, linewidth=0.8,
                                  relpos=(1, 1)))

    # Label the biggest jump up, and how long the battery rested before it.
    jump_row, jump_size = find_biggest_jump_up(table)
    jump_text = "Cycle %d: +%.2f Ah after a %.0f-hour rest\n(typical gap between tests: %.0f hours)" % (
        jump_row["cycle_number"], jump_size, jump_row["hours_since_last"],
        table["hours_since_last"].median())
    axes.annotate(jump_text,
                  xy=(jump_row["cycle_number"], jump_row["capacity_ah"]),
                  xytext=(18, 26), textcoords="offset points", fontsize=9, color=TEXT_COLOR,
                  arrowprops=dict(arrowstyle="-", color=MUTED_TEXT_COLOR, linewidth=0.8))

    # Titles and axes.
    figure.suptitle("Battery %s: measured capacity drops as it is cycled" % battery_id,
                    x=0.07, ha="left", fontsize=13, color=TEXT_COLOR, fontweight="bold")
    axes.set_title("Each dot is one full discharge at 2 A, room temperature (NASA Ames battery aging data)",
                   loc="left", fontsize=9.5, color=MUTED_TEXT_COLOR, pad=10)
    axes.set_xlabel("Discharge cycle number", color=TEXT_COLOR)
    axes.set_ylabel("Measured capacity (Ah)", color=TEXT_COLOR)

    axes.grid(True, axis="y", color=GRID_COLOR, linewidth=0.8)
    axes.set_axisbelow(True)
    for side in ["top", "right"]:
        axes.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        axes.spines[side].set_color("#bbbbbb")
    axes.tick_params(colors=MUTED_TEXT_COLOR)
    axes.set_xlim(0, last_cycle + 3)
    axes.set_ylim(capacities.min() - 0.07, capacities.max() + 0.04)  # room for labels

    figure.tight_layout()
    figure.savefig(output_path)
    plt.close(figure)


def main():
    if len(sys.argv) > 1:
        battery_id = sys.argv[1]
    else:
        battery_id = "B0005"

    table = load_discharge_cycles(battery_id)
    print_summary(table)

    RESULTS_FOLDER.mkdir(exist_ok=True)
    csv_path = RESULTS_FOLDER / ("capacity_" + battery_id + ".csv")
    png_path = RESULTS_FOLDER / ("capacity_" + battery_id + ".png")

    table.to_csv(csv_path, index=False, float_format="%.4f")
    make_graph(table, png_path)

    print("Saved:", csv_path.relative_to(PROJECT_FOLDER))
    print("Saved:", png_path.relative_to(PROJECT_FOLDER))


if __name__ == "__main__":
    main()
