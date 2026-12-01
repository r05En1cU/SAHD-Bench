p=r'D:\SAHD-Bench\df41\scripts\finalize_coast2.py'
s=open(p,encoding='utf-8').read()
s=s.replace("for k in ['sf','la']:", "for k in ['sf','coast','la']:")
old="src=(cov)&(full<=0)\n        src&=zones[k]"
new="src=(cov)&(full<=0)"
assert old in s
s=s.replace(old,new)
open(p,'w',encoding='utf-8').write(s)
print('patched ok')
