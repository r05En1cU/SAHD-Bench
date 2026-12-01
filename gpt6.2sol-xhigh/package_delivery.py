"""Build the validated source-data handoff, without large immutable upstream archives."""
import hashlib,json,zipfile
from pathlib import Path

FILES='''README.md requirements.txt
scale.md scale-baseline.json
stage1.md stage1-check.json stage1-provenance.json terrain.geojson hydro.geojson dem.tif dem_raw.tif flow.tif spill.tif hillshade.png stage1-mosaic.npz stage1.py stage1_coast.py stage1_export.py stage1_hydro.py
stage2.md stage2-sources.md stage2-check.json roads.geojson stage2-tiger-provenance.json stage2-modern-provenance.json stage2-population-provenance.json stage2-population.csv stage2-caltrans-control.csv stage2-caltrans-control.md stage2_tiger.py stage2_modern.py stage2_population.py stage2_candidates.py stage2_build.py stage2_grades.py stage2_reprofile.py stage2_verify.py
stage3.md stage3-check.json urban.geojson urban.gdml stage3_urban.py stage3_gdml.py stage3_verify.py
stage4.md stage4-candidate-check.json stage4-check.json landmark-candidates.csv landmark-decisions.csv mission-coverage.csv landmarks.geojson stage4-mission-manifest.json stage4-ls-candidates.json stage4-lv-candidates.json stage4-sf-candidates.json stage4-extra-candidates.json stage4-tiger-landmarks.csv stage4_tiger_landmarks.py stage4_review.py stage4_verify.py
naming.md naming-labels.json stage5_names.py
stage6.md stage6-check.json map.svg map-preview.png stage6-preview.html stage6_render.py
stage7.md stage7-check.json stage7_verify.py package_delivery.py'''.split()


def sha(path):
    d=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):d.update(b)
    return d.hexdigest()


def main():
    assert json.loads(Path('stage7-check.json').read_text(encoding='utf8'))['status']=='passed'
    assert len(FILES)==len(set(FILES)) and all(Path(n).is_file() for n in FILES)
    p=Path('delivery-sha256.txt');p.write_text(''.join(sha(n)+'  '+n+'\n' for n in sorted(FILES)),encoding='utf8')
    out=Path('san-andreas-hd-data.zip')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as f:
        for n in FILES+[p.name]:f.write(n,n)
    with zipfile.ZipFile(out) as f:
        assert len(f.infolist())==len(FILES)+1 and f.testzip() is None
        for name in ('map.svg','terrain.geojson','hydro.geojson','urban.gdml','roads.geojson','landmarks.geojson','stage7.md'):
            assert hashlib.sha256(f.read(name)).hexdigest()==sha(name)
    print(out, out.stat().st_size, 'bytes;', len(FILES)+1, 'files; archive CRC + SHA checks passed.')

if __name__=='__main__':main()
