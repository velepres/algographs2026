import csv
import json
import sys
from pathlib import Path

from push_relabel import CONFIGS, read_graph, solve


HEADER = ["family", "n", "config", "flow", "correct", "push", "relabel", "ms"]


def measure(writer, family, graph, expected):
    N, edges, S, T = graph
    for config in CONFIGS:
        try:
            flow, pushes, relabels, ms = solve(N, edges, S, T, config)
            row = [family, N, config, flow, flow == expected, pushes, relabels, round(ms, 1)]
        except TimeoutError:
            row = [family, N, config, "", "timeout", "", "", ""]
        writer.writerow(row)
        print(*row, flush=True)


def main():
    family = sys.argv[1] if len(sys.argv) > 1 else None
    tests = Path(__file__).parent / "tests"
    with (tests / "answers.json").open(encoding="utf-8") as f:
        answers = json.load(f)

    tests_to_run = [test for test in answers if family is None or test["family"] == family]
    if not tests_to_run:
        raise SystemExit(f"Unknown test family: {family}")

    filename = "results.csv" if family is None else f"results_{family}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for test in tests_to_run:
            graph = read_graph(tests / test["path"])
            measure(writer, test["family"], graph, test["max_flow"])
            f.flush()


if __name__ == "__main__":
    main()
