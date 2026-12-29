# Battery and chilled-water dispatch under an import cap

[Controller](dispatch.py) · [60-case sensitivity analysis](results/sensitivity.csv) · [Tests](test_dispatch.py)

At the cheapest hour, the controller charged both stores and pushed grid imports to 12 kW. An 8 kW cap raised the simulated daily bill from €26.94 to €27.77. With forecasts 15% above actual demand, that same cap made the eight-hour plan infeasible at 08:00. [Forecast sensitivity](#forecast-sensitivity)

![Hourly grid imports for three policies and the associated tariff](results/dispatch.svg)

## One synthetic day

All three policies deliver the same cooling load. The battery and thermal store start and finish empty. The reference run assumes perfect forecasts, an eight-hour horizon and hourly decisions.

| Policy | Electricity bill | Peak import | Imported electricity |
|---|---:|---:|---:|
| Direct cooling, idle storage | €29.99 | 10 kW | 132.00 kWh |
| Cost-minimising MPC | €26.94 | 12 kW | 133.44 kWh |
| MPC with an 8 kW import limit | €27.77 | 8 kW | 133.44 kWh |

At 07:00 the tariff falls to €0.09/kWh. Charging both stores then creates a new peak in the unconstrained schedule. An 8 kW limit moves some charging earlier and leaves less energy available to offset expensive afternoon consumption. Both schedules buy slightly more electricity than direct cooling because storage incurs losses.

## Reproduce the study

Run from this directory in a Python 3.12 virtual environment.

```bash
python -m pip install -r requirements.txt
python dispatch.py
python experiments.py
python plot.py
python -m unittest -v
```

[dispatch.py](dispatch.py) specifies the hourly load and tariff arrays and the optimisation model. [experiments.py](experiments.py) writes three dispatch traces and a [60-case sensitivity table](results/sensitivity.csv). The source inputs are synthetic and self-contained. Reference versions are NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

## Model

At each step, SciPy HiGHS minimises the sum of hourly tariffs multiplied by grid imports. The controller implements the first decision and re-solves with the updated energy levels. The horizon shortens as midnight approaches.

- Grid import plus battery discharge supplies the base load, chiller electricity and battery charging. Export is disabled.
- A chiller with constant COP 3 delivers up to 24 kW of cooling. Its output plus cold discharge meets cooling demand and cold charging.
- The battery stores 8 kWh with 4 kW ports. The chilled-water store holds 18 kWh of cooling with 9 kW thermal ports. Each direction is 95% efficient.
- For an hour-long interval each state follows `E_next = E + 0.95 * charge - discharge / 0.95`. The end-of-day condition applies when the horizon includes midnight.

The LP allows both ports to operate. A separate audit rejects a returned schedule if both ports on one store operate simultaneously, an energy balance fails or a state or power limit is violated.

## Forecast sensitivity

The sweep crosses horizons of 2, 4, 8, 12 and 24 hours with import caps of 8, 9, 10 kW or none, and future cooling loads scaled by 0.85, 1 or 1.15. Current demand is always observed. Only the controller's future inputs change.

Ten of 60 runs encounter an infeasible planning problem. For example, with an eight-hour horizon and forecasts 15% too high, the 8 kW case fails at 08:00. Raising the ceiling to 9 kW makes the run feasible. A failed plan does not establish unmet physical demand. The output records the first failure and leaves costs blank. A deployed controller would need a fallback policy and explicit priorities for violations.

This simplified model assumes prescribed cooling loads and ignores building temperature dynamics, demand charges and equipment start-up costs. Its figures describe this scenario only.
