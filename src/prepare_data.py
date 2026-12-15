import argparse
import csv
import gzip
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://snap.stanford.edu/data/'
EDGE_SOURCE = 'email-Eu-core.txt.gz'
LABEL_SOURCE = 'email-Eu-core-department-labels.txt.gz'
FILES = (EDGE_SOURCE, LABEL_SOURCE)
VERTICES_CSV = 'real_vertices.csv'
EDGES_CSV = 'real_edges.csv'
MANIFEST = 'data_manifest.json'


def id_key(value):
    return (0, int(value)) if value.isdigit() else (1, value)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, header, rows):
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def prepare(raw, output, keep_loops=False):
    raw, output = Path(raw), Path(output)
    with gzip.open(raw / LABEL_SOURCE, 'rt', encoding='utf-8') as file:
        label_rows = [line.split() for line in file if line.strip() and not line.startswith('#')]
    labels = {pid: int(department) for pid, department in label_rows}
    if len(labels) != len(label_rows):
        raise ValueError('Duplicate label IDs')

    with gzip.open(raw / EDGE_SOURCE, 'rt', encoding='utf-8') as file:
        rows = [tuple(line.split()) for line in file if line.strip() and not line.startswith('#')]
    if any(len(edge) != 2 for edge in rows):
        raise ValueError('Malformed edge row')
    endpoints = {pid for edge in rows for pid in edge}
    if not endpoints <= labels.keys():
        raise ValueError('Missing department label for an endpoint')

    unique = set(rows)
    edges = unique if keep_loops else {(src, dst) for src, dst in unique if src != dst}
    vertices = [(pid, labels[pid]) for pid in sorted(labels, key=id_key)]
    sorted_edges = sorted(edges, key=lambda edge: (id_key(edge[0]), id_key(edge[1])))

    manifest = {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'source_page': BASE + 'email-Eu-core.html',
        'dataset': 'SNAP email-Eu-core',
        'directed': True,
        'weighted': False,
        'keep_loops': keep_loops,
        'raw_edge_rows': len(rows),
        'duplicate_rows_removed': len(rows) - len(unique),
        'raw_unique_self_loops': sum(src == dst for src, dst in unique),
        'output_vertices': len(labels),
        'output_logical_edges': len(edges),
        'vertex_universe': 'all department-label rows, including vertices isolated after cleaning',
        'sources': [{'file': name, 'url': BASE + name, 'sha256': digest(raw / name)} for name in FILES],
    }
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary_dir:
        staged = Path(temporary_dir)
        write_csv(staged / VERTICES_CSV, ('pid', 'department'), vertices)
        write_csv(staged / EDGES_CSV, ('src', 'dst'), sorted_edges)
        manifest['outputs'] = {name: digest(staged / name) for name in (VERTICES_CSV, EDGES_CSV)}
        (staged / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        for name in (VERTICES_CSV, EDGES_CSV, MANIFEST):
            (staged / name).replace(output / name)
    return manifest


def main():
    parser = argparse.ArgumentParser(description='Prepare the SNAP email-Eu-core CSVs and their provenance manifest.')
    parser.add_argument('--download', action='store_true', help='Download missing source files')
    parser.add_argument('--raw', type=Path, default=ROOT / 'data' / 'raw')
    parser.add_argument('--out', type=Path, default=ROOT / 'data' / 'processed')
    parser.add_argument('--keep-loops', action='store_true')
    args = parser.parse_args()

    args.raw.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = args.raw / name
        if path.exists():
            continue
        if not args.download:
            parser.error(f'Missing {path}. Use --download or place the official .gz files there.')
        with TemporaryDirectory(dir=args.raw) as temporary_dir:
            staged = Path(temporary_dir) / name
            with urllib.request.urlopen(BASE + name, timeout=45) as response:
                staged.write_bytes(response.read())
            with gzip.open(staged, 'rb') as file:
                file.read()
            staged.replace(path)

    print(json.dumps(prepare(args.raw, args.out, args.keep_loops), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
