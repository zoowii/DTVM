from rare import *
import hashlib
sys.path.insert(0,str(Path('../benchmarks/paper/harness').resolve()))
import run
cs={c['id']:c for c in run.load_cases(run.read_json(run.CATALOG_PATH))}
order=[k for k,c in cs.items() if c['suite'] in ('polybench','wapm')]
print('SUITES',len(order))
for name in reversed(order):
 try:
  case=cs[name]
  rows=[];ref=None
  for i in range(-1,6 if case["suite"]=="polybench" else 20):
   row={}
   for a in ['candidate','main'][::1-2*(i%2)]:
    c=run.dtvm_cmd(Path(a).resolve(),case,'lazy-G-MT',False)
    t=cpu();r=sp.run(c,cwd=run.case_cwd(case),input=case.get('stdin','').encode(),capture_output=True,timeout=90)
    row[a]=round(cpu()-t,5)
    assert r.returncode in run.expected_exits_for_case(case),(r.returncode,r.stderr[:120],r.stdout[:120])
    if ref is None:ref=r.stdout
    if name not in ('fortune','uuid') and case['suite']=='wapm':assert ref==r.stdout
    if case['suite']=='polybench' and r.stdout!=ref:
     try:float(r.stdout);float(ref)
     except ValueError:assert ref==r.stdout,(ref[:70],r.stdout[:70])
   if i>=0:rows.append([row['main'],row['candidate']])
  print('APP',name,json.dumps(rows),flush=True)
 except Exception as e:print('APPERR',name,str(e)[:240])
