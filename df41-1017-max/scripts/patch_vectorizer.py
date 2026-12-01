p=r'D:\SAHD-Bench\df41\scripts\vectorize_hydro.py'
s=open(p,encoding='utf-8').read()
old="""    z=np.load(os.path.join(INTERIM,'dem_design.npy')).astype(np.float64)
    water=np.load(os.path.join(INTERIM,'water_design.npy')).astype(bool)
    filled=np.load(os.path.join(INTERIM,'filled.npy')).astype(np.float64)
    acc=np.load(os.path.join(INTERIM,'acc.npy'))
    target=np.load(os.path.join(INTERIM,'target.npy'))
    dirs=np.load(os.path.join(INTERIM,'dir.npy'))
    terminal=np.load(os.path.join(INTERIM,'terminal.npy'))
    return z,water,filled,acc,target,dirs,terminal"""
new="""    z=np.load(os.path.join(INTERIM,'terrain_smooth.npy')).astype(np.float64)
    water=np.load(os.path.join(INTERIM,'water_smooth.npy')).astype(bool)
    filled=np.load(os.path.join(INTERIM,'filled_smooth.npy')).astype(np.float64)
    acc=np.load(os.path.join(INTERIM,'acc_smooth.npy'))
    target=np.load(os.path.join(INTERIM,'target_smooth.npy'))
    dirs=np.load(os.path.join(INTERIM,'dir_smooth.npy'))
    # terminal outlet for every land cell
    H,W=z.shape; flat_t=target.ravel(); flat_land=(~water).ravel(); flat_w=water.ravel()
    term=np.full(H*W,-1,np.int64)
    for start in np.nonzero(flat_land)[0]:
        if term[start]!=-1: continue
        path=[]; cur=int(start)
        while True:
            if term[cur]!=-1:
                t=term[cur]; break
            b=flat_t[cur]
            if b<0 or b==-2 or flat_w[b]:
                t=cur; term[cur]=cur; break
            path.append(cur); cur=int(b)
        for q in path: term[q]=t
    terminal=term.reshape(H,W)
    np.save(os.path.join(INTERIM,'terminal_smooth.npy'),terminal)
    return z,water,filled,acc,target,dirs,terminal"""
assert old in s
s=s.replace(old,new)
# land area in stats uses water; okay
open(p,'w',encoding='utf-8').write(s)
print('patched vectorizer')
