# Рисует графики по results.csv и my_results.csv.
# Для каждого семейства графов - три картинки рядом:
# время работы, число push и число relabel в зависимости от |V|.
#
# Запуск:  python plots.py   (картинки сохраняются в папку plots/)

import csv
import os

import matplotlib.pyplot as plt

from push_relabel import CONFIGS


def load(path):
    rows = []
    with open(path) as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def plot_family(rows, family, save_to=None):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    columns = [("ms", "время, мс"), ("push", "число push"), ("relabel", "число relabel")]

    for i in range(3):
        column, title = columns[i]
        ax = axes[i]
        for name in CONFIGS:
            xs = []
            ys = []
            for row in rows:
                if row["family"] == family and row["config"] == name and row[column] != "":
                    xs.append(int(row["n"]))
                    ys.append(max(float(row[column]), 0.1))  # 0 нельзя на логарифмической шкале
            if len(xs) > 0:
                ax.plot(xs, ys, marker="o", label=name)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xlabel("|V|")
        ax.set_title(family + ": " + title)
        ax.grid(True, alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    if save_to is not None:
        fig.savefig(save_to, dpi=110)
    return fig


if __name__ == "__main__":
    os.makedirs("plots", exist_ok=True)
    rows = load("results.csv")
    for family in ["ac", "ak", "genrmf_long", "rlg_wide", "vision_grid"]:
        plot_family(rows, family, "plots/" + family + ".png")
    if os.path.exists("my_results.csv"):
        plot_family(load("my_results.csv"), "broom", "plots/broom.png")
    print("готово, картинки в папке plots/")
