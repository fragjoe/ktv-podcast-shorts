"""Lepas hook (segmen pertama short bila short punya >1 segmen), caption hook, transisi + SFX-nya, lalu geser mundur.
Pakai: python3 remove_hooks.py <proyek> 6,8 [--write]"""
import json,sys,importlib.util,os
spec=importlib.util.spec_from_file_location('cc',os.path.expanduser('~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py'))
cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc)
P=cc.proj_path(sys.argv[1]); ks=[int(x) for x in sys.argv[2].split(',')]; W='--write' in sys.argv; US=1_000_000
copies=cc.draft_copies(P); ds=[json.load(open(f)) for f in copies]; assert all(x==ds[0] for x in ds),'salinan tidak identik'
d=ds[0]; mi=cc.mat_index(d); path=lambda s:mi[s['material_id']][1].get('path','')
main=[t for t in d['tracks'] if t['type']=='video'][0]
segs=sorted(main['segments'],key=lambda s:s['target_timerange']['start']); shorts=[]
for s in segs:
    if shorts and path(shorts[-1][-1])==path(s): shorts[-1].append(s)
    else: shorts.append([s])
txt=[t for t in d['tracks'] if t['type']=='text']; HT=min(txt,key=lambda t:len(t['segments']))
for k in sorted(ks,reverse=True):
    g=shorts[k-1]; assert len(g)==2,f'short {k} punya {len(g)} segmen'
    h=g[0]; t0=h['target_timerange']['start']; L=h['target_timerange']['duration']; cut=t0+L
    main['segments'].remove(h); n=0
    HT['segments']=[c for c in HT['segments'] if not (t0-1000<=c['target_timerange']['start']<cut) or (n:=n+1)<0]
    rm=0
    for t in d['tracks']:
        if t is main or t['type']=='text': continue
        keep=[]
        for s in t['segments']:
            st=s['target_timerange']['start']
            if (('Transisi' in path(s) or 'Keys Lock Door' in (mi[s['material_id']][1].get('name') or path(s)))
                and abs(st-cut)<1.5*US): rm+=1; continue
            keep.append(s)
        t['segments']=keep
    for t in d['tracks']:
        for s in t['segments']:
            if s['target_timerange']['start']>=cut-1.5*US and s['target_timerange']['start']>=t0: s['target_timerange']['start']-=L
    d['duration']-=L
    print(f'short {k}: hook {L/US:.2f}s dilepas, {n} caption hook, {rm} transisi/SFX')
if W:
    assert not cc.capcut_running(),'CapCut jalan'
    out=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    for f in copies: open(f,'w').write(out)
    print('ditulis')
else: print('(dry-run)')
