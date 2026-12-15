"""Compare a saved Savanna Q3 or Q4 JSON response with the repository CSVs."""
import argparse
import json
from collections import Counter
from pathlib import Path

from graph_core import bfs, load_graph
from tg_client import extract_distances, result_items

ROOT = Path(__file__).resolve().parents[1]


def extract_flow_matrix(fields):
    if 'dept_flow_matrix' in fields:
        rows = fields['dept_flow_matrix']
        pairs = {
            (int(row['src_dept']), int(row['dst_dept'])): int(row['edge_count'])
            for row in rows
        }
        if len(pairs) != len(rows):
            raise ValueError('Q4 matrix contains repeated department pairs.')
        return pairs
    # Older Savanna query exports the same matrix as nested maps.
    return {
        (int(src), int(dst)): int(count)
        for src, row in fields['flows'].items()
        for dst, count in row.items()
    }


def check_flows(payload, labels, edges):
    actual = {}
    for item in result_items(payload):
        actual.update(item)
    expected = Counter((labels[src], labels[dst]) for src, dst in edges)
    pairs = extract_flow_matrix(actual)
    if pairs != expected:
        raise ValueError('Q4 matrix differs from the CSV edges.')

    for i, key in enumerate(('dept_out_degree', 'dept_in_degree')):
        if key not in actual and 'dept_flow_matrix' not in actual:
            continue
        expected_degree = Counter()
        for pair, count in expected.items():
            expected_degree[pair[i]] += count
        reported = {int(dept): int(count) for dept, count in actual[key].items()}
        if not reported.keys() <= set(labels.values()) or reported != {
            dept: expected_degree[dept] for dept in reported.keys() | expected_degree.keys()
        }:
            raise ValueError(f'Q4 differs on {key}.')

    intra = sum(count for (src, dst), count in expected.items() if src == dst)
    inter = len(edges) - intra
    if 'dept_flow_matrix' in actual and (
        int(actual['intra_dept_edges']), int(actual['inter_dept_edges'])
    ) != (intra, inter):
        raise ValueError('Q4 intra/inter totals differ from the CSV edges.')
    return f'{len(pairs)} nonzero cells, {intra} intra-department, {inter} inter-department'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', choices=('q3', 'q4'))
    parser.add_argument('dataset', choices=('sample', 'real'))
    parser.add_argument('file', type=Path)
    parser.add_argument('--source', default='0')
    parser.add_argument('--hops', type=int, default=3)
    args = parser.parse_args()
    labels, adj, edges = load_graph(
        ROOT / f'data/{args.dataset}_vertices.csv', ROOT / f'data/{args.dataset}_edges.csv'
    )
    payload = json.loads(args.file.read_text(encoding='utf-8-sig'))
    if args.query == 'q4':
        message = check_flows(payload, labels, edges)
    else:
        actual = extract_distances(payload)
        expected, _ = bfs(adj, args.source, args.hops)
        if actual != expected:
            raise ValueError(f'Q3 distance map differs for source {args.source}, k={args.hops}.')
        message = f'{len(actual)} vertices, source={args.source}, k={args.hops}'
    print(f'{args.query.upper()} matches CSV: {message}')


if __name__ == '__main__':
    main()
