from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, hashlib
paths=[p for d in ['wapm','polybenchc'] for p in Path('benchmarks/paper/benchmarks',d).rglob('*') if p.is_file() and p.suffix in ('.png','.wasm')]
def fill(p):
 ptr=p.read_bytes()
 if not ptr.startswith(b'version https://git-lfs.github.com/spec/v1'):return
 sha=ptr.split(b'sha256:')[1].split()[0].decode()
 for owner,ref in [('DTVMStack','a9945325ab935372a0239dc3e9fed20db43dcbb1'),('zoowii','25dfc06d3fac0ce03638e67532829dd801fd9319')]:
  data=subprocess.run(['curl','--max-time','90','--retry','1','-fsSL',f'https://media.githubusercontent.com/media/{owner}/DTVM/{ref}/{p}'],capture_output=True)
  if data.returncode==0 and hashlib.sha256(data.stdout).hexdigest()==sha:
   p.write_bytes(data.stdout);return
 raise ValueError(str(p))
with ThreadPoolExecutor(4) as e:list(e.map(fill,paths))
assert all(p.read_bytes()[:4]==bytes([0,97,115,109]) for p in paths if p.suffix=='.wasm')
print('verified LFS',len(paths))
