# Data

## What's here

`raw/` holds four battery files from NASA's Li-ion Battery Aging dataset:

| File | Battery | Discharge cycles | Discharge stopped at |
|---|---|---|---|
| B0005.mat | #5 | 168 | 2.7 V |
| B0006.mat | #6 | 168 | 2.5 V |
| B0007.mat | #7 | 168 | 2.2 V |
| B0018.mat | #18 | 132 | 2.5 V |

All four are 2.0 Ah lithium-ion cells tested at room temperature (24 °C).
Each one was repeatedly:

- **charged** at 1.5 A until it reached 4.2 V, then held at 4.2 V until the current dropped to 20 mA
- **discharged** at 2 A until the voltage fell to the cutoff in the table above
- sometimes given an **impedance** test (measures internal resistance)

NASA stopped testing at "end of life," defined as a 30% drop in rated capacity (2.0 Ah to 1.4 Ah).

## Where it comes from

- NASA Prognostics Center of Excellence (PCoE) data set repository:
  https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/
  (look for "Battery Data Set")
- NASA open data listing: https://data.nasa.gov/dataset/li-ion-battery-aging-datasets

Citation:

> B. Saha and K. Goebel (2007). "Battery Data Set", NASA Prognostics Data Repository,
> NASA Ames Research Center, Moffett Field, CA.

The copies in this folder came from a public GitHub mirror
(https://github.com/XiuzeZhou/RUL, folder `datasets/NASA`) because the NASA download link was not reachable
from the computer this was first built on. They are MATLAB files created in October 2008,
and their contents match NASA's description (168 discharges for B0005, first capacity 1.856 Ah).
To double-check, download NASA's zip yourself and compare these SHA-256 checksums
(in PowerShell: `Get-FileHash data\raw\B0005.mat`):

```
0eae4585baf3f200c09fe24c5ab884f1889679fc75206ca1aa19da704104f0b0  B0005.mat
fa818ab4db5db8ab21e910b6dd6c3e20d3761bb9672089e1a4de8f96074616c5  B0006.mat
d022afa086efaf54ab5b63f05220f5be178c8027e2fa8d68589db0e85a441a3b  B0007.mat
d1e6c923a43ea1c9666b3a90bbb521757a067fd60b4d17dbfaa49c50b179da69  B0018.mat
```

## How the file is organized

Each `.mat` file has one top-level struct named after the battery (for example `B0005`),
with a list called `cycle`. **That list mixes all test types in time order**: charge, discharge, and impedance.
B0005 has 616 entries in that list, but only 168 of them are discharges.

So "cycle number" in this project means **the Nth discharge**, not the position in NASA's list.

Fields on a discharge entry that matter right now:

- `type` = `"discharge"`
- `time` = start time as `[year, month, day, hour, minute, seconds]`
- `ambient_temperature` = room temperature in °C
- `data.Capacity` = measured capacity for that discharge, in amp-hours (Ah)

Each discharge also has full time series (`Voltage_measured`, `Current_measured`,
`Temperature_measured`, `Time`). Those will matter when we build early-cycle features.
