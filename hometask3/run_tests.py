# Запускает все варианты PushRelabel на всех тестах из папки tests/
# и сохраняет замеры в results.csv.
#
# Запуск:  python run_tests.py
# Можно только одно семейство:  python run_tests.py ak

import json
import sys

from push_relabel import read_graph, solve, CONFIGS, TimeLimitError

TIME_LIMIT = 60  # секунд, дольше не ждём (разрешено условием)


def main():
    with open("tests/answers.json") as f:
        answers = json.load(f)

    only_family = sys.argv[1] if len(sys.argv) > 1 else None
    out_name = "results.csv" if only_family is None else "results_" + only_family + ".csv"

    out = open(out_name, "w")
    out.write("family,n,config,flow,correct,push,relabel,ms\n")

    for test in answers:
        if only_family is not None and test["family"] != only_family:
            continue
        n, edges, s, t = read_graph("tests/" + test["path"])
        for name in CONFIGS:
            try:
                flow, pushes, relabels, ms = solve(n, edges, s, t, name, TIME_LIMIT)
                ok = (flow == test["max_flow"])
                line = [test["family"], n, name, flow, ok, pushes, relabels, round(ms, 1)]
            except TimeLimitError:
                # не уложились в минуту - записываем пустые значения
                line = [test["family"], n, name, "", "timeout", "", "", ""]
            print(*line)
            out.write(",".join(str(x) for x in line) + "\n")
            out.flush()

    out.close()


if __name__ == "__main__":
    main()
