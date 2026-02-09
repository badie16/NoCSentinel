import csv
from collections import Counter
from random import Random

import joblib

from experiments.scenarios import END, START, STOP, WINDOW, workload
from experiments.train_models import MODEL
from mitigation.controller import Controller
from monitoring.metrics import WindowMonitor
from simulator.router import Network
from simulator.topology import mesh


def replay(trace, graph, special, scenario, seed, tree, enabled, window_records=None):
    monitor = WindowMonitor(graph, 4, WINDOW)
    network = Network(graph, monitor=monitor)
    controller = Controller(tree)
    stats = Counter()
    log = []
    env = network.env

    def observe(packet, kind, start):
        if (yield packet):
            stats[kind + "_delivered"] += 1
            stats[kind + "_latency"] += env.now - start

    def control():
        for end in range(WINDOW, END, WINDOW):
            yield env.timeout(WINDOW)
            index = end // WINDOW - 1
            flags = controller.update(monitor, network, index)
            for node in graph:
                truth = scenario == "source_spike" and START <= end - WINDOW < STOP and node == special
                if node in flags or truth:
                    log.append(dict(seed=seed, scenario=scenario, enabled=enabled,
                                    decision_time=end, x=node[0], y=node[1],
                                    predicted=int(node in flags), observed_label=int(truth),
                                    limit_applied=int(enabled and node in flags)))

    def inject():
        for start, src, dst, abnormal in trace:
            yield env.timeout(start - env.now)
            kind = "abnormal" if abnormal else "normal"
            stats[kind + "_offered"] += 1
            if enabled and not controller.admit(src):
                stats[kind + "_limited"] += 1
                continue
            env.process(observe(network.inject(src, dst), kind, start))

    env.process(control())
    env.process(inject())
    env.run()
    if window_records is not None:
        window_records.extend(r for r in monitor.records(env.now) if r["window_start"] < END)
    row = dict(seed=seed, scenario=scenario, enabled=enabled)
    for kind in ("normal", "abnormal"):
        for key in ("offered", "limited", "delivered"):
            field = kind + "_" + key
            row[field] = stats[field]
    row["normal_latency_total"] = stats["normal_latency"]
    delivered = row["normal_delivered"]
    row["normal_mean_latency"] = stats["normal_latency"] / delivered if delivered else ""
    row["normal_throughput"] = delivered / env.now
    return row, log


def write(name, rows):
    with open(f"datasets/{name}.csv", "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    tree = joblib.load(MODEL)["tree"]
    results, decisions = [], []
    graph = mesh()
    nodes = list(graph)
    for i, scenario in enumerate(("uniform", "burst", "source_spike", "local")):
        for j in range(4):
            seed = 300 + 10*i + j
            rng = Random(seed)
            special = rng.choice(nodes)
            trace = list(workload(rng, nodes, graph, special, scenario))
            for enabled in (False, True):
                row, log = replay(trace, graph, special, scenario, seed, tree, enabled)
                results.append(row)
                decisions.extend(log)
    write("phase4_results", results)
    write("phase4_decisions", decisions)


if __name__ == "__main__":
    main()
