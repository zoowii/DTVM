from pathlib import Path
import os,re,subprocess as sp,hashlib
from flat import wat
pool=Path('pool')
pool.mkdir(exist_ok=True)
names=[]
for kind in ['array','pool','open']:
 for i in range(40):
  end=(i%10)*4 if kind=='open' else (8+i%10)*4
  scan=wat(kind,end).replace('i32.const 1023 i32.and i32.const 3','i32.const '+str([127,255,511,1023][i//10])+' i32.and i32.const 3')
  if i%2:scan=scan.replace('local.get $sum local.get $cursor i32.add local.set $sum','local.get $sum local.get $cursor i32.add i32.const '+str(i)+' i32.add local.set $sum')
  n=kind+str(i);names.append(n)
  sp.run(['wat2wasm','-','-o',pool/(n+'.wasm')],input='(module (memory 2)'+scan+')',text=True,check=True)
Path('cases').write_text('\n'.join(names))
print('mir-inputs',len(names),len({(pool/(x+'.wasm')).read_bytes() for x in names}))
hashes={}
for label,exe in [('main','../upstream/build/probeMirStudy'),('head','../build/probeMirStudy')]:
 sp.run([exe],env=dict(os.environ,LABEL=label),check=True)
 syms={int(x.split()[0],16):' '.join(x.split()[2:]) for x in sp.check_output(['nm','-C',exe],text=True).splitlines() if re.match('^[0-9a-f]+ [Tt] ',x)}
 def norm(m):
  ptr=int(m[1])
  return 'target = '+syms[ptr] if ptr in syms else m[0]
 for mode in ['guarded','soft']:
  vals={}
  for name in names:
   dump=Path(label+name+'.'+mode).read_text()
   assert dump
   vals[name]=hashlib.sha256(re.sub(r'target = const.i64 (\d+)',norm,dump).encode()).hexdigest()
  print('MIR',label,mode,len(vals),len(set(vals.values())),hashlib.sha256(str(vals).encode()).hexdigest())
  if mode in hashes:
   changed=[k for k in names if hashes[mode][k]!=vals[k]]
   print('DIFF',mode,len(changed),changed[:10]);assert not changed
  hashes[mode]=vals
