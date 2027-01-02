"""Sample guest code from child processes in this lab. Resolve executable-library addresses to ELF symbols."""
import os,subprocess as sp,hashlib,time,sys
from pathlib import Path
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
def snapshot(name,case):
 f=os.path.realpath(name)
 sym={}
 for l in sp.check_output(['nm','-an',f],text=True).splitlines():
  words=l.split()
  if len(words)==3 and words[1].lower() in ('t','w'):sym[int(words[0],16)]=words[2]
 with sp.Popen([f,'-m','multipass','--enable-multipass-lazy','--disable-multipass-multithread','-f','run',case+'.wasm','--args','800000000'],stdout=sp.DEVNULL,stderr=sp.DEVNULL) as p:
  while True:
   assert p.poll() is None
   stats=Path(f'/proc/{p.pid}/stat').read_text().split()
   if int(stats[13])+int(stats[14])>=os.sysconf('SC_CLK_TCK')//20:break
   time.sleep(.02)
  blobs=[]
  maps=Path(f'/proc/{p.pid}/maps').read_text().splitlines()
  image=min(int(x.split('-')[0],16) for x in maps if f in x)
  heap=next([int(t,16) for t in line.split()[0].split("-")] for line in maps if "[heap]" in line)
  with open(f'/proc/{p.pid}/mem','rb',buffering=0) as mem:
   for s in maps:
    x=s.split()
    if 'x' not in x[1] or 'r' not in x[1] or (len(x)>5 and 'memfd:' not in s):continue
    start,end=[int(i,16) for i in x[0].split('-')]
    mem.seek(start)
    data=mem.read(min(end-start,2**21)).rstrip(b'\0')
    if data:blobs.append((start,data))
  p.terminate();p.wait()
 records=[]
 print(case,name,flush=True)
 for i,(start,blob) in enumerate(blobs):
  clean=bytearray(blob)
  count=0
  ids={}
  for j in range(len(blob)-5):
   ptr=int.from_bytes(blob[j:j+8],'little')
   if ptr-image in sym:target=sym[ptr-image]
   elif heap[0]<=ptr<heap[1]:target=f"heap+{ptr-heap[0]}"
   else:
    target=next((f'map{idx}+{ptr-base}' for idx,(base,buf) in enumerate(blobs) if base<=ptr<base+len(buf)),None)
   if not target:continue
   if j in (45,152,880,888):print(i,j,hex(ptr-image) if ptr-image in sym else '-',target)
   ids[j]=target
   clean[j:j+8]=b'\0'*min(len(blob)-j,8)
   count+=1
  records.append((clean,ids))
  print('jit',i,len(blob),'prefix',blob.count(bytes.fromhex('66450fdfd7')),'pointers',count,'normalized',hashlib.sha256(clean).hexdigest())
 return records
for case in ['absent','probeopen']:
 for arm in sys.argv[1:]:
  s=snapshot(arm,case)
  blob=b''.join(t for t,_ in s)
  out=case+arm
  Path(out+'.bin').write_bytes(blob)
  asm=sp.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-Mintel','--insn-width=15',out+'.bin'],text=True)
  Path(out+'.asm').write_text(asm)
  print(case,arm,len(blob),asm.count('sbb '),asm.count('pcmpeqd'))
