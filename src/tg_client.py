"""Installed tg_bfs_dist via REST; URL copied from the actual engine's endpoint panel."""
import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime,timezone
from pathlib import Path
from graph_core import bfs,load_graph


def result_items(payload):
    if isinstance(payload, list):
        return payload
    if payload.get('error'):
        raise ValueError('TigerGraph returned an error: ' + str(payload.get('message', '')))
    return payload.get('results', [payload])


def extract_distances(payload):
    for item in result_items(payload):
        for key in ('distances','@@distances'):
            if key in item and isinstance(item[key],dict):
                return {str(k):int(v) for k,v in item[key].items()}
    raise ValueError('No distance map found. Check query name, PRINT alias and API response shape.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True)
    p.add_argument('--hops',type=int,default=3)
    p.add_argument('--vertices', type=Path, required=True)
    p.add_argument('--edges', type=Path, required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--warmup',type=int,default=3)
    p.add_argument('--repeats',type=int,default=15)
    a=p.parse_args()
    if a.hops<0 or a.repeats<1 or a.warmup<0:p.error('Invalid count')
    endpoint=os.environ.get('TG_BFS_URL','')
    if not endpoint:p.error('Set TG_BFS_URL to the full installed query URL from your instance. Never paste a token into source code.')
    parts=urllib.parse.urlsplit(endpoint)
    if parts.username or parts.password or parts.query or parts.fragment:p.error('Endpoint must not contain credentials, query parameters or a fragment')
    if parts.scheme!='https' and not (parts.scheme=='http' and parts.hostname in ('localhost','127.0.0.1')):p.error('Use HTTPS, or HTTP only on localhost')
    _, adj, _ = load_graph(a.vertices, a.edges)
    expected = bfs(adj, a.source, a.hops)[0]
    query=urllib.parse.urlencode({'source':a.source,'max_hops':a.hops})
    request=urllib.request.Request(endpoint+'?'+query)
    token=os.environ.get('TG_TOKEN','')
    if token:request.add_header('Authorization','Bearer '+token)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    rows=[]
    for i in range(a.warmup+a.repeats):
        start=time.perf_counter_ns()
        try:
            with opener.open(request,timeout=60) as response:
                payload=json.load(response)
        except urllib.error.HTTPError as e:
            raise SystemExit(f'HTTP {e.code}; check authentication and endpoint route. Response content omitted.')
        elapsed=(time.perf_counter_ns()-start)/1e6
        actual=extract_distances(payload)
        if actual!=expected:raise AssertionError({'source':a.source,'hops':a.hops,'expected':expected,'actual':actual})
        if i>=a.warmup:rows.append({'repeat':i-a.warmup,'elapsed_client_ms':elapsed,'correct':True,'vertices':len(actual)})
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'response_last.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    report={'utc':datetime.now(timezone.utc).isoformat(),'engine':'TigerGraph actual REST execution','source':a.source,'hops':a.hops,'warmup':a.warmup,'records':rows,'correct_all':True,'measurement_scope':'client end to end HTTP including network and JSON decoding; not server-only time','environment_note':'Record exact engine version, edition, CPU/RAM, region, endpoint route separately. No token is recorded.'}
    (a.out/'timings.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'runs':len(rows),'result_vertices':len(expected)},indent=2))


if __name__=='__main__':main()
