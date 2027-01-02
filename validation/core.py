from rare import *
import re
args={'main':['./main','-m','multipass','--enable-multipass-lazy'],'candidate':['./candidate','-m','multipass','--enable-multipass-lazy'],'llvm':['./wasmer','run','--disable-cache','--llvm'],'wmcl':['./wasmer','run','--disable-cache','--cranelift'],'wt51':['./wasmtime','run','-C','cache=n','-C','compiler=cranelift'],'clang':['./nativecm']}
for i in range(4):
 for k in list(args)[::(-1)**i]:
  if i>=2 and k not in ['main','candidate']:continue
  try:
   t=cpu();p=sp.run(args[k]+([] if k=='clang' else ['cm.wasm']),text=True,capture_output=True,timeout=160)
   s=p.stdout
   valid='Correct operation validated' in s and not p.returncode
   print('CORE',k,i,valid,round(cpu()-t,1),re.findall(r'Iterations/Sec\s*:\s*([0-9.]+)',s),re.findall(r'crc.*?0x([0-9a-f]+)',s),flush=True)
   if not valid:print('COREERR',k,p.stderr[:240],s[-520:])
  except Exception as e:print("COREERR",str(e))
