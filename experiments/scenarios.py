from random import Random

from monitoring.metrics import WindowMonitor
from simulator.router import Network
from simulator.topology import mesh

WINDOW = 10
START = 50
STOP = 150
END = 200


SPIKE_PROBABILITY = {"source_spike": 0.25, "short_spike": 0.25, "weak_spike": 0.08}


def stop_time(scenario):
    return START + WINDOW if scenario == "short_spike" else STOP


def workload(rng, nodes, graph, special, scenario):
    now = 0.0
    # Sample each constant-rate interval independently at its boundaries.
    stop = stop_time(scenario)
    for begin, end in [(0, START), (START, stop), (stop, END)]:
        active = begin == START
        rate = 10 if active and scenario != "uniform" else 5
        if active and scenario == "heavy_burst":
            rate = 20
        while True:
            delay = rng.expovariate(rate)
            if now + delay >= end:
                now = end
                break
            now += delay
            src, dst = rng.sample(nodes, 2)
            abnormal = active and scenario in SPIKE_PROBABILITY and rng.random() < SPIKE_PROBABILITY[scenario]
            if abnormal:
                src = special
                dst = rng.choice([node for node in nodes if node != src])
            if active and scenario == "local" and rng.random() < 0.8:
                dst = rng.choice(list(graph.neighbors(src)))
            yield now, src, dst, abnormal


def simulate(seed, scenario):
    rng = Random(seed)
    graph = mesh()
    nodes = list(graph)
    special = rng.choice(nodes)
    monitor = WindowMonitor(nodes, 4, WINDOW)
    network = Network(graph, monitor=monitor)

    def traffic():
        for time, src, dst, _ in workload(rng, nodes, graph, special, scenario):
            yield network.env.timeout(time - network.env.now)
            network.inject(src, dst)

    network.env.process(traffic())
    network.env.run()
    for row in monitor.records(network.env.now):
        t = row["window_start"]
        if t < END:
            row.update(seed=seed, scenario=scenario, label=int(
                scenario in SPIKE_PROBABILITY and START <= t < stop_time(scenario) and
                (row["x"], row["y"]) == special))
            yield row


def dataset(split):
    if split == "robustness":
        return [row for i, scenario in enumerate(("weak_spike", "short_spike", "heavy_burst"))
                for seed in range(400 + 10*i, 408 + 10*i) for row in simulate(seed, scenario)]
    scenarios = ["uniform", "burst", "source_spike"]
    if split == "test":
        scenarios.append("local")
    base, repeats = {"train": (100, 6), "validation": (200, 3), "test": (300, 4)}[split]
    return [row for i, scenario in enumerate(scenarios) for j in range(repeats)
            for row in simulate(base + 10*i + j, scenario)]
