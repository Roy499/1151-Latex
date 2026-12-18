# -*- coding: utf-8 -*-
"""智慧校園導覽系統：路徑規劃核心與測試（示意路網，非實際測量資料）"""
import heapq, itertools, platform, random, statistics, time

# --- core begin ---
MODES = {"一般": (1, 10), "無障礙": (10, 1000)}   # (alpha, beta)

def cost(edge, mode):
    length, slope, stairs = edge
    alpha, beta = MODES[mode]
    return length * (1 + alpha * slope) + beta * stairs

def shortest(graph, start, goal, mode, closed=frozenset()):
    dist, prev, done = {start: 0}, {}, set()
    queue = [(0, start)]
    while queue:
        d, u = heapq.heappop(queue)
        if u in done:
            continue                      # 過期的佇列項目
        done.add(u)
        if u == goal:
            break
        for v, edge in graph[u].items():
            if frozenset((u, v)) in closed:
                continue                  # 封閉的路段
            nd = d + cost(edge, mode)
            if nd < dist.get(v, float("inf")):
                dist[v], prev[v] = nd, u
                heapq.heappush(queue, (nd, v))
    if goal not in done:
        return None                       # 無法到達
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return dist[goal], path[::-1]
# --- core end ---

NODES = dict(A="正門", B="行政大樓", C="圖書館", D="教學大樓",
             E="工學館", F="體育館", G="活動中心", H="宿舍")
EDGES = [  # 起點, 終點, 長度(m), 坡度, 階梯
    ("A","B",120,.03,0), ("A","C",180,.10,1), ("B","C", 90,.02,0), ("B","D",160,.06,0),
    ("C","D", 70,.12,1), ("C","E",140,.04,0), ("D","F",110,.05,1), ("D","G",200,.03,0),
    ("E","F",150,.05,0), ("E","H",210,.08,1), ("F","G", 80,.02,0), ("F","H",130,.09,0),
    ("G","H",170,.03,0)]

def build(edges):
    g = {}
    for u, v, *e in edges:
        g.setdefault(u, {})[v] = g.setdefault(v, {})[u] = tuple(e)
    return g

def stats(g, path):
    es = [g[u][v] for u, v in zip(path, path[1:])]
    return sum(e[0] for e in es), sum(e[2] for e in es)

def brute(g, s, t, mode, closed=frozenset()):
    """列舉所有簡單路徑，作為正確答案"""
    best = None
    def go(u, seen, c):
        nonlocal best
        if u == t:
            best = c if best is None else min(best, c); return
        for v, e in g[u].items():
            if v not in seen and frozenset((u, v)) not in closed:
                go(v, seen | {v}, c + cost(e, mode))
    go(s, {s}, 0)
    return best

if __name__ == "__main__":
    g = build(EDGES)
    for mode in MODES:
        for s, t in (("A","D"), ("A","F"), ("C","H")):
            c, p = shortest(g, s, t, mode)
            print(mode, s, t, "-".join(p), "len/stairs", stats(g, p), "cost", round(c, 1))
    pairs = list(itertools.combinations(NODES, 2))
    diff, st, ex = 0, {m: 0 for m in MODES}, []
    for s, t in pairs:
        r = {m: shortest(g, s, t, m)[1] for m in MODES}
        diff += r["一般"] != r["無障礙"]
        for m in MODES: st[m] += stats(g, r[m])[1] > 0
        a, b = stats(g, r["一般"])[0], stats(g, r["無障礙"])[0]
        if r["一般"] != r["無障礙"]: ex.append((s+t, a, b, round((b/a-1)*100, 1)))
    print("pairs", len(pairs), "different", diff, "routes with stairs", st, ex)
    print("mean extra % on changed", round(statistics.mean(x[3] for x in ex), 1), "total len", 
          {m: sum(stats(g, shortest(g, s, t, m)[1])[0] for s, t in pairs) for m in MODES})
    n = bad = unreachable = 0
    for closed in [frozenset()] + [frozenset({frozenset(e[:2])}) for e in EDGES]:
        for m in MODES:
            for s, t in pairs:
                a, b = shortest(g, s, t, m, closed), brute(g, s, t, m, closed)
                n += 1; unreachable += a is None
                bad += (a is None) != (b is None) or (a is not None and abs(a[0]-b) > 1e-9)
    print("brute-force checks", n, "mismatch", bad, "unreachable", unreachable)
    for m in MODES:
        c, p = shortest(g, "A", "F", m, frozenset({frozenset("BC")}))
        print("BC closed A-F", m, "-".join(p), stats(g, p))
    rnd = random.Random(413630996)
    print("Python", platform.python_version(), platform.system(), platform.release())
    for k in (10, 32, 100):
        E = []
        for i in range(k):
            for j in range(k):
                for di, dj in ((0, 1), (1, 0)):
                    if i+di < k and j+dj < k:
                        E.append(((i, j), (i+di, j+dj), rnd.uniform(20, 200), rnd.uniform(0, .12), int(rnd.random() < .15)))
        G = build(E); ts = []
        for _ in range(100):
            s, t = rnd.sample(sorted(G), 2)
            t0 = time.perf_counter(); shortest(G, s, t, "無障礙"); ts.append((time.perf_counter()-t0)*1000)
        ts.sort(); print(k*k, len(E), "median ms", round(statistics.median(ts), 2), "p95", round(ts[94], 2), "max", round(ts[-1], 2))
