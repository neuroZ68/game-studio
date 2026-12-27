# glbclean.py in.glb out.glb MASK=hair,braid,lash,brow BLEND=cornea [CUT=0.35] : every other material becomes OPAQUE; hair cards get cut-out alpha, both sides
import json,struct,sys
i,o,*r=sys.argv[1:]; b=open(i,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); rest=b[20+n:]
dropped=set()
for m in j['meshes']:
    for p in m['primitives']:
        for k in [k for k in p['attributes'] if k.startswith('_')]: dropped.add(k); del p['attributes'][k]
print('private attributes removed (Blender cannot read them when they differ):',sorted(dropped))
R={x.split('=')[0]:x.split('=')[1].split(',') for x in r}; cut=float(R.pop('CUT',['.35'])[0])
for m in j['materials']:
    k=m.get('name','').lower(); t=next((a for a,w in R.items() if any(q in k for q in w)),'OPAQUE'); m.pop('alphaCutoff',None)
    if t=='OPAQUE': m.pop('alphaMode',None)
    else:
        m['alphaMode']=t; m['doubleSided']=True
        if t=='MASK': m['alphaCutoff']=cut
    print(k,t)
s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*(-len(s)%4); open(o,'wb').write(struct.pack('<III',0x46546c67,2,12+8+len(s)+len(rest))+struct.pack('<II',len(s),0x4E4F534A)+s+rest)
