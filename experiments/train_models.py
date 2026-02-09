from pathlib import Path

import joblib

from detection.models import train
from experiments.scenarios import dataset

MODEL = Path("datasets/phase3_models.joblib")


def main():
    models = train(dataset("train"))
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(models, MODEL)
    print(f"Saved {MODEL}")


if __name__ == "__main__":
    main()
