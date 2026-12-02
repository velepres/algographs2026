# Домашнее задание 3. Алгоритм PushRelabel для максимального потока.
#
# Граф храню так:
#   to[e]  - в какую вершину ведёт ребро номер e
#   cap[e] - сколько ещё можно пропустить по ребру e (остаточная пропускная способность)
#   adj[v] - список номеров рёбер, которые выходят из вершины v
# Каждое ребро добавляю вместе с обратным, у обратного cap = 0.
# Прямое ребро получает чётный номер, обратное - следующий нечётный,
# поэтому обратное к ребру e - это e ^ 1 (0 <-> 1, 2 <-> 3, ...).
#
# Эвристики включаются флагами:
#   use_highest - брать активную вершину с самой большой высотой (иначе очередь FIFO)
#   use_global  - глобальный пересчёт высот (BFS от стока) каждые n обычных relabel
#   use_gap     - gap relabeling: если на какой-то высоте не осталось вершин,
#                 то все вершины выше неё поднимаем сразу на высоту n
#   use_smart_global - моя эвристика "умный будильник": глобальный пересчёт,
#                 но период между пересчётами подстраивается сам
#                 (подробное объяснение в README.md)

import time
from collections import deque


def read_graph(path):
    # читаем граф из файла в формате из условия
    with open(path) as f:
        first = f.readline().split()
        n = int(first[0])
        m = int(first[1])
        s = int(first[2])
        t = int(first[3])
        edges = []
        for i in range(m):
            parts = f.readline().split()
            edges.append((int(parts[0]), int(parts[1]), int(parts[2])))
    return n, edges, s, t


class TimeLimitError(Exception):
    # бросаем, если алгоритм работает дольше time_limit секунд
    pass


class PushRelabel:
    def __init__(self, n, edges, s, t,
                 use_highest=False, use_global=False, use_gap=False,
                 use_smart_global=False, time_limit=60):
        self.n = n
        self.s = s
        self.t = t
        self.use_highest = use_highest
        self.use_global = use_global or use_smart_global
        self.use_gap = use_gap
        self.use_smart_global = use_smart_global
        self.time_limit = time_limit

        # строим остаточную сеть
        self.to = []
        self.cap = []
        self.adj = [[] for i in range(n)]
        for (u, v, c) in edges:
            self.adj[u].append(len(self.to))
            self.to.append(v)
            self.cap.append(c)
            self.adj[v].append(len(self.to))
            self.to.append(u)
            self.cap.append(0)

        self.height = [0] * n
        self.excess = [0] * n
        self.current = [0] * n          # "текущее ребро" для каждой вершины
        self.count = [0] * (2 * n + 2)  # сколько вершин на каждой высоте (нужно для gap)

        # активные вершины
        self.in_queue = [False] * n
        self.queue = deque()                        # для FIFO
        self.buckets = [[] for i in range(n)]       # для highest-label: buckets[h] - вершины высоты h
        self.max_bucket = 0

        # счётчики для замеров
        self.push_count = 0
        self.relabel_count = 0
        self.global_count = 0
        self.gap_count = 0

        # для глобального пересчёта
        self.relabels_since_global = 0
        self.global_period = n   # по условию: раз в |V| операций relabel

    # ---------- работа со списком активных вершин ----------

    def add_active(self, v):
        if v == self.s or v == self.t:
            return
        if self.in_queue[v] or self.height[v] >= self.n:
            return
        self.in_queue[v] = True
        if self.use_highest:
            h = self.height[v]
            self.buckets[h].append(v)
            if h > self.max_bucket:
                self.max_bucket = h
        else:
            self.queue.append(v)

    def get_active(self):
        # возвращает следующую активную вершину или -1, если их нет
        if self.use_highest:
            while self.max_bucket >= 0:
                if len(self.buckets[self.max_bucket]) > 0:
                    v = self.buckets[self.max_bucket].pop()
                    self.in_queue[v] = False
                    # вершину могли поднять gap-ом, тогда пропускаем её
                    if self.height[v] < self.n and self.excess[v] > 0:
                        return v
                else:
                    self.max_bucket -= 1
            self.max_bucket = 0
            return -1
        else:
            while len(self.queue) > 0:
                v = self.queue.popleft()
                self.in_queue[v] = False
                if self.height[v] < self.n and self.excess[v] > 0:
                    return v
            return -1

    # ---------- основные операции ----------

    def push(self, v, e):
        u = self.to[e]
        delta = min(self.excess[v], self.cap[e])
        self.cap[e] -= delta
        self.cap[e ^ 1] += delta
        self.excess[v] -= delta
        self.excess[u] += delta
        self.push_count += 1
        if self.excess[u] == delta:
            # у u раньше не было избытка, теперь она активная
            self.add_active(u)

    def relabel(self, v):
        self.relabel_count += 1
        self.relabels_since_global += 1
        old_height = self.height[v]

        # новая высота = 1 + минимальная высота соседа, куда ещё можно что-то протолкнуть
        min_h = 2 * self.n
        for e in self.adj[v]:
            if self.cap[e] > 0:
                h = self.height[self.to[e]]
                if h < min_h:
                    min_h = h
        new_height = min_h + 1
        if new_height > self.n:
            new_height = self.n

        self.count[old_height] -= 1
        self.height[v] = new_height
        self.count[new_height] += 1
        self.current[v] = 0

        # gap: на высоте old_height никого не осталось
        if self.use_gap and self.count[old_height] == 0 and old_height < self.n:
            self.gap(old_height)

    def gap(self, k):
        # все вершины с высотой между k и n уже не могут дойти до стока,
        # поэтому сразу поднимаем их на высоту n
        self.gap_count += 1
        for v in range(self.n):
            h = self.height[v]
            if k < h < self.n:
                self.count[h] -= 1
                self.height[v] = self.n
                self.count[self.n] += 1

    def global_relabel(self):
        # BFS от стока по обратным рёбрам остаточной сети.
        # Высота вершины = расстояние до стока. Кто не дошёл - высота n.
        self.global_count += 1
        n = self.n
        old_height = self.height
        new_height = [n] * n
        new_height[self.t] = 0
        q = deque()
        q.append(self.t)
        while len(q) > 0:
            v = q.popleft()
            for e in self.adj[v]:
                u = self.to[e]
                # ребро u -> v это e ^ 1, по нему должно быть место
                if self.cap[e ^ 1] > 0 and new_height[u] == n and u != self.s:
                    new_height[u] = new_height[v] + 1
                    q.append(u)
        new_height[self.s] = n

        # для "умного будильника" считаем, сколько вершин изменили высоту
        changed = 0
        for v in range(n):
            if self.excess[v] > 0 and new_height[v] != old_height[v]:
                changed += 1

        self.height = new_height
        self.count = [0] * (2 * n + 2)
        for v in range(n):
            self.count[new_height[v]] += 1
            self.current[v] = 0

        # высоты поменялись, поэтому заново собираем активные вершины
        self.queue = deque()
        self.buckets = [[] for i in range(n)]
        self.max_bucket = 0
        self.in_queue = [False] * n
        for v in range(n):
            if self.excess[v] > 0:
                self.add_active(v)

        self.relabels_since_global = 0
        return changed

    def smart_global_relabel(self):
        # Моя эвристика "умный будильник".
        # Смотрим, была ли польза от глобального пересчёта:
        # если высоты почти не поменялись - проснулись зря, следующий раз будим в 2 раза позже,
        # если поменялись у многих активных вершин - будим в 2 раза чаще.
        active_before = 0
        for v in range(self.n):
            if self.excess[v] > 0 and v != self.s and v != self.t and self.height[v] < self.n:
                active_before += 1
        changed = self.global_relabel()
        if changed * 2 < active_before:
            self.global_period = self.global_period * 2
        else:
            self.global_period = max(self.global_period // 2, self.n // 16 + 1)

    def discharge(self, v):
        # выталкиваем весь избыток из v (или поднимаем её, пока это не получится)
        while self.excess[v] > 0:
            if self.current[v] == len(self.adj[v]):
                self.relabel(v)
                if self.height[v] >= self.n:
                    # вершина больше не может дойти до стока, бросаем её
                    break
                continue
            e = self.adj[v][self.current[v]]
            if self.cap[e] > 0 and self.height[v] == self.height[self.to[e]] + 1:
                self.push(v, e)
            else:
                self.current[v] += 1

    def run(self):
        start = time.perf_counter()
        n = self.n
        self.height[self.s] = n
        self.count[0] = n - 1
        self.count[n] = 1

        # насыщаем все рёбра из истока
        for e in self.adj[self.s]:
            if self.cap[e] > 0:
                self.excess[self.s] += self.cap[e]
                self.push(self.s, e)

        if self.use_global:
            self.global_relabel()

        steps = 0
        while True:
            v = self.get_active()
            if v == -1:
                break
            self.discharge(v)
            # если в v ещё остался избыток (её подняли gap-ом и т.п.), add_active сам разберётся
            if self.excess[v] > 0:
                self.add_active(v)

            if self.use_global and self.relabels_since_global >= self.global_period:
                if self.use_smart_global:
                    self.smart_global_relabel()
                else:
                    self.global_relabel()

            steps += 1
            if steps % 1000 == 0 and time.perf_counter() - start > self.time_limit:
                raise TimeLimitError()

        # все активные вершины подняты до высоты n, значит поток в сток уже максимальный
        return self.excess[self.t]


# Варианты, которые сравниваю в замерах
CONFIGS = {
    "base":               dict(),
    "global":             dict(use_global=True),
    "gap":                dict(use_gap=True),
    "highest":            dict(use_highest=True),
    "global+gap":         dict(use_global=True, use_gap=True),
    "highest+global+gap": dict(use_highest=True, use_global=True, use_gap=True),
    "highest+smart+gap":  dict(use_highest=True, use_smart_global=True, use_gap=True),
}


def solve(n, edges, s, t, config_name, time_limit=60):
    # запускает один вариант и возвращает (поток, push, relabel, время в мс)
    algo = PushRelabel(n, edges, s, t, time_limit=time_limit, **CONFIGS[config_name])
    start = time.perf_counter()
    flow = algo.run()
    ms = (time.perf_counter() - start) * 1000
    return flow, algo.push_count, algo.relabel_count, ms


if __name__ == "__main__":
    import sys
    # пример: python push_relabel.py tests/ak/n1024.txt highest+global+gap
    path = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "highest+global+gap"
    n, edges, s, t = read_graph(path)
    flow, pushes, relabels, ms = solve(n, edges, s, t, name)
    print("flow =", flow, " push =", pushes, " relabel =", relabels, " time =", round(ms), "ms")
