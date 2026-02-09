import networkx as nx


def mesh(width=4, height=4):
    if min(width, height) < 1:
        raise ValueError("Mesh dimensions must be positive")
    return nx.grid_2d_graph(width, height)
