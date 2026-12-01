# Predicting Battery Capacity Loss from Early Measurements

**Question:** Can early measurements from a lithium-ion battery help predict how much capacity
it will lose over later charge and discharge cycles?

This project uses NASA's public battery aging data (batteries #5, #6, #7, and #18).

**Short answer so far:** Not reliably, with only four batteries. A linear regression model
beat a simple "the trend continues" rule, but neither one beat just guessing the average loss
of the other batteries. With this little data, that's a weak result in both directions,
not proof that early measurements are useless. Details and limits are below.

---

## Milestone 1: Capacity vs. cycle number for one battery

![Capacity of battery B0005 over 168 discharge cycles](results/capacity_B0005.png)

**What each dot means:** one full discharge test. NASA charged the battery all the way up, then
drained it at a steady 2 amps until the voltage dropped to 2.7 V. The amount of charge that came
out during that drain is the battery's **measured capacity** for that cycle, in amp-hours (Ah).
1 Ah means the battery could supply 1 amp for 1 hour.

| B0005 | |
|---|---|
| Discharge cycles | 168 (April 2 to May 27, 2008) |
| First capacity | 1.856 Ah |
| Last capacity | 1.325 Ah |
| Drop from first to last | 28.6% |
| First cycle below 1.4 Ah (NASA's end-of-life line) | cycle 125 |

- The overall trend is down: the battery holds less charge the more it is used.
- Sometimes capacity jumps **up**. The four biggest jumps (cycles 20, 31, 48, 90) all come right
  after the battery sat for 33 to 310 hours, while the typical gap between tests is about 5 hours.
  Batteries recover a little capacity after a rest, and the gain fades over the next few cycles.

## Milestone 2: All four batteries, and what "early" and "later" mean

![All four batteries' capacity curves](results/capacity_all_batteries.png)

| Battery | Cutoff voltage | Discharges | First capacity | Last capacity | Lost | First cycle below 1.4 Ah |
|---|---|---|---|---|---|---|
| B0005 | 2.7 V | 168 | 1.856 Ah | 1.325 Ah | 28.6% | 125 |
| B0006 | 2.5 V | 168 | 2.035 Ah | 1.186 Ah | 41.7% | 109 |
| B0007 | 2.2 V | 168 | 1.891 Ah | 1.432 Ah | 24.3% | never |
| B0018 | 2.5 V | 132 | 1.855 Ah | 1.341 Ah | 27.7% | 97 |

Things I noticed that shaped the definitions:

- **B0005, B0006, and B0007 were tested side by side.** Their discharges have the same dates and
  the same rest breaks. B0018 was a separate test run (July to August 2008; the other three ran April to May). So really there are only
  two test campaigns.
- **B0007 never reached 1.4 Ah**, and B0018 only has 132 cycles. So "later" can't mean "when it
  hits end of life." A fixed number of cycles works for every battery.
- **Each battery was drained to a different cutoff voltage**, and the cells started at different
  capacities. So I avoided using raw capacity as an input and used *changes* instead.

**The exact definitions:**

| Term | Meaning |
|---|---|
| Prediction point | Some cycle *k* between 20 and 50 (early life). Each battery gives 31 examples. |
| "Early" measurements | Only data from cycles 1 through *k*. Nothing from the future. |
| "Later" | The next 50 discharge cycles (*k* to *k* + 50). |
| What we predict | Capacity lost over those 50 cycles, in Ah. Both ends are 5-cycle averages so one rest bump counts less. |

Cycle 50 is about the first 40 to 50% of life for the batteries that reached 1.4 Ah.
I didn't use "first 30 cycles → one prediction per battery," because that gives only four examples total.

**Inputs (features) known at cycle *k*:**

1. `recent_slope_ah_per_cycle`: slope of a straight line through the last 20 capacities (how fast it's fading right now)
2. `capacity_lost_so_far_ah`: average of the first 5 cycles minus the average of the latest 5 (how worn it already is)
3. `change_in_seconds_to_3_5v`: how much sooner the voltage now falls below 3.5 V during a discharge, compared to the first 5 cycles. Every battery passes 3.5 V, so this is comparable even with different cutoffs.

## Milestone 3: Simple rule vs. machine learning, tested on unseen batteries

Three ways to predict:

- **Average guess (reference):** always guess the average loss of the training batteries. Uses no measurements from the test battery.
- **Simple rule:** "the recent trend continues": loss = −(recent slope) × 50.
- **Linear regression** (scikit-learn): learns a weight for each of the three features from the training batteries.

**Testing:** leave one battery out. Train on three batteries and test on the fourth, then repeat
so each battery gets one turn as the unseen test battery.

![Predicted vs actual capacity loss for each unseen battery](results/predicted_vs_actual.png)

**Average miss on each unseen battery (Ah, smaller is better):**

| Test battery | Actual loss (avg) | Average guess | Simple rule | Linear regression |
|---|---|---|---|---|
| B0005 | 0.235 | **0.029** | 0.158 | 0.037 |
| B0006 | 0.343 | 0.117 | 0.175 | **0.105** |
| B0007 | 0.215 | 0.054 | 0.128 | **0.046** |
| B0018 | 0.228 | **0.040** | 0.098 | 0.135 |
| **Mean** | | **0.060** | 0.140 | 0.081 |

**What this means:**

- **The simple rule did worst.** Its 20-cycle slope gets thrown off by the rest-recovery jumps.
  On B0005 and B0007 around cycles 25 to 35, the window includes the jumps at cycles 20 and 31,
  so the slope looks flat and the rule predicts almost no loss.
- **Linear regression beat the rule, but not the average guess.** It barely won on B0006 and B0007
  and lost on B0005 and B0018.
- **B0018 is the most honest test**, because it's the only battery from a different test run.
  That's where the model did worst: it learned from three batteries that shared one schedule.
- **The model's weights flip sign between rounds.** For example, the weight on
  `capacity_lost_so_far_ah` is negative in three rounds and positive in one. A model that changes
  its mind that much is learning noise, which is expected with three training batteries.

## Limitations

- **Four batteries, two test campaigns.** Each test round trains on three batteries. The 31
  examples per battery are not independent, since they come from the same battery a cycle apart.
  So the real sample size is closer to 4 than to 124.
- **Rest periods add noise.** Capacity jumps after long rests are not aging, but they show up in
  the measurements. Averaging 5 cycles helps a little.
- **Different cutoff voltages and starting capacities** make the batteries less comparable.
- **The definitions (cycles 20 to 50, 50 cycles ahead, these three features) were picked before
  seeing results**, and I didn't change them afterward. Changing them now to get a better score would
  make the test less trustworthy.
- **Room temperature and 2 A only.** Nothing here says how these batteries would age in other conditions.

## How to run it (Windows)

You need Python 3.10 or newer from https://www.python.org (check "Add python.exe to PATH" during install).

Open **Command Prompt** in the project folder, then:

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python src\plot_capacity.py          (milestone 1: one battery's graph)
python src\compare_batteries.py      (milestone 2: all four batteries)
python src\make_dataset.py           (milestone 3: builds the prediction table)
python src\compare_models.py         (milestone 3: rule vs model on unseen batteries)
```

Every script saves its output into `results\`.

## Project layout

```
battery-aging-prediction/
├── README.md
├── requirements.txt
├── data/
│   ├── README.md               where the data came from and how it is organized
│   └── raw/                    the four NASA .mat files
├── src/
│   ├── battery_data.py         reads a .mat file into a pandas table (one row per discharge)
│   ├── plot_capacity.py        milestone 1 graph for one battery
│   ├── compare_batteries.py    milestone 2 graph + summary table for all four
│   ├── make_dataset.py         definitions of early/later, builds features and targets
│   └── compare_models.py       leave-one-battery-out test of rule vs linear regression
└── results/
    ├── capacity_B0005.png / .csv
    ├── capacity_all_batteries.png
    ├── battery_summary.csv
    ├── prediction_table.csv    every example: features + true answer
    ├── test_predictions.csv    every example with all three predictions
    ├── model_errors.csv        the results table above
    └── predicted_vs_actual.png
```

## Possible next steps

- Add more batteries. NASA's full battery download includes more cells, but most were tested at
  other temperatures or currents, so they would need to be compared carefully.
- Try features that are less affected by rest breaks. This would be a new experiment, and it should be
  reported as one, not as a fix to this one.

## Data source

B. Saha and K. Goebel (2007). "Battery Data Set", NASA Prognostics Data Repository,
NASA Ames Research Center, Moffett Field, CA. See [data/README.md](data/README.md) for details.
