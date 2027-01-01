# NoCSentinel

[![Simulation in Python](https://img.shields.io/badge/Simulation-Python-3776AB?logo=python&logoColor=white)](simulator/)
[![Detection with scikit-learn](https://img.shields.io/badge/Detection-scikit--learn-F7931E)](detection/models.py)
[![Hardware detector in VHDL](https://img.shields.io/badge/Hardware-VHDL-654A91)](hardware/detector.vhd)
[![Dashboard with 16 paired runs](https://img.shields.io/badge/Dashboard-16_paired_runs-187B72)](dashboard/index.html)

NoCSentinel simulates a 4 × 4 network-on-chip to answer a practical question: can a router detect when one source sends an unusual amount of traffic, and does limiting that source help legitimate packets get through?

The project compares three detectors on the same simulated workloads and exports the trained decision tree to VHDL.

The French-language [offline dashboard](dashboard/index.html) includes 16 paired runs. Download `dashboard/index.html` and open it in a browser, choose a scenario and seed, then select a router and observation window. Toggle mitigation to inspect the same offered traffic under the two policies.

## Architecture

NetworkX defines the 4 × 4 mesh. SimPy moves packets along XY routes, models contention on each directed link, and tracks each router’s bounded waiting queue. The diagram follows a replay with mitigation enabled.

```mermaid
flowchart TD
    traffic["Offered packet trace"] --> gate["Per-source injection quota"]
    gate -->|Admitted packets| mesh["Mesh simulator"]
    mesh --> monitor["Per-router window measurements"]
    monitor -->|At window close| tree["Trained decision tree"]
    tree -->|Flagged sources for next window| gate
```

For example, if a source injects 18 packets during the window ending at time 60, it crosses the learned threshold of 17. At time 60 the controller flags that source and admits up to 10 of its packets during the next window. Other sources keep their own admission state.

The offline dashboard embeds measurements and decisions from paired replays of the same trace with mitigation enabled and disabled. A separate export step translates the trained tree into a combinational VHDL detector with an 8-bit packet-count input and a one-bit alert output. [Dashboard builder](dashboard/build.py) · [VHDL export](experiments/export_tree.py)

## Experimental results

The original held-out test contains 5,120 router windows from 16 runs. Forty positive windows come from four simulated source spikes. Training, validation and test runs use distinct seeds. Detection delay is measured at window close.

| Detector | Precision | Recall | F1 | False alerts |
| --- | ---: | ---: | ---: | ---: |
| Fixed threshold | 34.5% | 100% | 0.513 | 76 |
| Isolation Forest | 50.6% | 100% | 0.672 | 39 |
| Decision tree | 95.2% | 100% | 0.976 | 2 |

### Robustness

The frozen models were evaluated on 24 additional runs with seeds 400–407, 410–417 and 420–427. The weak spike redirects 8% of peak-period injections to a selected source. The short spike uses the original 25% probability for one 10-unit window. The legitimate heavy burst doubles the original peak arrival rate to 20 packets per unit time. Source labels cover the active window of the simulated spike.

| Scenario | Decision tree result |
| --- | --- |
| Weak spike | Detected 14 of 80 positive windows, across 7 of 8 runs |
| Short spike | Detected all 8 positive windows at their close |
| Legitimate heavy burst | Raised 178 false alerts over 2,560 normal windows (6.95%) |

The tree relies on a single injection threshold. Lower-intensity spikes often fall below it and high legitimate loads sometimes exceed it. See [all model results](datasets/robustness.csv) and the [original evaluation](datasets/phase3_metrics.csv).

### Mitigation

After an alert the source can inject up to 10 packets in the next 10 time units. Across the four original spike traces, legitimate deliveries rose from 4,751 to 4,762 and mean delivery latency fell from 3.258 to 3.245 simulated time units. The limiter discarded 325 abnormal packets and 57 legitimate packets. The other 12 traces had no packets discarded by the limiter. [Paired results](datasets/phase4_results.csv) and [decision log](datasets/phase4_decisions.csv).

### Hardware equivalence

The exported combinational tree raises an alert at 17 injected packets in a completed 10-unit window. Counts saturate at 255. Predictions agreed across all 5,120 original test windows after quantization. GHDL checks all 256 possible inputs against Python-generated vectors. These checks establish functional equivalence for the exported detector. Hardware area, timing and power are unmeasured.

## Reproduce

From the project root activate the existing Python environment with `source .venv/bin/activate`. For a new environment run `python -m venv .venv`, activate it and install `pip install -r requirements.txt -r requirements-dev.txt`. GHDL and Node.js are separate tools for RTL and dashboard checks.

```bash
python -m experiments.run_simulation --packets 100 --seed 42
python -m experiments.generate_dataset
python -m experiments.train_models
python -m experiments.evaluate
python -m experiments.evaluate_mitigation
python -m experiments.export_tree
python -m dashboard.build
python -m pytest -q
node tests/dashboard_controls.cjs
(cd hardware && ghdl -a --std=08 detector.vhd detector_tb.vhd && ghdl -e --std=08 detector_tb && ghdl -r --std=08 detector_tb --assert-level=error)
```

The dashboard build embeds run data and fonts in one HTML file. Streamlit can also serve it with `streamlit run dashboard/app.py`. The Node check exercises navigation, selectors, router inspection and mitigation using an in-memory DOM adapter. Browser layout requires a separate visual check.

## Implementation

| Directory | Contents |
| --- | --- |
| simulator | NetworkX mesh, deterministic XY routing, SimPy link contention and bounded router queues |
| monitoring | Per-router counters, time-weighted queue occupancy and congestion |
| detection | Fixed threshold, Isolation Forest and supervised depth-limited decision tree |
| mitigation | Window-based injection quota |
| experiments | Traffic generation, training, evaluation, paired replays and RTL export |
| datasets | Generated CSVs and fitted models |
| hardware | VHDL implementation, exhaustive vectors and testbench |
| dashboard | Offline dashboard, template, fonts, build script and Streamlit entry point |
| tests | Regression tests and dashboard interaction checks |

Latency measures simulated time from injection to delivery for packets received in the window. Delivery ratio tracks the eventual outcomes of packets injected in that window. Congestion measures the fraction of time the waiting buffer is at least 80% full. All experiments use synthetic packet-level traffic. Effectiveness on physical hardware remains untested.

## Author

Badie BAHIDA
