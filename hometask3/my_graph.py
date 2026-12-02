# Часть (3): мой генератор графа "Метла".
#
# Идея: у метлы есть короткая ручка и много длинных прутьев.
#   - "Ручка" - небольшая полезная часть графа: несколько коротких путей s -> ... -> t.
#   - "Прутья" - длинные цепочки, которые начинаются в истоке и никуда не ведут (тупики).
#     В начале исток насыщает свои рёбра и заливает в каждый прут много потока.
#
# Без эвристик весь этот лишний поток должен вернуться обратно в исток, а для этого
# вершины прута по очереди поднимаются на 1, перекидывая избыток туда-сюда
# ("пинг-понг"), пока не доберутся до высоты n. Это очень много операций relabel.
# Глобальный пересчёт высот сразу видит, что из прутьев сток недостижим, и ставит
# им высоту n за один BFS. Gap тоже помогает: как только высоты прута "отрываются"
# от остальных вершин, появляется пустой уровень и весь прут поднимается сразу.
#
# Запуск:  python my_graph.py
# Создаёт файлы my_tests/broom/n<V>.txt и замеры my_results.csv

import os
import random

from push_relabel import read_graph, solve, CONFIGS, TimeLimitError

TIME_LIMIT = 60


def make_broom(n, seed=0):
    random.seed(seed)
    s = 0
    t = 1
    edges = []
    next_vertex = 2

    # ручка: примерно 10% вершин, несколько путей длины 2..4 от s до t
    handle_size = n // 10
    while next_vertex < 2 + handle_size:
        length = random.randint(2, 4)
        prev = s
        for i in range(length):
            v = next_vertex
            next_vertex += 1
            edges.append((prev, v, random.randint(1, 100)))
            prev = v
        edges.append((prev, t, random.randint(1, 100)))

    # прутья: остальные вершины, цепочки случайной длины, которые заканчиваются тупиком
    while next_vertex < n:
        length = random.randint(n // 50 + 1, n // 10 + 1)
        length = min(length, n - next_vertex)
        prev = s
        for i in range(length):
            v = next_vertex
            next_vertex += 1
            # в прут заливаем много, чтобы было что возвращать
            edges.append((prev, v, random.randint(1000, 2000)))
            prev = v

    return next_vertex, edges, s, t


def write_graph(path, n, edges, s, t):
    with open(path, "w") as f:
        f.write(str(n) + " " + str(len(edges)) + " " + str(s) + " " + str(t) + "\n")
        for (u, v, c) in edges:
            f.write(str(u) + " " + str(v) + " " + str(c) + "\n")


def main():
    os.makedirs("my_tests/broom", exist_ok=True)
    out = open("my_results.csv", "w")
    out.write("family,n,config,flow,correct,push,relabel,ms\n")

    for size in [1024, 2048, 4096, 8192, 16384]:
        n, edges, s, t = make_broom(size)
        path = "my_tests/broom/n" + str(size) + ".txt"
        write_graph(path, n, edges, s, t)
        n, edges, s, t = read_graph(path)

        # правильного ответа нет, поэтому проверяем, что все варианты дают одно и то же
        first_flow = None
        for name in CONFIGS:
            try:
                flow, pushes, relabels, ms = solve(n, edges, s, t, name, TIME_LIMIT)
                if first_flow is None:
                    first_flow = flow
                line = ["broom", n, name, flow, flow == first_flow, pushes, relabels, round(ms, 1)]
            except TimeLimitError:
                line = ["broom", n, name, "", "timeout", "", "", ""]
            print(*line)
            out.write(",".join(str(x) for x in line) + "\n")
            out.flush()

    out.close()


if __name__ == "__main__":
    main()
