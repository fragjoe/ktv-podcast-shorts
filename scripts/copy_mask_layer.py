"""Salin mask watermark + layer tambahan dari short #1 ke klip lain. Pakai: python3 copy_mask_layer.py <proyek> [--write]"""
import json,sys,copy,uuid,importlib.util,os
spec=importlib.util.spec_from_file_location('cc',os.path.expanduser('~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py'))
cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc)
P=cc.proj_path(sys.argv[1]); W='--write' in sys.argv
copies=cc.draft_copies(P); txts=[open(f).read() for f in copies]
assert all(json.loads(t)==json.loads(txts[0]) for t in txts),'salinan tidak identik'
d=json.loads(txts[0]); nid=lambda:str(uuid.uuid4()).upper()
loc={}
for k,v in d['materials'].items():
    if isinstance(v,list):
        for m in v:
            if isinstance(m,dict) and 'id' in m: loc[m['id']]=(k,m)
def dup_refs(s):
    s['extra_material_refs']=list(s['extra_material_refs'])
    for i,r in enumerate(s['extra_material_refs']):
        k,m=loc[r]; m2=copy.deepcopy(m); m2['id']=nid(); d['materials'][k].append(m2); s['extra_material_refs'][i]=m2['id']
vt=[t for t in d['tracks'] if t['type']=='video']
main=vt[0]['segments']
wm=[t for t in vt[1:] if any('watermark' in loc.get(s['material_id'],('',{}))[1].get('path','') for s in t['segments'])][0]
ref=[s for s in wm['segments'] if any(loc[r][0]=='common_mask' for r in s['extra_material_refs'])]
assert len(ref)==1,f'mask referensi: {len(ref)}'
ref=ref[0]; mi=[i for i,r in enumerate(ref['extra_material_refs']) if loc[r][0]=='common_mask'][0]
n=0
for s in wm['segments']:
    if s is ref or any(loc[r][0]=='common_mask' for r in s['extra_material_refs']): continue
    m2=copy.deepcopy(loc[ref['extra_material_refs'][mi]][1]); m2['id']=nid(); d['materials']['common_mask'].append(m2)
    s['extra_material_refs'].insert(mi,m2['id']); n+=1
print('mask watermark disalin ke',n,'segmen')
# layer tambahan: track video lain yang hanya punya segmen di klip 1
t0=main[0]['target_timerange']['start']
for t in vt[1:]:
    if t is wm: continue
    if len(t['segments'])!=1: print('lewati track',len(t['segments']),'segmen'); continue
    base=t['segments'][0]; off=base['target_timerange']['start']-t0
    print('layer:',loc[base['material_id']][1].get('path'))
    for c in main[1:]:
        s=copy.deepcopy(base); s['id']=nid()
        k,m=loc[base['material_id']]; m2=copy.deepcopy(m); m2['id']=nid(); d['materials'][k].append(m2); s['material_id']=m2['id']
        dup_refs(s)
        s['target_timerange']={'start':c['target_timerange']['start']+off,'duration':c['target_timerange']['duration']-off}
        if s.get('source_timerange'): s['source_timerange']={'start':base['source_timerange']['start'],'duration':s['target_timerange']['duration']}
        t['segments'].append(s); print(f"  +{s['target_timerange']['start']/1e6:.2f} dur {s['target_timerange']['duration']/1e6:.2f}")
if W:
    assert not cc.capcut_running(),'CapCut jalan'
    out=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    for f in copies: open(f,'w').write(out)
    print('ditulis ke',len(copies),'salinan')
else: print('(dry-run)')
