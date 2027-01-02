from pathlib import Path
from flat import wat,data
from probe import cpu,cmd
import os,subprocess as sp,sys,struct,json
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
def profiles(name):
    seq=list(map(int,Path(name+'.ids').read_text().split()))
    starts=list(range(8192,len(seq)-8192+1,8192))
    for s in [starts[0],starts[len(starts)//2],starts[-1]]:
        vals={}
        for i in range(s-1,-1,-1):
            vals[seq[i]]=None
            if len(vals)==256:break
        assert len(vals)==256
        yield s,list(vals),seq[s:s+8192]
def build(kind,mode,pattern,members,requests,reps,shift):
    ring=kind=='open'
    batch=[]; costs=[]; results=[]
    for b in range(8):
        deep=pattern=='dense' or (pattern=='mixed' and (b//2)%2==0)
        mem=[0]*256
        if mode=='exact':
            rot=0
            def home(k):return (((k>>shift)-rot)&255) if ring else (0 if deep else 248)
            for ix,k in enumerate(reversed(members[:244 if deep else (64 if ring else 8)])):
                if ring:
                    p=home(k)
                    while mem[p]:p=(p+1)%256
                    mem[p]=k
                else:mem[home(k)+ix]=k
            if ring:
                rot=mem.index(0)
                mem=mem[rot:]+mem[:rot]
        else:
            mem[1:249]=[1]*248
            def home(k):return (1 if deep else 244)+(k>>shift)%(215 if deep else 5)
        q=[];cost=total=0
        for x in requests[1024*b:1024*(b+1)]:
            p=home(x);k=x if mode=='exact' else 2+((x>>shift)>>8)
            q.append((4*p,k))
            v=mem[p:]
            idx=min(v.index(k) if k in v else len(v),v.index(0) if ring and 0 in v else len(v))
            end=idx==len(v)
            if mode=="exact":assert (k in mem)==(not end and v[idx]==k)
            cost+=idx+int(not end)
            total+=4*((p+idx)%(256 if ring else 257))+v[idx-1 if end else idx]
        batch.extend(mem+[i for pair in [q[0]]+q[:0:-1] for i in pair])
        costs.append(cost);results.append(total)
    ref=0
    for val in results*reps:ref=(33*ref+val)&0xffffffff
    body=wat(kind,0 if ring else 1024).replace('(export "run")','$lookup').replace('local.get $sum local.get $cursor i32.add local.set $sum','local.get $sum local.get $cursor i32.add local.get $value i32.add local.set $sum')
    text='(module (memory 2)\n'+body+data(16384,batch)+'''
(func (export "run") (param $r i32) (result i32) (local $i i32) (local $h i32)
loop $repeat
  i32.const 16384 local.set $i
  loop $block
    i32.const 0 local.get $i i32.const 1024 memory.copy
    i32.const 8192 local.get $i i32.const 1024 i32.add i32.const 8192 memory.copy
    local.get $h i32.const 33 i32.mul i32.const 1024 call $lookup i32.add local.set $h
    local.get $i i32.const 9216 i32.add local.tee $i i32.const 90112 i32.ne br_if $block
  end
  local.get $r i32.const 1 i32.sub local.tee $r br_if $repeat
end local.get $h))'''
    return text,struct.pack('<18432I',*batch),ref,costs
def trial(a,kind,f,r,buf,ref):
    args=cmd(a,f,r)
    if a=='native':args=['./na' if kind=='array' else './no',str(r)]
    if a.startswith(("na6","na2","no6","no2","no128")):args=["./"+a,str(r)];a="native"
    if a=='wmcl':args=['--cranelift' if x=='--llvm' else x for x in cmd('llvm',f,r)]
    if a=='wt51':args=['./wasmtime','run','-C','cache=n','-C','compiler=cranelift','--invoke','run',f,str(r)]
    t=cpu()
    out=sp.run(args,input=buf if a=='native' else None,timeout=30,capture_output=True)
    ms=cpu()-t
    assert out.returncode==0 and int(out.stdout.split(b':')[0],0)&0xffffffff==ref,(out.stdout,out.stderr[:300],a,kind,ref)
    return round(ms,4)
if __name__=='__main__':
    num=int(sys.argv[1]);arms=sys.argv[2:]
    for name in ('cloudraw','twitterraw'):
      for start,members,requests in profiles(name):
       for kind in ('open',):
        for mode in ('exact',):
         for pattern in ('sparse',):
            reps=int(os.getenv('REPS','32'))
            txt,buf,ref,costs=build(kind,mode,pattern,members,requests,reps,3 if name=='cloudraw' else 0)
            f=os.getenv('SLOT','probe')+kind+'.wasm'
            sp.run(['wat2wasm','-','-o',f],input=txt,text=True,check=True)
            rows=[]
            for i in range(num):
                n=(i+start//8192)%len(arms)
                rows.append({a:trial(a,kind,f,reps,buf,ref) for a in arms[n:]+arms[:n]})
            print(json.dumps([name,start,kind,mode,pattern,reps,ref,costs,rows]),flush=True)
