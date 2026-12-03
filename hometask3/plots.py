import csv
from pathlib import Path

import matplotlib.pyplot as plt

from push_relabel import CONFIGS


PLOT_FILES = {
    "ac": "ac.png",
    "ak": "ak.png",
    "genrmf_long": "genrmf_long.png",
    "rlg_wide": "rlg_wide.png",
    "vision_grid": "vision_grid.png",
    "chain": "broom.png",
}


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot_family(rows, family):
    data = [row for row in rows if row["family"] == family]
    sizes = sorted({int(row["n"]) for row in data})
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.5), layout="constrained")
    columns = [("ms", "Время, мс"), ("push", "Число push"), ("relabel", "Число relabel")]

    for ax, (column, label) in zip(axes, columns):
        for config in CONFIGS:
            series = {int(r["n"]): r[column] for r in data if r["config"] == config}
            ys = [float(series[n] or "nan") for n in sizes]
            line = "-." if config == "global-adaptive" else "-"
            ax.plot(sizes, ys, line, marker="o", markersize=4, label=config)

        ax.set_xscale("log", base=2)
        ax.set_xticks(sizes, labels=[str(n) for n in sizes])
        has_zero = any(row[column] != "" and float(row[column]) == 0 for row in data)
        if has_zero:
            ax.set_yscale("symlog", linthresh=1)
            ax.set_ylim(bottom=-0.3)
        else:
            ax.set_yscale("log")
        ax.set_xlabel("Число вершин")
        ax.set_title(label)
        ax.grid(alpha=0.25)

    fig.suptitle(family)
    axes[0].legend(fontsize=8)
    return fig


if __name__ == "__main__":
    rows = load("results.csv") + load("my_results.csv")
    folder = Path("plots")
    folder.mkdir(exist_ok=True)
    for family, filename in PLOT_FILES.items():
        fig = plot_family(rows, family)
        fig.savefig(folder / filename, dpi=120)
        plt.close(fig)
