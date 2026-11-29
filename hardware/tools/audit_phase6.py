"""Independent netlist, BOM, key-map and ERC audit; never writes circuitry."""
from pathlib import Path
from html.parser import HTMLParser
import collections,csv,hashlib,itertools,json,math
import sexpdata as sx
import requests

HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase6'
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k):return next(v for v in x if tag(v)==k)
def netlist(path):
    d=sx.loads(path.read_text());nets={}
    for n in one(d,'nets')[1:]:nets[one(n,'name')[1]]={(one(p,'ref')[1],str(one(p,'pin')[1])) for p in n if tag(p)=='node'}
    comps={one(c,'ref')[1]:c for c in one(d,'components')[1:]}
    return d,nets,comps


def main():
    _,old,oc=netlist(V/'before.net');data,new,comps=netlist(V/'after.net')
    filtered={n:{p for p in ns if p[0] not in {f'TP{i}' for i in range(9,14)}} for n,ns in new.items()}
    assert old==filtered,'An original connection changed'
    assert len(comps)==len(oc)+5
    for ref,c in oc.items():assert one(c,'value')[1]==one(comps[ref],'value')[1]
    nodes={p:n for n,ns in new.items() for p in ns}
    rows=list(csv.DictReader((HW/'docs/module-pin-map.csv').open()))
    assert len(rows)==88 and {p[1] for p in nodes if p[0]=='U1'}=={str(i) for i in range(1,89)}
    for r in rows:
        actual=nodes['U1',r['module_pad']];want=r['net_or_external_NC']
        if want.startswith('NC'):assert actual.startswith('unconnected-') and len(new[actual])==1
        elif want in ['+3V3','GND']:assert actual==want
        else:assert actual=='/'+want
    keyrows=list(csv.DictReader((HW/'mechanical/key-coordinates-hothmi.csv').open()))
    assert len(keyrows)==49
    for k in keyrows:
        r,c=int(k['matrix_row'])-1,int(k['matrix_column'])-1
        assert nodes[k['switch'],'1']==nodes[k['diode'],'2']
        assert nodes[k['switch'],'2'].endswith(f'KEY_COL{c}')
        assert nodes[k['diode'],'1'].endswith(f'KEY_ROW{r}')
        k['centre_x_mm']=round(float(k['x'])+float(k['width'])/2,4)
        k['centre_y_mm']=round(float(k['y'])+float(k['height'])/2,4)
        k['switch_pin1']='diode anode';k['switch_pin2']=f'KEY_COL{c}'
        k['diode_pin1']=f'K / KEY_ROW{r}';k['diode_pin2']='A / switch pin1'
    with (HW/'docs/keyboard-mapping.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keyrows[0].keys());w.writeheader();w.writerows(keyrows)
    before=json.loads((V/'erc-before.json').read_text());after=json.loads((V/'erc-after.json').read_text())
    violations=[dict(v,sheet=s['path']) for s in after['sheets'] for v in s['violations']]
    counts=collections.Counter((v['type'],v['severity']) for v in violations)
    assert not any(v['severity']=='error' for v in violations)
    assert len(violations)==221 and all(v['type']=='isolated_pin_label' for v in violations)
    old_ids={v['items'][0]['uuid'] for s in before['sheets'] for v in s['violations']}
    assert old_ids=={v['items'][0]['uuid'] for v in violations}
    with (V/'erc-warning-ledger.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['sheet','type','severity','item','uuid','assessment'])
        for v in violations:
            item=v['items'][0];desc=item['description']
            unfinished=any(s in desc for s in ['CAM_','CSI_','DSI_','TOUCH','SD_','EXAM_SENSE','EXP_GPIO','RF_ANT','LCD_'])
            w.writerow([v['sheet'],v['type'],v['severity'],desc,item['uuid'],
              'Unfinished endpoint: not a release waiver' if unfinished else 'Label/wire organisation: connectivity independently audited; retain warning'])
    # Per-reference BOM: missing manufacturer codes are explicit, never generated guesses.
    out=[]
    for ref,c in sorted(comps.items()):
        value=one(c,'value')[1];fp=one(c,'footprint')[1] if any(tag(x)=='footprint' for x in c) else ''
        fields={one(v,'name')[1]:v[2] for f in c if tag(f)=='fields' for v in f[1:] if tag(v)=='field' and len(v)>2}
        mpn=fields.get('MPN','')
        ds=one(c,'datasheet')[1] if any(tag(x)=='datasheet' for x in c) else ''
        if ref=='U1':
            mpn='ESP32-P4-Module /SKU28101 (silicon lot unconfirmed)'
            ds='https://docs.waveshare.net/ESP32-P4-Module/Resources-And-Documents/'
        if ref in ['U2','U4','U5','U6','Q1']:mpn={'U2':'BQ24074RGTR','U4':'TPS63070RNMR','U5':'TPS22919DCKR','U6':'TPS22919DCKR','Q1':'DMP2035U-7'}[ref]
        if ref in ['Q2','Q3']:mpn='2N7002 (exact suffix unselected)'
        if ref=='U3':mpn='USBLC6-2SC6'
        if ref=='F1':mpn='045102.5MRL'
        if ref=='L1':mpn='XFL4020-152ME (final packaging suffix unconfirmed)'
        if ref in ['C9','C17']:mpn='TMK107BBJ106MA-T (reference, lifecycle unconfirmed)'
        if ref in ['C10','C11']:mpn='GRM21BC71E106ME11L (reference)'
        if ref in ['C13','C14','C15','C16']:mpn='GRM21BC81C226ME44L (reference)'
        if ref=='C12':mpn='TMK105B7104MV-FR (reference)'
        proto='CONDITIONAL: reference part/pinout; package/procurement still gated' if mpn else 'UNRESOLVED: exact part unselected'
        if ref.startswith('TP'):proto='GEOMETRY REVIEWED:1mm test pad; no purchased component';mpn='PCB copper feature'
        board='keyboard' if ref in {k['switch'] for k in keyrows}|{k['diode'] for k in keyrows}|{f'R{i}' for i in range(20,27)} else 'main / partition provisional'
        out.append(dict(reference=ref,quantity=1,description=value,manufacturer_part_number=mpn,footprint=fp,
            supplier='Manufacturer/distributor RFQ; no order',indicative_unit_price='UNKNOWN',availability='NOT CONFIRMED',
            datasheet=ds,verification_status=proto,approved_alternatives='NONE APPROVED',board=board))
    # Off-schematic parts remain visible in the same consolidated file.
    for ref,desc,mpn,price in [('EXT_LCD','3.5inch LCD no touch','TFT-H035B22WVIST8N20 V3-0','USD18 listed no-touch option; revision not guaranteed'),
            ('EXT_PACK','protected pack with actual10k NTC','UNSELECTED','UNKNOWN'),('EXT_CAMERA','CSI camera and moving flex','UNSELECTED','UNKNOWN'),
            ('EXT_LCD_MATE','20contact FPC mate','FH12-20S-0.5SH(55) candidate only','UNKNOWN'),
            ('EXT_KEY_FFC','16way matrix interconnect x2 connector and cable','UNSELECTED','UNKNOWN'),
            ('EXT_ANT','external2.4GHz antenna/coax/window','UNSELECTED','UNKNOWN')]:
        out.append(dict(reference=ref,quantity=1,description=desc,manufacturer_part_number=mpn,footprint='UNRELEASED',
            supplier='HOTHMI manufacturer shop / revision confirmation required' if ref=='EXT_LCD' else 'Hirose / sourcing unconfirmed' if ref=='EXT_LCD_MATE' else 'UNSELECTED; RFQ required',
            indicative_unit_price=price,availability='Shop lists in stock; exact revision/quantity not guaranteed' if ref=='EXT_LCD' else 'NOT CONFIRMED',
            datasheet='https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf' if ref=='EXT_LCD' else 'https://www.hirose.com/en/product/series/FH12' if ref=='EXT_LCD_MATE' else '',
            verification_status='PROVISIONAL OFF-SCHEMATIC',approved_alternatives='NONE APPROVED',board='assembly'))
    with (HW/'docs/prototype-bom.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
    # Datasheet equation sensitivity, not measured efficiencies or guaranteed limits.
    estimates=[]
    for vin,current,eta in itertools.product([2.85,3.0,3.3,3.7,4.2,4.4],[.547,1.753,1.8],[.80,.85,.90]):
        boost=vin<3.3;D=max(0,(3.3-vin)/3.3);Lmin=1.5e-6*.70;fmin=2.1e6
        peak=current/(eta*(1-D))+vin*D/(2*fmin*Lmin) if boost else current+3.3*(vin-3.3)/(2*vin*fmin*Lmin)
        rhpz=(1-D)**2*3.3/(2*math.pi*current*1.5e-6) if boost else None
        estimates.append(dict(vin=vin,iout=current,eta_assumed=eta,pin_w=3.3*current/eta,loss_w=3.3*current*(1/eta-1),
            input_average_a=3.3*current/(eta*vin),inductor_peak_sensitivity_a=peak,required_Isat_with20pct_margin_a=1.2*peak,rhpz_hz=rhpz))
    (V/'power-sensitivity.json').write_text(json.dumps({'warning':'Assumptions/sensitivity,not measurement;3.05A input current limit specified at5V/6.5V,not a universal guaranteed peak limit',
      'fs_min_datasheet_hz':2.1e6,'L_effective_min_assumed_h':1.05e-6,'samples':estimates,
      'Cout_nominal_uF':98,'Cout_effective_required_for_10xLmax_uF':18,
      'load_step_C_uF_0p2V_for10_20_50us':[1.206*t/.2 for t in [10,20,50]]},indent=2))
    report=dict(status='CONDITIONAL',native_component_count=len(comps),original_component_count=len(oc),nets=len(new),
        original_nets_and_pin_memberships_preserved=True,module_pads_audited=88,keys_audited=49,
        key_csv_sha256=hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest(),
        ERC_errors=0,ERC_warnings=len(violations),ERC_warning_types=dict(collections.Counter(v['type'] for v in violations)),
        all_warning_UUIDs_unchanged=True,phase7_gate='Architecture and qualified preview portions only; no fabrication release')
    (V/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':main()
