"""Beri jeda kosong N detik di antara short (magnet track utama dimatikan agar jeda tidak menutup).
Pakai: python3 add_gaps.py <proyek> [--sec 5] [--write]"""
import json,sys,importlib.util,os
spec=importlib.util.spec_from_file_location('cc',os.path.expanduser('~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py'))
cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc)
P=cc.proj_path(sys.argv[1]); W='--write' in sys.argv; US=1_000_000
sec=float(sys.argv[sys.argv.index('--sec')+1]) if '--sec' in sys.argv else 5.0
copies=cc.draft_copies(P); ds=[json.load(open(f)) for f in copies]; assert all(x==ds[0] for x in ds),'salinan tidak identik'
d=ds[0]; mi=cc.mat_index(d); path=lambda s:mi[s['material_id']][1].get('path','')
main=[t for t in d['tracks'] if t['type']=='video'][0]
segs=sorted(main['segments'],key=lambda s:s['target_timerange']['start']); shorts=[]
for s in segs:
    if shorts and path(shorts[-1][-1])==path(s): shorts[-1].append(s)
    else: shorts.append([s])
G=int(sec*US); n=0
for i in range(len(shorts)-1,0,-1):
    st=shorts[i][0]['target_timerange']['start']; pe=shorts[i-1][-1]['target_timerange']; pend=pe['start']+pe['duration']
    if st-pend>=G-1000: continue
    add=G-(st-pend)
    for t in d['tracks']:
        for s in t['segments']:
            if s['target_timerange']['start']>=st-1000: s['target_timerange']['start']+=add
    d['duration']+=add; n+=1
d.setdefault('config',{})['maintrack_adsorb']=False
for i,g in enumerate(shorts,1):
    a=g[0]['target_timerange']['start']; e=g[-1]['target_timerange']; print(f"short {i}: {a/US:8.2f} - {(e['start']+e['duration'])/US:8.2f}")
print(f'{n} jeda ditambahkan, durasi {d["duration"]/US:.2f}s, magnet track utama: mati')
if W:
    assert not cc.capcut_running(),'CapCut jalan'
    out=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    for f in copies: open(f,'w').write(out)
    print('ditulis ke',len(copies),'salinan')
else: print('(dry-run)')
