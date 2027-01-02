"""Indexed and contiguous lookup workloads with separate deterministic oracles."""
from pathlib import Path
import struct,random,subprocess as sp
def wat(kind, end):
    hashloop=kind=='open'
    if kind=='pool':
        probe="""local.get $cursor i32.const 3 i32.shl i32.load offset=4
          local.get $key i32.eq br_if $exit
          local.get $cursor i32.const 3 i32.shl i32.load"""
    else:
        probe="""local.get $cursor i32.load local.tee $value
          local.get $key i32.eq br_if $exit
          """ + ("local.get $value i32.eqz br_if $exit\n          " if hashloop else "")+"""local.get $cursor i32.const 4 i32.add""" + (" i32.const 1023 i32.and" if hashloop else "")
    return f'''  (func (export "run") (param $count i32) (result i32)
    (local $sum i32) (local $cursor i32) (local $key i32)
    (local $value i32) (local $index i32)
    loop $batch
      local.get $count i32.const 1023 i32.and i32.const 3 i32.shl local.tee $index
      i32.load offset=8196 local.set $key
      local.get $index i32.load offset=8192 local.set $cursor
      block $exit
        loop $scan
          {probe}
          local.tee $cursor i32.const {end} i32.ne br_if $scan
        end
      end
      local.get $sum local.get $cursor i32.add local.set $sum
      local.get $count i32.const 1 i32.sub local.tee $count br_if $batch
    end
    local.get $sum)
'''
def data(addr,words):
    return '  (data (i32.const %d) "%s")\n'%(addr,''.join('\\%02x'%x for x in struct.pack('<%dI'%len(words),*words)))
def module(name,kind,end,mem,qs,extra=''):
    requests=[None]*1024
    for i,(root,key) in enumerate(qs):requests[-i%(len(requests))]=(root,key)
    assert all(requests)
    src='(module\n  (memory 1)\n'+wat(kind,end)+data(0,mem)+data(8192,[x for p in requests for x in p])+extra+')\n'
    Path(name+'.wat').write_text(src)
    sp.run(['wat2wasm',name+'.wat','-o',name+'.wasm'],check=True)
def sample(kind):
    mem=[0]*256
    if kind=='array':
        end=1024
        mem=[119+i for i in range(256)]
        qs=[(8*(i//16%4),mem[214+i//16%4]) for i in range(1024)]
    else:
        end=752
        for j in range(142):
            mem[(192+j)%256]=192+256*(j+1)
        qs=[(768,192+256*(128+i//16%4)) for i in range(1024)]
    module(kind,kind,end,mem,qs)
if __name__=='__main__':
    for k in ['array','open']:sample(k)
