"""Build the offline dashboard from the paired simulation runs."""
import base64
import csv
import json
from pathlib import Path
from random import Random

import joblib

from experiments.evaluate_mitigation import replay
from experiments.scenarios import workload
from simulator.topology import mesh

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).parent


def build():
    graph = mesh()
    nodes = list(graph)
    tree = joblib.load(ROOT / "datasets/phase3_models.joblib")["tree"]
    runs = {}
    keys = ["x", "y", "injected", "delivered", "mean_latency", "queue_utilization",
            "congestion_ratio", "delivery_ratio", "throughput"]
    for i, scenario in enumerate(("uniform", "burst", "source_spike", "local")):
        runs[scenario] = {}
        for j in range(4):
            seed = 300 + 10*i + j
            rng = Random(seed)
            special = rng.choice(nodes)
            trace = list(workload(rng, nodes, graph, special, scenario))
            pair = []
            for enabled in (False, True):
                rows = []
                totals, log = replay(trace, graph, special, scenario, seed, tree, enabled, rows)
                windows = {}
                for r in rows:
                    windows.setdefault(int(r["window_end"]), []).append([r[k] for k in keys])
                pair.append(dict(totals=totals, windows=windows, log=log))
            runs[scenario][seed] = pair
    with (ROOT / "datasets/phase3_metrics.csv").open() as stream:
        metrics = [r for r in csv.DictReader(stream) if r["split"] == "test"]
    data = json.dumps(dict(runs=runs, metrics=metrics), separators=(",", ":"))
    template = (HERE / "screen.html").read_text()
    for font in (HERE / "fonts").glob("*.woff2"):
        encoded = base64.b64encode(font.read_bytes()).decode("ascii")
        template = template.replace(f"url(fonts/{font.name})", f"url(data:font/woff2;base64,{encoded})")
    (HERE / "index.html").write_text(template.replace("__DATA__", data))


if __name__ == "__main__":
    build()
