from pathlib import Path
import math, json
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
OUT=ROOT/'layers'; OUT.mkdir(exist_ok=True)
CHECKS=ROOT/'checks'; CHECKS.mkdir(exist_ok=True)
anchors={'san_fierro':(-122.4194,37.7749),'las_venturas':(-115.1398,36.1699),'los_santos':(-118.2437,34.0522)}
CELL=220.0
def gate(stage, checks):
    assert checks and all(bool(c['pass']) for c in checks), f'Stage {stage} gate failed: {checks}'
    result={'stage':stage,'status':'PASS','checks':checks}
    (CHECKS/f'stage{stage}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
