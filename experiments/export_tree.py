"""Export the trained injection-rate tree and its exhaustive 8-bit test vectors."""
from pathlib import Path
from math import floor

import joblib
import numpy as np
from sklearn.metrics import confusion_matrix

from experiments.scenarios import WINDOW, dataset
from experiments.train_models import MODEL
from detection.models import matrix

OUTPUT = Path("hardware")
MAX_COUNT = 255


def export():
    model = joblib.load(MODEL)
    classifier = model["tree"]
    tree = classifier.tree_
    feature = model["features"].index("injection_rate")
    if any(f != feature for f in tree.feature if f >= 0):
        raise ValueError("This interface supports injection counts only. Review the new tree inputs.")

    def rules(node, indent):
        left, right = tree.children_left[node], tree.children_right[node]
        if left == right:
            label = classifier.classes_[np.argmax(tree.value[node])]
            return [indent + f"alert <= '{label}';"]
        threshold = floor(tree.threshold[node] * WINDOW)
        return ([indent + f"if to_integer(packet_count) <= {threshold} then"]
                + rules(left, indent + "    ") + [indent + "else"]
                + rules(right, indent + "    ") + [indent + "end if;"])

    OUTPUT.mkdir(exist_ok=True)
    header = """library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity detector is
    port (packet_count : in unsigned(7 downto 0); alert : out std_logic);
end entity;

architecture rtl of detector is
begin
    process(all) is
    begin
"""
    (OUTPUT / "detector.vhd").write_text(header + "\n".join(rules(0, "        "))
                                         + "\n    end process;\nend architecture;\n")
    counts = np.arange(MAX_COUNT + 1)
    samples = np.zeros((len(counts), len(model["features"])))
    samples[:, feature] = counts / WINDOW
    expected = classifier.predict(samples)
    np.savetxt(OUTPUT / "test_vectors.csv", np.column_stack([counts, expected]),
               fmt="%d", delimiter=",")
    rows = dataset("test")
    original = classifier.predict(matrix(rows))
    quantized = expected[np.minimum([r["injected"] for r in rows], MAX_COUNT)]
    labels = [r["label"] for r in rows]
    print(f"{len(rows)} test windows, {np.sum(original != quantized)} changed alerts")
    print("Quantized confusion matrix:", confusion_matrix(labels, quantized).tolist())


if __name__ == "__main__":
    export()
