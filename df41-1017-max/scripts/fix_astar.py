# fix astar in roads_network
p=r'D:\SAHD-Bench\df41\scripts\roads_network.py'
s=open(p,encoding='utf-8').read()
old="""    openh=[(0.0,start_i)]; g={start_i:0.0}; came={}
    while openh:
        f,cur=heapq.heappop(openh)
        if cur==goal_i:
            path=[]; u=cur
            while u in came: path.append(divmod(u,W)); u=came[u]
            path.append((sr,sc)); return path[::-1]
        if g.get(cur,1e18)<f-1e-9: continue"""
new="""    h0=math.hypot(sr-gr,sc-gc)*PX
    openh=[(h0,0.0,start_i)]; g={start_i:0.0}; came={}
    while openh:
        f,gc,cur=heapq.heappop(openh)
        if gc!=g.get(cur): continue
        if cur==goal_i:
            path=[]; u=cur
            while u in came: path.append(divmod(u,W)); u=came[u]
            path.append((sr,sc)); return path[::-1]"""
assert old in s
s=s.replace(old,new)
s=s.replace("heapq.heappush(openh,(ng+hr,nb))","heapq.heappush(openh,(ng+hr,ng,nb))")
# grade treatment: local steep street, county cut/fill, only highways tunnel
old2="""    if bridge: treat='bridge'
    elif maxg>0.12: treat='tunnel'
    elif maxg>0.08: treat='cut_and_fill'
    else: treat='at_grade'"""
new2="""    if bridge: treat='bridge'
    elif klass in ('Interstate','US Highway','State Route'):
        if maxg>0.12: treat='tunnel'
        elif maxg>0.08: treat='cut_and_fill'
        else: treat='at_grade'
    elif klass=='Local':
        treat='steep_street' if maxg>0.08 else 'at_grade'
    else:
        treat='cut_and_fill' if maxg>0.08 else 'at_grade'"""
assert old2 in s
s=s.replace(old2,new2)
open(p,'w',encoding='utf-8').write(s)
print('patched astar/grade')
