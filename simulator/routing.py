def xy_route(source, destination):
    """Yield each router visited, including both endpoints."""
    x, y = source
    end_x, end_y = destination
    yield x, y
    while x != end_x:
        x += 1 if x < end_x else -1
        yield x, y
    while y != end_y:
        y += 1 if y < end_y else -1
        yield x, y
