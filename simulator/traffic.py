from math import isfinite
from random import Random


def uniform_traffic(network, packets, rate, seed):
    """Generate uniform endpoint pairs with exponential interarrival times."""
    if packets < 0 or not isfinite(rate) or rate <= 0:
        raise ValueError("Packet count must be nonnegative and rate positive")
    rng = Random(seed)
    nodes = list(network.graph)
    for _ in range(packets):
        yield network.env.timeout(rng.expovariate(rate))
        endpoints = rng.sample(nodes, 2) if len(nodes) > 1 else (nodes[0], nodes[0])
        network.inject(*endpoints)
