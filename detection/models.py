import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.tree import DecisionTreeClassifier

FEATURES = ("injection_rate", "throughput", "queue_utilization", "congestion_ratio")


def matrix(rows):
    return np.array([[row[key] for key in FEATURES] for row in rows])


def train(rows):
    x = matrix(rows)
    labels = np.array([r["label"] for r in rows])
    normal = x[labels == 0]
    forest = IsolationForest(random_state=42, contamination=0.01).fit(normal)
    tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=42)
    tree.fit(x, labels)
    return {"threshold": float(np.quantile(normal[:, 0], 0.99)),
            "forest": forest, "tree": tree, "features": FEATURES}


def predict(models, rows):
    x = matrix(rows)
    return {"threshold": x[:, 0] > models["threshold"],
            "forest": models["forest"].predict(x) == -1,
            "tree": models["tree"].predict(x)}
