"""
compare_models.py

Milestone 3, step 2: compare a simple prediction rule with a beginner-friendly
machine learning model, testing each one on a battery it has never seen.

The three ways of predicting "capacity lost over the next 50 cycles":

  1. Average guess (reference only): always guess the average loss of the
     training batteries. It uses NO measurements from the test battery.
     If a method can't beat this, the measurements aren't helping.

  2. Simple rule: "the recent trend continues." Take the straight-line slope
     of the last 20 cycles and multiply by 50.

  3. Machine learning: linear regression. It learns how much weight to give
     each of the three features by looking at the training batteries.

Testing on unseen batteries ("leave one battery out"):
  Round 1: learn from B0006, B0007, B0018 -> test on B0005
  Round 2: learn from B0005, B0007, B0018 -> test on B0006
  ... and so on, so every battery gets one turn as the unseen test battery.

How to run (from the project folder):
    python src\\compare_models.py
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from battery_data import ALL_BATTERY_IDS, PROJECT_FOLDER
from make_dataset import (CYCLES_AHEAD, FEATURE_COLUMNS, TARGET_COLUMN,
                          build_prediction_table)


RESULTS_FOLDER = PROJECT_FOLDER / "results"

ACTUAL_COLOR = "#191919"
RULE_COLOR = "#f47230"      # orange
MODEL_COLOR = "#257de0"     # blue
AVERAGE_COLOR = "#9c9c9c"   # gray, because it is only a reference
TEXT_COLOR = "#191919"
MUTED_TEXT_COLOR = "#666666"
GRID_COLOR = "#e6e6e6"


def simple_rule_prediction(test_rows):
    # Slope is negative when the battery is fading, so flip the sign to get "loss".
    return -1 * test_rows["recent_slope_ah_per_cycle"] * CYCLES_AHEAD


def mean_absolute_error(actual_values, predicted_values):
    """Average size of the miss, ignoring whether it was too high or too low."""
    misses = np.abs(np.asarray(actual_values) - np.asarray(predicted_values))
    return float(np.mean(misses))


def run_leave_one_battery_out(prediction_table):
    all_test_rows = []
    error_rows = []

    for test_battery in ALL_BATTERY_IDS:
        is_test = prediction_table["battery_id"] == test_battery
        train_rows = prediction_table[~is_test]          # ~ means "not"
        test_rows = prediction_table[is_test].copy()

        # 1. Average guess: learned from training batteries only.
        training_average = train_rows[TARGET_COLUMN].mean()
        test_rows["average_guess"] = training_average

        # 2. Simple rule: needs no training at all.
        test_rows["simple_rule"] = simple_rule_prediction(test_rows)

        # 3. Linear regression: learns ONLY from the training batteries.
        model = LinearRegression()
        model.fit(train_rows[FEATURE_COLUMNS], train_rows[TARGET_COLUMN])
        test_rows["linear_regression"] = model.predict(test_rows[FEATURE_COLUMNS])

        print("Test battery %s (trained on the other three):" % test_battery)
        print("    model: loss = %.3f" % model.intercept_, end="")
        for name, weight in zip(FEATURE_COLUMNS, model.coef_):
            print(" + (%.4g x %s)" % (weight, name), end="")
        print()

        actual = test_rows[TARGET_COLUMN]
        error_rows.append({
            "test_battery": test_battery,
            "average_actual_loss_ah": actual.mean(),
            "average_guess_error_ah": mean_absolute_error(actual, test_rows["average_guess"]),
            "simple_rule_error_ah": mean_absolute_error(actual, test_rows["simple_rule"]),
            "linear_regression_error_ah": mean_absolute_error(actual, test_rows["linear_regression"]),
        })
        all_test_rows.append(test_rows)

    predictions = pd.concat(all_test_rows)
    errors = pd.DataFrame(error_rows)
    return predictions, errors


def make_graph(predictions, errors, output_path):
    figure, all_axes = plt.subplots(2, 2, figsize=(10, 7), dpi=150, sharex=True, sharey=True)
    axes_list = all_axes.flatten()

    for position in range(len(ALL_BATTERY_IDS)):
        battery_id = ALL_BATTERY_IDS[position]
        axes = axes_list[position]
        rows = predictions[predictions["battery_id"] == battery_id]
        error_row = errors[errors["test_battery"] == battery_id].iloc[0]
        cycles = rows["prediction_cycle"]

        axes.plot(cycles, rows["average_guess"], color=AVERAGE_COLOR, linestyle="--",
                  linewidth=1.5, label="Average guess (reference)")
        axes.plot(cycles, rows["simple_rule"], color=RULE_COLOR, linewidth=2,
                  label="Simple rule: recent trend continues")
        axes.plot(cycles, rows["linear_regression"], color=MODEL_COLOR, linewidth=2,
                  label="Linear regression")
        axes.plot(cycles, rows[TARGET_COLUMN], color=ACTUAL_COLOR, linewidth=2,
                  marker="o", markersize=3.5, label="What actually happened")

        axes.set_title("Unseen test battery: %s\naverage miss  rule %.3f Ah   model %.3f Ah   guess %.3f Ah" % (
            battery_id, error_row["simple_rule_error_ah"], error_row["linear_regression_error_ah"],
            error_row["average_guess_error_ah"]),
            loc="left", fontsize=9.5, color=TEXT_COLOR)
        axes.axhline(0, color="#bbbbbb", linewidth=0.8)
        axes.grid(True, axis="y", color=GRID_COLOR, linewidth=0.8)
        axes.set_axisbelow(True)
        for side in ["top", "right"]:
            axes.spines[side].set_visible(False)
        for side in ["left", "bottom"]:
            axes.spines[side].set_color("#bbbbbb")
        axes.tick_params(colors=MUTED_TEXT_COLOR)

    for axes in all_axes[1]:
        axes.set_xlabel("Cycle when the prediction is made", color=TEXT_COLOR)
    for axes in all_axes[:, 0]:
        axes.set_ylabel("Capacity lost over the\nnext %d cycles (Ah)" % CYCLES_AHEAD, color=TEXT_COLOR)

    handles, labels = axes_list[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.06, 0.945), ncol=2,
                  frameon=False, fontsize=9)
    figure.suptitle("Predicting later capacity loss from early-life measurements",
                    x=0.06, y=0.985, ha="left", fontsize=13, color=TEXT_COLOR, fontweight="bold")
    figure.tight_layout(rect=(0, 0, 1, 0.89))
    figure.savefig(output_path)
    plt.close(figure)


def main():
    prediction_table = build_prediction_table()
    predictions, errors = run_leave_one_battery_out(prediction_table)

    print()
    print("Average miss on each unseen test battery (Ah, smaller is better):")
    pd.set_option("display.width", 200)
    print(errors.round(3).to_string(index=False))
    print()
    print("Mean over the 4 test batteries:")
    print("    average guess      %.3f Ah" % errors["average_guess_error_ah"].mean())
    print("    simple rule        %.3f Ah" % errors["simple_rule_error_ah"].mean())
    print("    linear regression  %.3f Ah" % errors["linear_regression_error_ah"].mean())

    RESULTS_FOLDER.mkdir(exist_ok=True)
    errors.to_csv(RESULTS_FOLDER / "model_errors.csv", index=False, float_format="%.4f")
    predictions.to_csv(RESULTS_FOLDER / "test_predictions.csv", index=False, float_format="%.4f")
    make_graph(predictions, errors, RESULTS_FOLDER / "predicted_vs_actual.png")
    print()
    print("Saved: results/model_errors.csv")
    print("Saved: results/test_predictions.csv")
    print("Saved: results/predicted_vs_actual.png")


if __name__ == "__main__":
    main()
