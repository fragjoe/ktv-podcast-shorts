"""Salin hook text (judul 2 baris) dari short 1 ke short lain, sepanjang hook-nya.
Pakai: python3 add_hook_titles.py <proyek> titles.json [--write]   titles.json: {"2":"BARIS 1\\nBARIS 2", ...}"""
import json,sys,copy,uuid,importlib.util,os
spec=importlib.util.spec_from_file_location('cc',os.path.expanduser('~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py'))
cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc)
P=cc.proj_path(sys.argv[1]); T=json.load(open(sys.argv[2])); W='--write' in sys.argv; US=1_000_000
copies=cc.draft_copies(P); ds=[json.load(open(f)) for f in copies]; assert all(x==ds[0] for x in ds),'salinan tidak identik'
d=ds[0]; mi=cc.mat_index(d); nid=lambda:str(uuid.uuid4()).upper(); path=lambda s:mi[s['material_id']][1].get('path','')
main=[t for t in d['tracks'] if t['type']=='video'][0]
segs=sorted(main['segments'],key=lambda s:s['target_timerange']['start']); shorts=[]
for s in segs:
    if shorts and path(shorts[-1][-1])==path(s): shorts[-1].append(s)
    else: shorts.append([s])
s1=shorts[0][0]['target_timerange']
tt=[(t,s) for t in d['tracks'] if t['type']=='text' for s in t['segments']
    if '\n' in json.loads(mi[s['material_id']][1]['content'])['text'] and abs(s['target_timerange']['start']-s1['start'])<50000]
assert len(tt)==1,f'hook text contoh di short 1: {len(tt)}'; TR,TS=tt[0]
TM=mi[TS['material_id']][1]; Wf=cc.font_width_fn(TM['font_path'])
ref_w=max(Wf(x) for x in json.loads(TM['content'])['text'].split('\n'))
lim=17.389*11/TM['font_size']   # batas 1 baris (kalibrasi caption 11pt) diskalakan ke ukuran judul
print(f"contoh: {json.loads(TM['content'])['text']!r} | baris terlebar contoh {ref_w:.2f}, batas {lim:.2f}")
for k,txt in sorted(T.items(),key=lambda x:int(x[0])):
    g=shorts[int(k)-1]; h=g[0]['target_timerange']
    if len(g)<2: print(f'short {k}: belum ada hook, dilewati'); continue
    if any(abs(s['target_timerange']['start']-h['start'])<50000 for s in TR['segments']): print(f'short {k}: hook text sudah ada, dilewati'); continue
    lines=txt.split('\n'); assert len(lines)==2,f'short {k}: harus 2 baris'
    for l in lines: assert Wf(l)<=lim,f'short {k}: baris terlalu lebar {l!r} {Wf(l):.2f}'
    s=copy.deepcopy(TS); s['id']=nid()
    m=copy.deepcopy(TM); m['id']=nid(); c=json.loads(m['content']); c['text']=txt
    for st in c['styles']: st['range']=[0,len(txt.encode('utf-16-le'))//2]
    m['content']=json.dumps(c,ensure_ascii=False,separators=(',',':')); d['materials']['texts'].append(m); s['material_id']=m['id']
    refs=[]
    for r in TS['extra_material_refs']:
        kk,mm=mi[r]; m2=copy.deepcopy(mm); m2['id']=nid(); d['materials'][kk].append(m2); refs.append(m2['id'])
    s['extra_material_refs']=refs; s['target_timerange']={'start':h['start'],'duration':h['duration']}
    TR['segments'].append(s)
    print(f"short {k}: {txt.replace(chr(10),' / ')}  @ {h['start']/US:.2f}s {h['duration']/US:.2f}s  lebar {max(Wf(l) for l in lines):.2f}")
TR['segments'].sort(key=lambda s:s['target_timerange']['start'])
if W:
    assert not cc.capcut_running(),'CapCut jalan'
    out=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    for f in copies: open(f,'w').write(out)
    print('ditulis ke',len(copies),'salinan')
else: print('(dry-run)')
