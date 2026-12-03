import csv

from run_tests import HEADER, measure


def make_graph(N):
    S, T = 0, 1
    # Короткий путь до стока и длинная цепочка, которая заканчивается тупиком.
    edges = [(S, 2, 5), (2, T, 5), (S, 3, 10)]
    for v in range(3, N - 1):
        edges.append((v, v + 1, 10))
    return N, edges, S, T


def main():
    with open("my_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for N in [256, 512, 1024, 2048, 4096]:
            measure(writer, "chain", make_graph(N), 5)
            f.flush()


if __name__ == "__main__":
    main()
