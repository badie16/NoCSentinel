import argparse

from simulator.router import Network
from simulator.topology import mesh
from simulator.traffic import uniform_traffic


def main():
    parser = argparse.ArgumentParser(description="Simulate uniform traffic on a NoC mesh")
    parser.add_argument("--width", type=int, default=4)
    parser.add_argument("--height", type=int, default=4)
    parser.add_argument("--queue-capacity", type=int, default=4)
    parser.add_argument("--link-time", type=float, default=1)
    parser.add_argument("--rate", type=float, default=1, help="Network-wide packets per time unit")
    parser.add_argument("--packets", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        network = Network(mesh(args.width, args.height), args.queue_capacity, args.link_time)
        network.env.process(uniform_traffic(network, args.packets, args.rate, args.seed))
        network.env.run()
    except ValueError as error:
        parser.error(str(error))
    print(f"Injected: {network.injected}, delivered: {network.delivered}, dropped: {network.dropped}")
    print(f"Peak waiting packets at one router: {network.peak_waiting}")
    if network.delivered:
        print(f"Mean delivery latency: {network.total_latency / network.delivered:.3f} time units")


if __name__ == "__main__":
    main()
