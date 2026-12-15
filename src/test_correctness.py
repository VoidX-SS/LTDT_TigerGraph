import gzip
import json
import random
import tempfile
import unittest
from pathlib import Path
from graph_core import analyze,bfs,load_graph,strong_components,weak_components,reconstruct_path
from benchmark import sql_connection,sql_bfs
from prepare_data import prepare, FILES, VERTICES_CSV, EDGES_CSV
from tg_client import extract_distances

DATA = Path(__file__).resolve().parents[1] / 'data'


class Correctness(unittest.TestCase):
    def setUp(self):
        self.labels, self.adj, self.edges = load_graph(
            DATA / 'sample_vertices.csv', DATA / 'sample_edges.csv'
        )
    def test_hand_computed_bfs(self):
        d,p=bfs(self.adj,'0',3)
        self.assertEqual(d,{'0':0,'1':1,'2':1,'3':2,'4':3})
        self.assertEqual(reconstruct_path(p,'4'),['0','1','3','4'])
        self.assertIsNone(reconstruct_path(p,'7'))
    def test_zero_isolate_reverse_and_validation(self):
        self.assertEqual(bfs(self.adj,'7',10)[0],{'7':0})
        self.assertEqual(bfs(self.adj,'0',0)[0],{'0':0})
        self.assertNotIn('0',bfs(self.adj,'4')[0])
        with self.assertRaises(ValueError):bfs(self.adj,'missing')
        with self.assertRaises(ValueError):bfs(self.adj,'0',-1)
    def test_components_degree(self):
        self.assertEqual({frozenset(c) for c in strong_components(self.adj)},{frozenset(c) for c in [('1','3','4'),('5','6'),('0',),('2',),('7',)]})
        r=analyze(self.labels,self.adj,self.edges)
        self.assertEqual((r['wcc_count'],r['largest_wcc_size']),(2,7))
        self.assertEqual(r['sum_out_degree'],9)
        self.assertEqual(r['sum_in_degree'],9)
    def test_sql_matches_for_all_sample_sources(self):
        for index in [False,True]:
            c=sql_connection(self.edges,index)
            for s in self.adj:
                for h in range(6):self.assertEqual(sql_bfs(c,s,h),bfs(self.adj,s,h)[0])
            c.close()
    def test_random_graphs_against_floyd_warshall(self):
        rng=random.Random(77)
        for _ in range(15):
            vs=[str(i) for i in range(7)]
            adj={s:{t for t in vs if rng.random()<.19} for s in vs}
            d={(s,t):(0 if s==t else 1 if t in adj[s] else 999) for s in vs for t in vs}
            for k in vs:
                for s in vs:
                    for t in vs:d[s,t]=min(d[s,t],d[s,k]+d[k,t])
            c=sql_connection([(s,t) for s in adj for t in adj[s]],True)
            expected_scc={frozenset(t for t in vs if d[s,t]<999 and d[t,s]<999) for s in vs}
            self.assertEqual({frozenset(x) for x in strong_components(adj)},expected_scc)
            for s in vs:
                for h in [0,1,2,6]:
                    expected={t:d[s,t] for t in vs if d[s,t]<=h}
                    self.assertEqual(bfs(adj,s,h)[0],expected)
                    self.assertEqual(sql_bfs(c,s,h),expected)
            c.close()
    def test_preprocessing_duplicates_loops_and_isolates(self):
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'raw';raw.mkdir()
            with gzip.open(raw/FILES[0],'wt') as f:f.write('0 1\n0 1\n1 1\n')
            with gzip.open(raw/FILES[1],'wt') as f:f.write('0 0\n1 1\n2 1\n')
            m=prepare(raw,Path(td)/'clean')
            self.assertEqual((m['output_vertices'],m['output_logical_edges'],m['duplicate_rows_removed'],m['raw_unique_self_loops']),(3,1,1,1))
            _, adj, _ = load_graph(Path(td) / 'clean' / VERTICES_CSV, Path(td) / 'clean' / EDGES_CSV)
            self.assertIn('2', adj)
            m=prepare(raw,Path(td)/'loops',True);self.assertEqual(m['output_logical_edges'],2)
    def test_tigergraph_parser_contract_only(self):
        self.assertEqual(extract_distances({'error':False,'results':[{'distances':{'0':0,'4':3}}]}),{'0':0,'4':3})
        with self.assertRaises(ValueError):extract_distances({'error':True,'message':'example'})


if __name__=='__main__':unittest.main()
