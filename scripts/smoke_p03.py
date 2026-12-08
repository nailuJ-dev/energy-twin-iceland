"""Smoke-test real Rust+Python+SQLite server; creates local test study."""
import json,urllib.request,urllib.parse,os
base=os.environ.get('ENERGYTWIN_URL','http://127.0.0.1:8080')
p=urllib.parse.urlparse(base)
if p.scheme!='http' or p.hostname not in ('localhost','127.0.0.1','::1'):raise SystemExit('Localhost only')
def req(path,method='GET',data=None):
 raw=None if data is None else json.dumps(data).encode();r=urllib.request.Request(base+'/api/v1'+path,method=method,data=raw)
 if raw is not None:r.add_header('Content-Type','application/json')
 with urllib.request.urlopen(r,timeout=45) as response:return response.status,json.loads(response.read())
status,study=req('/studies','POST',{'name':'P03 smoke','currency':'ISK','timezone':'Atlantic/Reykjavik'});assert status==201
sid=study['id'];status,_=req(f'/studies/{sid}/sources','POST',{'name':'Heat','kind':'geothermal','min_mwth':2,'max_mwth':10,'variable_cost_per_mwhth':10});assert status==201
status,dataset=req(f'/studies/{sid}/datasets/synthetic','POST',{'name':'Reproducible synthetic','year':2025,'seed':7});assert status==201
path=f'/studies/{sid}/simulations';payload={'dataset_id':dataset['id'],'max_hours':24}
status,run=req(path,'POST',payload);assert status==201 and len(run['result']['hours'])==24
status,same=req(path,'POST',payload);assert status==200 and same['id']==run['id']
status,found=req(f'{path}/{run["id"]}');assert status==200 and found['engine_sha256']==run['engine_sha256']
print('PASS: real Rust HTTP + Python numerical + SQLite 24h run, persisted snapshot, idempotence')
