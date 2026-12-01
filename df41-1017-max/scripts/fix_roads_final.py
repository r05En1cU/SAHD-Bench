p=r'D:\SAHD-Bench\df41\scripts\roads_final2.py'
s=open(p,encoding='utf-8').read()
# steeper slope penalty
s=s.replace("step=dist*CPX*(1+35*min(grade,1.5)**2+5*min(gs,1.5)**2)","step=dist*CPX*(1+80*min(grade,1.5)**2+8*min(gs,1.5)**2)")
# replace portal targets and KDTree building with arterial endpoints
old="""    # endpoint kdtree for portals
    pts=[]
    for f in feats:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines: pts += [line[0],line[-1]]
    P=np.array(pts); tree=cKDTree(P)"""
new="""    # endpoint kdtree for portals; prefer arterial nodes
    pts=[]; allpts=[]
    for f in feats:
        g=f['geometry']; lines=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
        for line in lines:
            allpts += [line[0],line[-1]]
            if f['properties']['class'] in ('Interstate','US Highway','State Route','County Road'):
                pts += [line[0],line[-1]]
    P=np.array(pts); tree=cKDTree(P)
    AP=np.array(allpts); atree=cKDTree(AP)"""
s=s.replace(old,new)
s=s.replace("dict(name='San Andreas Freeway',route='I-5',klass='Interstate',lanes=4,ta=(9500,10000),tb=(14000,9000))",
            "dict(name='San Andreas Freeway',route='I-5',klass='Interstate',lanes=4,ta=(6000,11500),tb=(13000,7000))")
s=s.replace("dict(name='Las Venturas Highway',route='I-15',klass='Interstate',lanes=4,ta=(17000,6500),tb=(20000,11000))",
            "dict(name='Las Venturas Highway',route='I-15',klass='Interstate',lanes=4,ta=(16000,7000),tb=(20000,11000))")
s=s.replace("dict(name='Harry Gold Parkway',route='US-95',klass='US Highway',lanes=2,ta=(16500,15500),tb=(19500,15000))",
            "dict(name='Harry Gold Parkway',route='US-95',klass='US Highway',lanes=2,ta=(14000,16000),tb=(20000,14500))")
# portal selection fallback if arterial nearest too far
s=s.replace("i0=int(tree.query(ta)[1]); i1=int(tree.query(tb)[1])",
            "d0,i0=tree.query(ta); d1,i1=tree.query(tb)\n        if d0>3000: _,i0=atree.query(ta)\n        if d1>3000: _,i1=atree.query(tb)")
# use find directly from uf_components
s=s.replace("edges,find,Pall=uf_components(keep,60)","edges,find,Pall=uf_components(keep,60)")
s=s.replace("""    parent={}
    def find2(a):
        while a in parent and parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return parent.get(a,a)
    for a,b,w,i in edges:
        ra,rb=find2(a),find2(b)
        if ra!=rb: parent[rb]=ra
    comp_len=defaultdict(float); comp_feats=defaultdict(int)
    for a,b,w,i in edges:
        root=find2(a); comp_len[root]+=w/1000; comp_feats[root]+=1""",
"""    comp_len=defaultdict(float); comp_feats=defaultdict(int)
    for a,b,w,i in edges:
        root=find(a); comp_len[root]+=w/1000; comp_feats[root]+=1""")
open(p,'w',encoding='utf-8').write(s)
print('patched roads final')
