from rare import *
from exits import build_exit
from statistics import median
import traceback,re
def measure(tag,panel,n):
 txt,buf,ref,cost=panel
 file=tag+'.wasm'
 sp.run(['wat2wasm','-','-o',file],input=txt,text=True,check=True)
 if tag=='cloud0': Path('probeopen.wasm').write_bytes(Path(file).read_bytes())
 print("fixture",tag,ref,cost[:8],flush=True)
 rows=[]
 for phase in range(2):
  paths=['a','b'][::1-2*phase]
  for name,p in zip(['main','candidate'],paths):
   Path(p).write_bytes(Path(name).read_bytes());Path(p).chmod(0o755)
  for i in range(-1,30):
   row={}
   offset=(i+phase)%3
   for k in ([0,1,2]*2)[offset:offset+3][::1-2*(i%2)]:
    row[k]=trial((paths+['original'])[k],'open',file,n,buf,ref)
   if i>=0:rows.append([row[0],row[1],row[2]])
 print("PAIR",tag,json.dumps(rows),flush=True)
 ext={}
 for a in ['native','wt51','wmcl','llvm']:
  try:
   arg='no128' if tag.startswith('absent') or tag in ['second','hit','empty','third','random'] else a
   if a!='native':arg=a
   ext[a]=[trial(arg,'open',file,n,buf,ref) for _ in range(5)]
  except Exception as e:print('REFERR',tag,a,str(e)[:240])
 print("EXT",tag,json.dumps(ext),flush=True)
 if tag in ['cloud0','twitter0','absent']:
  fg=[]
  for i in range(30):
   row={}
   for a in ['main','candidate'][::1-2*(i%2)]:
    c=cmd(a,file,1);c.insert(1,'--enable-statistics')
    p=sp.run(c,capture_output=True,timeout=20)
    q=re.search(rb'JIT Lazy Compilation\(Fg\):\s+(\d+) times,.*?total ([0-9.]+)ms',p.stderr+p.stdout)
    if not q:
     print('STATERR',p.stderr[:300]);return
    row[a]=[int(q[1]),float(q[2])]
   fg.append(row)
  print('FG',tag,json.dumps(fg))
for k in ['absent','empty','hit','second','third','random']:
 try:measure(k,build_exit(k,128,3072),3072)
 except Exception:traceback.print_exc()
for name in ['cloud','twitter']:
 for i,(s,m,q) in enumerate(profiles(name+'raw')):
  for n in [1024,32]:
   try:measure(name+str(i)+('short' if n==32 else ''),build('open','exact','sparse',m,q,n,3 if name=='cloud' else 0),n)
   except Exception:traceback.print_exc()
