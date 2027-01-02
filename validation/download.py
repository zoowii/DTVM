import subprocess,json
for a in json.load(open('trace_source.json')).values():
 subprocess.run(['curl','--retry','3','-fLsS',a['url'],'-o',a['filename']],check=True)
