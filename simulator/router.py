from math import isfinite

import simpy

from .routing import xy_route


class Network:
    """One shared waiting buffer per router and one server per directed link."""

    def __init__(self, graph, queue_capacity=4, link_time=1.0, monitor=None):
        if queue_capacity < 1 or not isfinite(link_time) or link_time <= 0:
            raise ValueError("Queue capacity and link service time must be positive")
        self.env = simpy.Environment()
        self.graph = graph
        self.monitor = monitor
        self.capacity = queue_capacity
        self.link_time = link_time
        self.links = {(u, v): simpy.Resource(self.env) for u in graph for v in graph[u]}
        self.waiting = dict.fromkeys(graph, 0)
        self.peak_waiting = 0
        self.injected = self.delivered = self.dropped = 0
        self.total_latency = 0.0

    def inject(self, source, destination):
        if source not in self.graph or destination not in self.graph:
            raise ValueError("Packet endpoint outside the mesh")
        self.injected += 1
        if self.monitor:
            self.monitor.count(source, self.env.now, "injected")
        return self.env.process(self._forward(source, destination))

    def _forward(self, source, destination):
        start = self.env.now
        route = xy_route(source, destination)
        router = next(route)
        for neighbor in route:
            link = self.links[router, neighbor]
            busy = link.count == link.capacity
            if busy and self.waiting[router] >= self.capacity:
                self.dropped += 1
                if self.monitor:
                    self.monitor.count(router, self.env.now, "dropped")
                return False
            with link.request() as request:
                if busy:
                    self.waiting[router] += 1
                    if self.monitor:
                        self.monitor.queue(router, self.env.now, self.waiting[router])
                    self.peak_waiting = max(self.peak_waiting, self.waiting[router])
                yield request
                if busy:
                    self.waiting[router] -= 1
                    if self.monitor:
                        self.monitor.queue(router, self.env.now, self.waiting[router])
                yield self.env.timeout(self.link_time)
            router = neighbor
        if self.monitor:
            self.monitor.count(destination, self.env.now, "delivered")
            self.monitor.count(destination, self.env.now, "latency", self.env.now - start)
            self.monitor.count(source, start, "successful_injections")
        self.delivered += 1
        self.total_latency += self.env.now - start
        return True
