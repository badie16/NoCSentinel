from detection.models import matrix


class Controller:
    def __init__(self, tree, quota=10):
        self.tree = tree
        self.quota = quota
        self.remaining = {}

    def update(self, monitor, network, index):
        nodes = list(network.graph)
        end = (index + 1) * monitor.window
        for node in nodes:
            monitor.queue(node, end, network.waiting[node])
        rows = [monitor.record(index, node) for node in nodes]
        flags = self.tree.predict(matrix(rows))
        self.remaining = {n: self.quota for n, flag in zip(nodes, flags) if flag}
        return set(self.remaining)

    def admit(self, node):
        if node not in self.remaining:
            return True
        if self.remaining[node] == 0:
            return False
        self.remaining[node] -= 1
        return True
