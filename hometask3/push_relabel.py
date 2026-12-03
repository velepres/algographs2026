from collections import deque
from time import perf_counter


def read_graph(path):
    with open(path) as f:
        N, M, S, T = map(int, f.readline().split())
        edges = [tuple(map(int, f.readline().split())) for _ in range(M)]
    return N, edges, S, T


def push_relabel(N, edges, S, T, use_global=False, use_gap=False, time_limit=60,
                 adaptive_global=False):
    deadline = perf_counter() + time_limit
    G = [{} for _ in range(N)]
    for v, u, capacity in edges:
        G[v][u] = G[v].get(u, 0) + capacity
        G[u].setdefault(v, 0)

    neighbors = [list(G[v]) for v in range(N)]
    current = [0] * N
    height = [0] * N
    height[S] = N
    excess = [0] * N
    active = deque()
    push_count = 0
    relabel_count = 0
    last_global = 0
    global_period = N
    use_global = use_global or adaptive_global

    if use_gap:
        count = [0] * (N + 1)
        count[0] = N - 1
        count[N] = 1

    def push(v, u, flow):
        nonlocal push_count
        G[v][u] -= flow
        G[u][v] += flow
        excess[v] -= flow
        excess[u] += flow
        push_count += 1

        if excess[u] == flow and u != S and u != T and height[u] < N:
            active.append(u)

    def relabel(v):
        nonlocal relabel_count
        old_height = height[v]
        new_height = N
        for u, capacity in G[v].items():
            if capacity > 0 and height[u] + 1 < new_height:
                new_height = height[u] + 1
        height[v] = new_height
        current[v] = 0
        relabel_count += 1

        if use_gap:
            count[old_height] -= 1
            count[new_height] += 1
            if count[old_height] == 0:
                for u in range(N):
                    h = height[u]
                    if old_height < h < N:
                        height[u] = N
                        count[h] -= 1
                        count[N] += 1

    def global_relabel(adjust_period=False):
        nonlocal height, global_period
        new_height = [N] * N
        new_height[T] = 0
        queue = deque([T])
        while queue:
            v = queue.popleft()
            for u in neighbors[v]:
                # Из u в v должно быть остаточное ребро.
                if new_height[u] == N and u != S and G[u][v] > 0:
                    new_height[u] = new_height[v] + 1
                    queue.append(u)

        if adjust_period:
            active_count = 0
            changed = 0
            for v in active:
                if height[v] < N:
                    active_count += 1
                    if height[v] != new_height[v]:
                        changed += 1

            if active_count > 0:
                if 2 * changed < active_count:
                    global_period *= 2
                else:
                    global_period = max(N // 16 + 1, global_period // 2)

        height = new_height
        current[:] = [0] * N
        active.clear()
        for v in range(N):
            if v != T and height[v] < N and excess[v] > 0:
                active.append(v)

        if use_gap:
            count[:] = [0] * (N + 1)
            for h in height:
                count[h] += 1

    for u in neighbors[S]:
        if G[S][u] > 0:
            push(S, u, G[S][u])

    if use_global:
        global_relabel()

    while active:
        if perf_counter() >= deadline:
            raise TimeoutError

        v = active.popleft()
        while excess[v] > 0 and height[v] < N:
            if current[v] == len(neighbors[v]):
                relabel(v)
                if perf_counter() >= deadline:
                    raise TimeoutError
                continue

            u = neighbors[v][current[v]]
            capacity = G[v][u]
            if capacity > 0 and height[v] == height[u] + 1:
                push(v, u, min(excess[v], capacity))
            else:
                current[v] += 1

        if use_global and relabel_count - last_global >= global_period:
            global_relabel(adjust_period=adaptive_global)
            last_global = relabel_count

    return excess[T], push_count, relabel_count


CONFIGS = {
    "base": {},
    "global": {"use_global": True},
    "gap": {"use_gap": True},
    "global+gap": {"use_global": True, "use_gap": True},
    "global-adaptive": {"adaptive_global": True},
}


def solve(N, edges, S, T, config, time_limit=60):
    start = perf_counter()
    flow, pushes, relabels = push_relabel(N, edges, S, T, time_limit=time_limit, **CONFIGS[config])
    return flow, pushes, relabels, (perf_counter() - start) * 1000


if __name__ == "__main__":
    import sys

    graph = read_graph(sys.argv[1])
    config = sys.argv[2] if len(sys.argv) > 2 else "base"
    flow, pushes, relabels, ms = solve(*graph, config)
    print(f"flow={flow}, push={pushes}, relabel={relabels}, ms={ms:.1f}")
