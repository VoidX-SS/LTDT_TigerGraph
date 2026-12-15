"""Directed unweighted graph reference. Python 3.10+, standard library only."""
import csv
from collections import Counter, deque
from pathlib import Path


def id_key(value):
    return (0, int(value)) if str(value).isdigit() else (1, str(value))


def load_graph(vertices, edges):
    with Path(vertices).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    labels = {r['pid']: int(r['department']) for r in rows}
    if len(labels) != len(rows):
        raise ValueError('Duplicate vertex ID')
    adj = {v: set() for v in labels}
    with Path(edges).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    edges = [(r['src'], r['dst']) for r in rows]
    if len(set(edges)) != len(edges):
        raise ValueError('Duplicate edges; preprocess first')
    for s, t in edges:
        if s not in adj or t not in adj:
            raise ValueError(f'Unknown endpoint {s}->{t}')
        adj[s].add(t)
    return labels, adj, edges


def bfs(adj, source, max_hops=None):
    if source not in adj:
        raise ValueError(f'Unknown source: {source}')
    if max_hops is not None and max_hops < 0:
        raise ValueError('max_hops must be >= 0')
    dist, parent = {source: 0}, {source: None}
    queue = deque([source])
    while queue:
        v = queue.popleft()
        if max_hops is not None and dist[v] >= max_hops:
            continue
        for w in sorted(adj[v], key=id_key):
            if w not in dist:
                dist[w], parent[w] = dist[v] + 1, v
                queue.append(w)
    return dist, parent


def reconstruct_path(parent, target):
    if target not in parent:
        return None
    path = []
    while target is not None:
        path.append(target)
        target = parent[target]
    return path[::-1]


def transpose(adj):
    rev = {v: set() for v in adj}
    for s, ns in adj.items():
        for t in ns:
            rev[t].add(s)
    return rev


def weak_components(adj):
    rev, remaining, groups = transpose(adj), set(adj), []
    while remaining:
        start = min(remaining, key=id_key)
        seen, queue = {start}, [start]
        remaining.remove(start)
        while queue:
            v = queue.pop()
            for w in adj[v] | rev[v]:
                if w in remaining:
                    remaining.remove(w)
                    seen.add(w)
                    queue.append(w)
        groups.append(sorted(seen, key=id_key))
    return sorted(groups, key=lambda x: (-len(x), id_key(x[0])))


def strong_components(adj):
    # Iterative Kosaraju: no recursion limit dependency on large graphs.
    seen, finish = set(), []
    for root in sorted(adj, key=id_key):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(sorted(adj[root], key=id_key)))]
        while stack:
            v, children = stack[-1]
            w = next(children, None)
            if w is None:
                finish.append(v)
                stack.pop()
            elif w not in seen:
                seen.add(w)
                stack.append((w, iter(sorted(adj[w], key=id_key))))
    rev, seen, groups = transpose(adj), set(), []
    for root in reversed(finish):
        if root in seen:
            continue
        seen.add(root)
        comp, queue = [], [root]
        while queue:
            v = queue.pop()
            comp.append(v)
            for w in rev[v]:
                if w not in seen:
                    seen.add(w)
                    queue.append(w)
        groups.append(sorted(comp, key=id_key))
    return sorted(groups, key=lambda x: (-len(x), id_key(x[0])))


def analyze(labels, adj, edges):
    n, m = len(adj), len(edges)
    incoming = Counter(t for _, t in edges)
    top = sorted(adj, key=lambda v: (-len(adj[v]), v))[:10]
    wcc, scc = weak_components(adj), strong_components(adj)
    nonloop = {(s, t) for s, t in edges if s != t}
    reciprocal_arcs = sum((t, s) in nonloop for s, t in nonloop)
    flows = Counter((labels[s], labels[t]) for s, t in edges)
    return {
        'vertices': n, 'logical_edges': m,
        'self_loops': sum(s == t for s, t in edges),
        'departments': len(set(labels.values())),
        'isolated_vertices': sorted([v for v in adj if not adj[v] and not incoming[v]], key=id_key),
        'sum_out_degree': sum(map(len, adj.values())),
        'sum_in_degree': sum(incoming.values()),
        'density_without_loops': len(nonloop) / (n * (n - 1)) if n > 1 else 0,
        'reciprocity_arc_fraction': reciprocal_arcs / len(nonloop) if nonloop else 0,
        'wcc_count': len(wcc), 'largest_wcc_size': len(wcc[0]) if wcc else 0,
        'scc_count': len(scc), 'largest_scc_size': len(scc[0]) if scc else 0,
        'wcc_sizes': [len(c) for c in wcc], 'scc_sizes': [len(c) for c in scc],
        'top_out_degree': [{'pid':v, 'out_degree':len(adj[v]), 'in_degree':incoming[v], 'department':labels[v]} for v in top],
        'department_flows': [{'source_department':s,'target_department':t,'contacts':c} for (s,t),c in sorted(flows.items())],
        'note': 'Edge = existence of at least one email, not email frequency. Reverse storage edges are excluded.'
    }
