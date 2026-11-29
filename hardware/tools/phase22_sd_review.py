"""Generate a separate, pin-numbered SD sequencing proposal; never edit live CAD.

Reuses the existing project-owned review-sheet renderer, with a new namespace,
new output directory and explicit hardware reset/rail gating. Candidate only.
"""
from pathlib import Path
import csv,json

R=Path(__file__).resolve().parents[2]; P=R/'hardware/rev1/proposals/phase22'
P.mkdir(exist_ok=True)
old=R/'hardware/rev1/proposals/phase19d'
rows=list(csv.DictReader((old/'sd-proposed-pin-net.csv').open(newline='')))
for x in rows:
    if x['reference']=='P_SW' and x['pin']=='B2':x['proposed_net']='SD_ON_GATED'
def part(ref,mpn,pins):
    rows.extend(dict(reference=ref,MPN=mpn,pin=str(k),proposed_net=v) for k,v in pins.items())
part('P_MON','TPS3808G15DBVR',{'1':'SD_VIO_GOOD','2':'GND','3':'P4_EN',
                              '4':'NC_CT_20MS','5':'VIO4_1V8','6':'+3V3'})
part('P_GATE','SN74AUP1G08DBVR',{'1':'SD_REQ','2':'SD_VIO_GOOD','3':'GND',
                               '4':'SD_ON_GATED','5':'VIO4_1V8'})
part('P_RGOOD','10k 1%',{'1':'VIO4_1V8','2':'SD_VIO_GOOD'})
part('P_RON','100k 1%',{'1':'SD_ON_GATED','2':'GND'})
part('P_RBLEED','1k 1% 0.063W min',{'1':'V_SD','2':'GND'})
for ref,net,value in [('P_CMON','+3V3','100nF X7R'),('P_CGATE','VIO4_1V8','100nF X7R'),
                       ('P_CSENSE','VIO4_1V8','1nF C0G'),('P_CNVT','VIO4_1V8','100nF X7R')]:
    part(ref,value,{'1':net,'2':'GND'})
with (P/'sd-proposed-pin-net.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['reference','MPN','pin','proposed_net']);w.writeheader();w.writerows(rows)
(P/'sd-existing-endpoint-changes.csv').write_bytes((old/'sd-existing-endpoint-changes.csv').read_bytes())
source=(R/'hardware/tools/phase19d_sd_review.py').read_text(encoding='utf8')
source=source.replace("P=R/'hardware/rev1/proposals/phase19d'", "P=R/'hardware/rev1/proposals/phase22'")
source=source.replace('popcalc/19d/sd-review/','popcalc/22/sd-review/')
source=source.replace('Phase19D_Review','Phase22_Review')
source=source.replace("'IF_HOST':'X301','IF_PWR':'X302','IF_BQ':'X303'", "'IF_HOST':'X301','IF_PWR':'X302','IF_BQ':'X303',\n 'P_MON':'U304','P_GATE':'U305','P_RGOOD':'R304','P_RON':'R305','P_RBLEED':'R306',\n 'P_CMON':'C306','P_CGATE':'C307','P_CSENSE':'C308','P_CNVT':'C309'")
source=source.replace("'76':'SD_REQ','81':'SD_CD'", "'76':'SD_REQ','81':'SD_CD','87':'P4_EN'")
source=source.replace("pos={'IF_PWR'", "names.update({'P_MON':{'1':'RESET_N_GOOD','2':'GND','3':'MR_N','4':'CT','5':'SENSE','6':'VDD'},\n 'P_GATE':{'1':'A','2':'B','3':'GND','4':'Y','5':'VCC'}})\npos={'P_MON':(75,170),'P_GATE':(75,215),'IF_PWR'")
source=source.replace("if net=='NC_CLK_FB':", "if net.startswith('NC_'):")
source=source.replace("(paper \"A2\")", "(paper \"A1\")")
source=source.replace('Phase19D SD power and isolation', 'Phase22 SD supervised power and isolation')
source=source.replace("(rev \"review1\")", "(rev \"review2\")")
start=source.index('notes=[');end=source.index('\nfor i,(x,y,text)',start)
source=source[:start]+'''notes=[
 (25,480,'REVIEW ONLY. Five proposed ICs; no live hierarchy/PCB edits. Approval and module evidence required.'),
 (25,487,'U304 monitors VO4 and P4_EN; CT open gives nominal20ms release. RESET pull-up uses VO4, NOT3.3V.'),
 (25,494,'U305 is AUP, powered by VO4: do not substitute a3.3V-powered LVC gate with an incompatible VIH.'),
 (25,501,'Fixed1.8V bank policy. All six signals translated; card and ESD on V_SD. R46-R50 proposed DNP.'),
 (25,508,'NXP AN13158 requires minimum FOUR layers for this interface. Production board remains TWO layers unchanged.'),
 (25,515,'Not a proven arbitrary-brownout isolation circuit: consult state table/delay envelope. Do not release on ERC alone.'),
 (25,522,'No camera/motor GPIO promised. GPIO48 request requires approval. Charge CE/JP1 remain unchanged.')]
''' +source[end:]
assert 'hardware/rev1/proposals/phase19d' not in source
exec(compile(source,'phase22-review-renderer','exec'),{'__file__':str(R/'hardware/tools/phase22_sd_review.py')})
print('Phase22 candidate:',len(rows),'new-part pins; supervisor and gate added, not adopted.')
