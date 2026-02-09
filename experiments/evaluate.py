import csv

import joblib
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from detection.models import predict
from experiments.scenarios import START, dataset
from experiments.train_models import MODEL


def evaluate(splits, output):
    models = joblib.load(MODEL)
    results = []
    for split in splits:
        rows = dataset(split)
        for name, flags in predict(models, rows).items():
            for scenario in ["all", *sorted({r["scenario"] for r in rows})]:
                selected = [(r, f) for r, f in zip(rows, flags)
                            if scenario == "all" or r["scenario"] == scenario]
                truth = [r["label"] for r, _ in selected]
                alerts = [f for _, f in selected]
                tn, fp, fn, tp = confusion_matrix(truth, alerts, labels=[0, 1]).ravel()
                p, recall, f1, _ = precision_recall_fscore_support(
                    truth, alerts, average="binary", zero_division=0)
                first = {}
                for r, flag in selected:
                    if flag and r["label"]:
                        first.setdefault(r["seed"], r["window_end"] - START)
                results.append(dict(split=split, model=name, scenario=scenario,
                                    tn=tn, fp=fp, fn=fn, tp=tp, precision=p, recall=recall,
                                    f1=f1, false_alarm_rate=fp/(fp+tn),
                                    detected_runs=len(first),
                                    mean_delay=np.mean(list(first.values())) if first else ""))
    with open(output, "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    evaluate(("validation", "test"), "datasets/phase3_metrics.csv")
    evaluate(("robustness",), "datasets/robustness.csv")
