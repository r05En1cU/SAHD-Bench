p=r'D:\SAHD-Bench\df41\00_scale\00_scale.md'
s=open(p,encoding='utf-8').read()
repl={
'392.1 km²':'378.7 km²',
'27.15 km':'27.67 km',
'约 172°（近南北）':'约 166°（近南北偏东南）',
'392.1':'378.7',
'27.15':'27.67',
'**28.2×**':'**27.2×**',
'**4.9×**':'**4.7×**',
'占岛陆 4.8%，郊区/山地占 95.2%':'占岛陆 5.0%，郊区/山地占 95.0%',
}
for a,b in repl.items(): s=s.replace(a,b)
open(p,'w',encoding='utf-8').write(s)
print('updated scale')
