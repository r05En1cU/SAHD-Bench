p=r'D:\SAHD-Bench\df41\scripts\finalize_stage1.py'
s=open(p,encoding='utf-8').read()
# validate signature and use lists
s=s.replace("def validate(z,water,acc,target,filled,terminal,terr,hyd,stems,coast,cliffs,bay):",
            "def validate(z,water,acc,target,filled,terminal,terr,hyd_feats,stems,coast,cliffs,bay):")
s=s.replace("'total_reaches':sum(1 for f in hyd if f['properties'].get('layer')=='river'),",
            "'total_reaches':sum(1 for f in hyd_feats if f['properties'].get('layer')=='river'),")
s=s.replace("lakes=[f['properties'] for f in hyd if f['properties'].get('layer')=='lake']",
            "lakes=[f['properties'] for f in hyd_feats if f['properties'].get('layer')=='lake']")
s=s.replace("checks=validate(z,water,acc,target,filled,terminal,terr,hyd,stems,coast,cliffs,bay)",
            "checks=validate(z,water,acc,target,filled,terminal,terr,hyd_feats,stems,coast,cliffs,bay)")
# delta: use convex hull of water in zone if intersection empty
old="""        p=unary_union(polys).buffer(80).simplify(30)
        # clip to zone
        p=p.intersection(box(E0+3000,N0+15800,E0+15000,N0+21400))"""
new="""        p=unary_union(polys).buffer(80)
        zbox=box(E0+3000,N0+15800,E0+15000,N0+21400)
        p=p.intersection(zbox)
        if p.is_empty:
            p=unary_union(polys).convex_hull.intersection(zbox)
        p=p.simplify(30)"""
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched finalize')
