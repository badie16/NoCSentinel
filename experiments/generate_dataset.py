import argparse
import csv
from pathlib import Path

from monitoring.metrics import WindowMonitor
from simulator.router import Network
from simulator.topology import mesh
from simulator.traffic import uniform_traffic


def main():
    parser = argparse.ArgumentParser(description="Export normal uniform traffic by router and window")
    parser.add_argument("--output", type=Path, default=Path("datasets/uniform.csv"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--packets", type=int, default=1000)
    parser.add_argument("--rate", type=float, default=5)
    parser.add_argument("--window", type=float, default=10)
    args = parser.parse_args()
    graph = mesh()
    try:
        monitor = WindowMonitor(graph, capacity=4, window=args.window)
        network = Network(graph, queue_capacity=monitor.capacity, monitor=monitor)
        network.env.process(uniform_traffic(network, args.packets, args.rate, args.seed))
        network.env.run()
    except ValueError as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        writer = None
        for record in monitor.records(network.env.now):
            record.update(seed=args.seed, scenario="uniform_normal", label=0)
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(record))
                writer.writeheader()
            writer.writerow(record)
    print(f"{args.output}: {network.injected} injected, {network.delivered} delivered, {network.dropped} dropped")


if __name__ == "__main__":
    main()
