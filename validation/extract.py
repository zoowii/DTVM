from pathlib import Path
import hashlib,json,csv,os
src=Path(os.getenv('TRACE_SOURCE','.'))
for name,a in json.load(open('trace_source.json')).items():
 p=src/a['filename']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==a['source_sha256']
 c=4 if name=='cloud' else 1
 it=csv.reader(p.open());next(it)
 seen={};used=set();collisions=0
 dst=Path(name+'raw.ids')
 with dst.open('x') as out:
  for r in it:
   v=int(r[c])
   if v not in seen:
    k=(v^(v>>32))&0xffffffff
    if k in used:
     collisions+=1
     while k in used:k=(k+1)&0xffffffff
    seen[v]=k;used.add(k)
   print(seen[v],file=out)
 print(name,len(seen),collisions)
 assert hashlib.sha256(dst.read_bytes()).hexdigest()==a['output_sha256']
