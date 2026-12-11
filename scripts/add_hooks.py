"""Pasang hook (potongan dari short itu sendiri) di depan tiap short, seperti short #1:
hook -> transisi (marker di titik potong) + SFX -> short utama. Caption hook ke track teks hook.
Pakai: python3 add_hooks.py <proyek> hooks.json [--write]   hooks.json: {"2":[15.4,21.8], ...} detik relatif awal short."""
import json,sys,copy,uuid,importlib.util,os
spec=importlib.util.spec_from_file_location('cc',os.path.expanduser('~/.claude/skills/caption-podcast-capcut/scripts/capcut_caption.py'))
cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc)
P=cc.proj_path(sys.argv[1]); H=json.load(open(sys.argv[2])); W='--write' in sys.argv
copies=cc.draft_copies(P); ds=[json.load(open(f)) for f in copies]; assert all(x==ds[0] for x in ds),'salinan tidak identik'
d=ds[0]; nid=lambda:str(uuid.uuid4()).upper(); US=1_000_000
loc={}
for k,v in d['materials'].items():
    if isinstance(v,list):
        for m in v:
            if isinstance(m,dict) and 'id' in m: loc[m['id']]=(k,m)
def clone(seg):
    s=copy.deepcopy(seg); s['id']=nid()
    k,m=loc[seg['material_id']]; m2=copy.deepcopy(m); m2['id']=nid(); d['materials'][k].append(m2); s['material_id']=m2['id']; loc[m2['id']]=(k,m2)
    refs=[]
    for r in seg.get('extra_material_refs',[]):
        k,m=loc[r]; m2=copy.deepcopy(m); m2['id']=nid(); d['materials'][k].append(m2); refs.append(m2['id']); loc[m2['id']]=(k,m2)
    s['extra_material_refs']=refs
    for kf in s.get('common_keyframes') or []:
        kf['id']=nid()
        for x in kf['keyframe_list']: x['id']=nid()
    return s
path=lambda s:loc[s['material_id']][1].get('path','')
vt=[t for t in d['tracks'] if t['type']=='video']; main=vt[0]
segs=sorted(main['segments'],key=lambda s:s['target_timerange']['start'])
# kelompokkan segmen berurutan dengan file sama = satu short
shorts=[]
for s in segs:
    if shorts and path(shorts[-1][-1])==path(s): shorts[-1].append(s)
    else: shorts.append([s])
# contoh dari short #1: segmen transisi (.mov dengan time_marks) dan audio SFX di sekitar titik potong hook
cut1=shorts[0][0]['target_timerange']['start']+shorts[0][0]['target_timerange']['duration']
trans=[(t,s) for t in vt[1:] for s in t['segments'] if any(loc[r][0]=='time_marks' for r in s['extra_material_refs'])
       and abs(s['target_timerange']['start']-cut1)<1.5*US]
assert len(trans)==1,f'transisi contoh di short 1: {len(trans)}'; TT,TS=trans[0]
aud=[(t,s) for t in d['tracks'] if t['type']=='audio' for s in t['segments'] if abs(s['target_timerange']['start']-cut1)<1.5*US]
assert len(aud)==1,f'SFX contoh: {len(aud)}'; AT,AS=aud[0]
toff=TS['target_timerange']['start']-cut1; aoff=AS['target_timerange']['start']-cut1
print(f'contoh short 1: potong {cut1/US:.2f}s, transisi {toff/US:+.3f}s, SFX {aoff/US:+.3f}s')
txt=[t for t in d['tracks'] if t['type']=='text']; HT=min(txt,key=lambda t:len(t['segments'])); CT=max(txt,key=lambda t:len(t['segments']))
total=0
for k in sorted(map(int,H),reverse=True):
    grp=shorts[k-1]
    if len(grp)>1: print(f'short {k}: sudah punya {len(grp)} segmen (hook?), dilewati'); continue
    S=grp[0]; t0=S['target_timerange']['start']; s0=S['source_timerange']['start']
    a,b=[int(round(x*US)) for x in H[str(k)]]; L=b-a
    # caption di rentang hook (sebelum digeser)
    hc=[]
    for c in CT['segments']:
        cs=c['target_timerange']['start']; ce=cs+c['target_timerange']['duration']
        if cs>=t0+a-50000 and cs<t0+b-100000:
            n=clone(c); st=max(cs,t0+a); en=min(ce,t0+b)
            n['target_timerange']={'start':t0+(st-(t0+a)),'duration':en-st}; hc.append(n)
    # geser semua yang mulai di/sesudah awal short
    for t in d['tracks']:
        for s in t['segments']:
            if s['target_timerange']['start']>=t0-1000: s['target_timerange']['start']+=L
    hv=clone(S); hv['target_timerange']={'start':t0,'duration':L}; hv['source_timerange']={'start':s0+a,'duration':L}
    main['segments'].append(hv); HT['segments'].extend(hc)
    cut=t0+L
    ts=clone(TS); ts['target_timerange']=dict(TS['target_timerange'],start=cut+toff); TT['segments'].append(ts)
    au=clone(AS); au['target_timerange']=dict(AS['target_timerange'],start=cut+aoff); AT['segments'].append(au)
    total+=L
    print(f'short {k}: hook {a/US:.2f}-{b/US:.2f}s ({L/US:.2f}s, {len(hc)} caption) di {t0/US:.2f}s, potong {cut/US:.2f}s')
for t in d['tracks']: t['segments'].sort(key=lambda s:s['target_timerange']['start'])
d['duration']+=total
for t in d['tracks']:
    if t['type']=='text': continue
    ss=t['segments']
    for x,y in zip(ss,ss[1:]):
        assert x['target_timerange']['start']+x['target_timerange']['duration']<=y['target_timerange']['start']+1000,f"tumpang tindih di track {t['type']} {y['target_timerange']['start']/US:.2f}"
print(f'durasi timeline +{total/US:.2f}s -> {d["duration"]/US:.2f}s')
if W:
    assert not cc.capcut_running(),'CapCut jalan'
    out=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    for f in copies: open(f,'w').write(out)
    print('ditulis ke',len(copies),'salinan')
else: print('(dry-run)')
