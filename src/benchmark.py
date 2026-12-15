"""Benchmark bounded BFS in Python and SQLite against the same distance maps."""
import argparse
import csv
import hashlib
import json
import platform
import random
import sqlite3
import statistics
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from graph_core import bfs, load_graph

ROOT = Path(__file__).resolve().parents[1]
SQL = Path(__file__).with_name('bounded_distances.sql').read_text(encoding='utf-8')


def sql_connection(edges, indexed):
    conn = sqlite3.connect(':memory:')
    conn.execute('PRAGMA automatic_index = OFF')
    conn.execute('CREATE TABLE edges (src TEXT NOT NULL, dst TEXT NOT NULL)')
    conn.executemany('INSERT INTO edges VALUES (?, ?)', edges)
    if indexed:
        conn.execute('CREATE INDEX idx_src_dst ON edges(src, dst)')
    conn.commit()
    return conn


def sql_bfs(conn, source, hops):
    return dict(conn.execute(SQL, (source, hops)))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', choices=('sample', 'real'), default='real')
    parser.add_argument('--source', default='0')
    parser.add_argument('--hops', type=int, nargs='+', default=[1, 2, 3])
    parser.add_argument('--repeats', type=int, default=20)
    parser.add_argument('--warmup', type=int, default=3)
    parser.add_argument('--seed', type=int, default=20261215)
    parser.add_argument('--out', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    if min(args.hops) < 0 or args.repeats < 1 or args.warmup < 0:
        parser.error('Require nonnegative hops and warm-up count, and at least one repeat.')

    vertices_file = ROOT / f'data/{args.dataset}_vertices.csv'
    edges_file = ROOT / f'data/{args.dataset}_edges.csv'
    _, adj, edges = load_graph(vertices_file, edges_file)
    if args.source not in adj:
        parser.error(f'Unknown source: {args.source}')
    hops_list = list(dict.fromkeys(args.hops))
    print(f'Benchmarking {args.dataset}, PID {args.source}, k={hops_list}. '
          f'{args.warmup} warm-ups and {args.repeats} measured runs per engine and k.', flush=True)
    expected = {k: bfs(adj, args.source, k)[0] for k in hops_list}
    rows = []
    with closing(sql_connection(edges, True)) as indexed, closing(sql_connection(edges, False)) as scan:
        methods = {
            'python': lambda k: bfs(adj, args.source, k)[0],
            'sqlite_indexed': lambda k: sql_bfs(indexed, args.source, k),
            'sqlite_scan': lambda k: sql_bfs(scan, args.source, k),
        }
        plans = {
            name: list(conn.execute('EXPLAIN QUERY PLAN ' + SQL, (args.source, max(hops_list))))
            for name, conn in [('sqlite_indexed', indexed), ('sqlite_scan', scan)]
        }
        for name, method in methods.items():
            for k in hops_list:
                for _ in range(args.warmup):
                    if method(k) != expected[k]:
                        raise ValueError(f'Distance mismatch during warm-up: {name}, k={k}')

        tasks = [(name, k, run) for name in methods for k in hops_list for run in range(1, args.repeats + 1)]
        random.Random(args.seed).shuffle(tasks)
        for name, k, run in tasks:
            start = time.perf_counter_ns()
            actual = methods[name](k)
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            if actual != expected[k]:
                raise ValueError(f'Distance mismatch: {name}, k={k}, run={run}')
            rows.append({
                'dataset': args.dataset, 'engine': name, 'source': args.source, 'hops': k,
                'repeat': run, 'elapsed_ms': round(elapsed_ms, 6), 'result_vertices': len(actual),
            })

    summary = []
    for k in hops_list:
        for name in methods:
            samples = [row['elapsed_ms'] for row in rows if row['engine'] == name and row['hops'] == k]
            summary.append({
                'dataset': args.dataset, 'engine': name, 'source': args.source, 'hops': k,
                'runs': len(samples), 'result_vertices': len(expected[k]),
                'median_ms': round(statistics.median(samples), 6),
                'min_ms': min(samples), 'max_ms': max(samples),
            })
    metadata = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'platform': platform.platform(), 'processor': platform.processor(),
        'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version,
        'dataset': args.dataset, 'source': args.source, 'hops': hops_list,
        'warmup': args.warmup, 'repeats': args.repeats, 'seed': args.seed,
        'data_sha256': {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                        for file in (vertices_file, edges_file)},
        'query_plans': plans,
        'measurement_scope': 'Local wall time, preloaded data, including result materialization.',
    }
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / 'local_benchmark_raw.csv', rows)
    write_csv(args.out / 'local_benchmark_summary.csv', summary)
    (args.out / 'local_benchmark_environment.json').write_text(
        json.dumps(metadata, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{len(rows)} measured runs, all distance maps matched. Output: {args.out}')


if __name__ == '__main__':
    main()
