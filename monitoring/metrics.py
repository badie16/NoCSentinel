from collections import defaultdict
from math import floor, isfinite


class WindowMonitor:
    """Per-router counters and time-weighted queue measurements."""

    def __init__(self, nodes, capacity, window):
        if not isfinite(window) or window <= 0:
            raise ValueError("Window duration must be positive and finite")
        self.window = window
        self.capacity = capacity
        self.state = dict.fromkeys(nodes, (0.0, 0))
        self.rows = defaultdict(lambda: defaultdict(float))

    def count(self, node, time, event, value=1):
        self.rows[floor(time / self.window), node][event] += value

    def queue(self, node, time, size):
        start, previous = self.state[node]
        index = floor(start / self.window)
        while start < time:
            end = min(time, (index + 1) * self.window)
            row = self.rows[index, node]
            row["queue_area"] += previous * (end - start)
            if previous >= 0.8 * self.capacity:
                row["congested_time"] += end - start
            start = end
            index += 1
        self.state[node] = time, size

    def records(self, end):
        # Include a full final window so events exactly on a boundary are retained.
        windows = floor(end / self.window) + 1
        for node in self.state:
            self.queue(node, windows * self.window, 0)
        for index in range(windows):
            for node in self.state:
                yield self.record(index, node)

    def record(self, index, node):
        row = self.rows[index, node]
        sent = int(row["injected"])
        received = int(row["delivered"])
        return dict(window_start=index * self.window, window_end=(index + 1) * self.window,
                   x=node[0], y=node[1], injected=sent, delivered=received,
                   dropped=int(row["dropped"]), injection_rate=sent / self.window,
                   throughput=received / self.window,
                   mean_latency=row["latency"] / received if received else "",
                   queue_utilization=row["queue_area"] / (self.window * self.capacity),
                   congestion_ratio=row["congested_time"] / self.window,
                   delivery_ratio=row["successful_injections"] / sent if sent else "")
