"""Flat probes with independent oracles. See NOTES.md."""
import os,sys,resource,random,time,statistics,json,subprocess as sp
from pathlib import Path
from flat import module

def fixture(kind,pattern,seed=809):
    rng=random.Random(seed)
    if kind=='array':
        end=1024
        mem=rng.sample(range(1,1<<29),256)
        mem[0:6]=[0,2**32-1,0,0x80000000,2**32-1,1]
        def request(i):
            start=(i%4)*3
            if pattern=='head': idx=start
            elif pattern=='second': idx=start+1
            elif pattern=='random': idx=rng.randrange(start,len(mem))
            else: idx=219+i%19
            key=0xeeeeeeee if pattern=='missing' else mem[idx]
            if pattern=='samekey':key=1
            if pattern=='zero':key=0
            if pattern=='mixed':start=rng.randrange(256);key=rng.choice(mem+[0xffffffff]*8)
            for j in range(start,256):
                if mem[j]==key:return (4*start,key),4*j,j+1-start
            return (4*start,key),end,256-start
    elif kind=='open':
        # One long collision cluster crossing zero. Build the table by insertion.
        end=752
        mem=[0]*256
        cluster=[192+(j%4)+256*(j+1) for j in range(142)]
        for key in cluster:
            j=key%256
            while mem[j]: j=(j+1)%256
            mem[j]=key
        def request(i):
            idx=i%4
            if pattern=='head':key=cluster[idx]
            elif pattern=='second':key=cluster[4] if idx==3 else cluster[0]
            elif pattern=='missing':key=(1<<31)+192+idx
            elif pattern=='random':key=rng.choice(cluster)
            elif pattern=='mixed':key=rng.choice(cluster) if rng.randrange(2) else rng.randrange(1,2**32)
            elif pattern=='zero':key=cluster[64]
            else:key=cluster[117+i%17]
            start=key%256
            for n in range(256):
                j=(start+n)%256
                if mem[j] in [0,key]:return (start*4,key),j*4,n+1
                if ((j+1)%256)*4==end:return (start*4,key),end,n+1
            raise ValueError('bad table')
    elif kind=='pool':
        end=0
        mem=[0]*1026
        ids=list(range(1,513));rng.shuffle(ids)
        keys=rng.sample(range(2,2**31),128)
        for b in range(4):
            for i in range(128):
                j=ids[b*128+i]
                mem[j*2:j*2+2]=[ids[b*128+i+1] if i<127 else 0,keys[i]]
        def request(i):
            b=i%4
            if pattern=='head':rank=0
            elif pattern=='second':rank=1
            elif pattern=='random':rank=rng.randrange(128)
            elif pattern=='mixed':rank=rng.randrange(160)
            elif pattern=='missing':rank=128
            else:rank=102+i%17
            if pattern=='samekey':rank=115
            return (ids[b*128],keys[rank] if rank<128 else 1),ids[b*128+rank] if rank<128 else 0,min(rank+1,128)
    else:raise ValueError(kind)
    burst=int(pattern[3:]) if pattern.startswith('run') else (1 if pattern in ('random','mixed','samekey','rotate') else 16)
    reqs=[request(i//burst) for i in range(1024)]
    return end,mem,reqs

def cmd(exe,f,n):
    if exe=='llvm':return [os.getenv('WM','./wasmer'),'run','--disable-cache','--llvm','--invoke','run',f,'--',str(n)]
    p,_,mode=exe.partition(':')
    return [str(Path(p).resolve()),'-m',{'sp':'singlepass','interp':'interpreter'}.get(mode,'multipass')]+([] if mode in ['eager','interp','sp'] else ['--enable-multipass-lazy'])+([] if mode in ['mt','interp','sp'] else ['--disable-multipass-multithread'])+(['--disable-wasm-memory-map'] if mode=='soft' else [])+['-f','run',f,'--args',str(n)]

def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return 1000*(r.ru_utime+r.ru_stime)

def bench(exe,f,n,ref):
    args=cmd(exe,f,n)
    t=cpu();w=time.monotonic()
    raw=sp.check_output(args,timeout=20,text=True)
    c=cpu()-t;elapsed=1000*(time.monotonic()-w)
    val=int(raw.split(':')[0],0)&0xffffffff
    if val!=ref:raise ValueError((args,ref,val,raw))
    return [c,elapsed]

def main():
    os.sched_setaffinity(0,{int(os.getenv('CPU','1'))})
    num=int(sys.argv[1]);arms=sys.argv[2:]
    assert arms
    for kind in os.getenv('KINDS','array,open,pool').split(','):
      for mode in os.getenv('PATTERNS','run16,run2,missing,random,head,rotate').split(','):
        end,mem,reqs=fixture(kind,mode,int(os.getenv('SEED','809')))
        name=kind+'_'+mode
        module(name,kind,end,mem,[r for r,_,_ in reqs])
        cost=sum(c for _,_,c in reqs)
        batches=min(4096,max(1,round(int(os.getenv('VISITS','52000000'))/cost)))
        n=1024*batches
        ref=(sum(v for _,v,_ in reqs)*batches)&0xffffffff
        rows=[]
        for j in range(num):
            row={}
            for arm in arms[j%len(arms):]+arms[:j%len(arms)]:row[arm]=bench(arm,name+'.wasm',n,ref)
            rows.append(row)
        print(json.dumps([dict(probes=cost,period=1024),name,[n],ref,rows]),flush=True)
if __name__=='__main__':main()
