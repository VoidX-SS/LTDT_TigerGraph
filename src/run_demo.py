import argparse
import json
from pathlib import Path
from graph_core import analyze, bfs, load_graph, reconstruct_path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description='Generate the Python reference analysis.')
    parser.add_argument('--dataset', choices=('sample', 'real'), default='sample')
    parser.add_argument('--source', default='0')
    parser.add_argument('--target', default='4')
    parser.add_argument('--hops', type=int, default=3)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    labels, adj, edges = load_graph(
        ROOT / f'data/{args.dataset}_vertices.csv',
        ROOT / f'data/{args.dataset}_edges.csv',
    )
    dist, parent = bfs(adj, args.source, args.hops)
    report = analyze(labels, adj, edges)
    report['execution_engine'] = 'Python standard library reference'
    report['query'] = {
        'source': args.source,
        'max_hops': args.hops,
        'result_vertices': len(dist),
        'distances': dist,
        'target': args.target,
        'path_within_limit': reconstruct_path(parent, args.target),
    }
    out = args.out or ROOT / f'results/{args.dataset}_analysis.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{out.name}: {len(adj)} vertices, {len(edges)} edges, {len(dist)} reachable')


if __name__=='__main__': main()
