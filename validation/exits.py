from flat import wat,data
import struct
def panel(pattern,burst,n,reps):
    # 193 distinct colliding keys, all hashing to slot one, no wraparound.
    mem=[0]+[1+256*j for j in range(1,194)]+[0]*62
    words=[]; answers=[]; costs=[]; cache={}
    for b in range(8192//n):
        if b%(1024//n)==0:
            words.extend(mem)
        hot=(b//burst)%2==1
        pairs=[]; total=cost=0
        for i in range(n):
            idx=n*b+i
            # Shallow misses vary in both key and start. A cheap first
            # request hides the migrating working set from head sampling.
            miss=(1<<30)+idx*256+200+idx%56
            if pattern=='cold' or not hot and pattern!='warm':
                key=miss
            elif pattern=='unique':
                key=(1<<30)+idx*256+1
            elif not i and pattern!='head':
                key=miss
            elif pattern=='alternate':
                key=mem[191+i%2]
            elif pattern=='interleave' and i%2==0:
                key=miss
            else:
                key=mem[192+(b//(2*burst))%2]
            start=key&255
            pairs.append((4*start,key))
            # Reference probes count each ordinary demanded word.
            if key not in cache:
                for j in range(start,256):
                    value=mem[j]
                    if value==key or value==0:break
                else:raise AssertionError('unexpected bound exit')
                cache[key]=(j+1-start,4*j+value)
            steps,result=cache[key]
            cost+=steps;total+=result
        words.extend(v for pair in reversed(pairs) for v in pair)
        costs.append(cost);answers.append(total)
    ref=0
    for x in answers*reps:ref=(33*ref+x)&0xffffffff
    body=wat('open',0).replace('(export "run")','$lookup').replace(
        'local.get $sum local.get $cursor i32.add local.set $sum',
        'local.get $sum local.get $cursor i32.add local.get $value i32.add local.set $sum')
    txt='(module (memory 2)\n'+body+data(16384,words)+f"""
(func (export "run") (param $r i32) (result i32) (local $i i32) (local $j i32) (local $h i32)
loop $repeat
  i32.const 16384 local.set $i
  loop $block
    i32.const 0 local.get $i i32.const 1024 memory.copy
    local.get $i i32.const 1024 i32.add local.set $j
    loop $mini
      i32.const 8200 local.get $j i32.const {8*n} memory.copy
      local.get $h i32.const 33 i32.mul i32.const {n} call $lookup i32.add local.set $h
      local.get $j i32.const {8*n} i32.add local.tee $j
      local.get $i i32.const 9216 i32.add i32.ne br_if $mini
    end
    local.get $j local.tee $i i32.const 90112 i32.ne br_if $block
  end
  local.get $r i32.const 1 i32.sub local.tee $r br_if $repeat
end local.get $h))"""
    return txt,struct.pack('<18432I',*words),ref,costs



import random
from pathlib import Path
def build_exit(pattern,n,reps):
    rng=random.Random(872)
    keys=[0]+[i+256 for i in range(1,128)]+[0]*128
    # 32 individual groups, 3 occupied words each then an empty slot.
    for p in range(4,129,4):keys[p]=0
    pairs=[];costs=[];answers=[];words=[]
    for idx in range(8192):
        p=1+4*rng.randrange(32)
        if pattern.startswith('mix'):
            outcome='hit' if rng.randrange(100)<int(pattern[3:]) else 'empty'
        elif pattern=='random':outcome=rng.choice(['hit','empty','second','third','absent'])
        else:outcome=pattern
        if outcome=='empty':p+=3
        k={'hit':keys[p],'empty':-1,'second':keys[p+1],'third':keys[p+2],'absent':-1}[outcome]
        if k<0:k=idx*256+p+65536
        q=p
        while keys[q]!=0 and keys[q]!=k:q+=1
        pairs.append((4*p,k,q-p+1,4*q+keys[q]))
    for start in range(0,len(pairs),n):
        if start%1024==0:words.extend(keys)
        group=pairs[start:start+n]
        for p,k,_,_ in reversed(group):words.extend([p,k])
        costs.append(sum(t[2] for t in group));answers.append(sum(t[3] for t in group))
    ref=0
    for x in answers*reps:ref=(33*ref+x)&0xffffffff
    txt=panel('cold',4,n,reps)[0]
    i=txt.index('  (data');j=txt.index('(func (export "run")',i)
    return txt[:i]+data(16384,words)+txt[j:],struct.pack('<18432I',*words),ref,costs
