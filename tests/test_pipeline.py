import numpy as np
import pytest

from experiments.scenarios import simulate
from mitigation.controller import Controller
from monitoring.metrics import WindowMonitor
from simulator.router import Network
from simulator.routing import xy_route
from simulator.topology import mesh


@pytest.mark.parametrize("source,target", [((0, 0), (3, 2)), ((2, 3), (0, 0)), ((1, 1), (1, 1))])
def test_xy_route(source, target):
    route = list(xy_route(source, target))
    assert route[0] == source and route[-1] == target
    turn = route.index((target[0], source[1]))
    assert all(y == source[1] for _, y in route[:turn])
    assert all(x == target[0] for x, _ in route[turn:])
    assert all(abs(x-u) + abs(y-v) == 1 for (x,y),(u,v) in zip(route, route[1:]))


def test_contention_and_window_boundaries():
    graph = mesh(2, 1)
    monitor = WindowMonitor(graph, 1, 1)
    net = Network(graph, queue_capacity=1, monitor=monitor)
    for _ in range(3):
        net.inject((0, 0), (1, 0))
    net.env.run()
    assert (net.delivered, net.dropped) == (2, 1)
    rows = {(r["window_start"], r["x"]): r for r in monitor.records(net.env.now)}
    assert rows[0, 0]["delivery_ratio"] == pytest.approx(2/3)
    assert rows[0, 0]["queue_utilization"] == 1
    assert rows[1, 1]["mean_latency"] == 1
    assert rows[2, 1]["mean_latency"] == 2


def test_quota_expires_after_one_window():
    class InjectionRule:
        def predict(self, values):
            return np.asarray(values)[:, 0] > 1.65

    graph = mesh(2, 1)
    monitor = WindowMonitor(graph, 4, 10)
    net = Network(graph, monitor=monitor)
    node = (0, 0)
    monitor.count(node, 0, "injected", 17)
    controller = Controller(InjectionRule(), quota=1)
    assert controller.update(monitor, net, 0) == {node}
    assert controller.admit(node) and not controller.admit(node)
    assert controller.admit((1, 0))
    assert controller.update(monitor, net, 1) == set()
    assert controller.admit(node)


@pytest.mark.parametrize("scenario,positives", [("weak_spike", 10), ("short_spike", 1), ("heavy_burst", 0)])
def test_reproducible_scenarios(scenario, positives):
    rows = list(simulate(400, scenario))
    assert rows == list(simulate(400, scenario))
    assert len(rows) == 320
    assert sum(r["label"] for r in rows) == positives
