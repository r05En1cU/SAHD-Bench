"""Extract official named 1992 TIGER/Line landmark records (F57) and F58/F5P references."""
from collections import defaultdict
from zipfile import ZipFile
from pathlib import Path
import csv
from stage2_tiger import _county_archive,_nad27_to_wgs84, DEFAULT_COUNTIES


def main():
    u='https://www2.census.gov/geo/tiger/TIGER1992'
    rows=[]; t=_nad27_to_wgs84()
    for code in (*DEFAULT_COUNTIES,'06071','36061'):
        with ZipFile(_county_archive(code)) as q:
            b=f'TGR{code}.F5'
            p={r[10:25]:(int(r[25:35])/1e6,int(r[35:44])/1e6) for r in q.read(b+'P').splitlines() if r.startswith(b'P0005')}
            ls=defaultdict(list)
            for r in q.read(b+'8').splitlines():
                if r.startswith(b'80005') and r[10:25] in p:ls[int(r[25:35])].append(p[r[10:25]])
            for r in q.read(b+'7').splitlines():
                if not r.startswith(b'70005') or not r[24:54].strip():continue
                land=int(r[10:20]); name=r[24:54].decode('latin1').strip(); cf=r[21:24].decode('latin1')
                if r[54:64].strip() and r[64:73].strip() and int(r[54:64])!=0 and int(r[64:73])!=0:
                    ll=(int(r[54:64])/1e6,int(r[64:73])/1e6);k='F57 exact point'
                elif land in ls and ls[land]:
                    ll=next(iter(ls[land]));k='F58/F5P area internal point'
                else:continue
                x,y=t.transform(*ll)
                if not (-130<x<-65 and 25<y<50):continue
                rows.append([code,land,name,cf,round(x,7),round(y,7),k,f'{u}/{code[:2]}/{code}.zip'])
    with open('stage4-tiger-landmarks.csv','w',encoding='utf-8-sig',newline='') as q:
        w=csv.writer(q);w.writerow(('fips','land_id','name','cfcc','lon','lat','coordinate_type','archive_url'));w.writerows(rows)
    print(len(rows))

if __name__=='__main__':main()
