"""Source-bound interval screen; nominal stroke is deliberately not a safety limit."""
import hashlib
import json
import sys
from decimal import Decimal as D
from pathlib import Path

OUT=Path(r'D:/popcalc-offload/phase27-v12-key-stack')


def screen(copper,stem,solder,height,stop):
    gap=copper-stem-solder-height
    return {'rest_gap_mm':float(gap),'preload_interference_mm':float(max(D(0),-gap)),
            'imposed_switch_compression_at_stop_mm':float(max(D(0),stop-gap))}


def main():
    native=json.loads((OUT/'native-stack.json').read_text())
    assert native['source']['version']==12 and native['key_count']==49
    dim=native['dimensions']
    copper=D(str(native['copper_front_z_mm']))
    stem=D(str(dim['key_contact_z']['mm']))
    solder=D(str(dim['switch_solder_standoff_study']['mm'])).quantize(D('.000001'))
    rows=[]
    for height in [D('.55'),D('.65'),D('.75')]:
        for stop in [D('.20'),D('.24')]:
            rows.append({'switch_height_mm':float(height),'key_stop_mm':float(stop),
                         **screen(copper,stem,solder,height,stop)})
    # Independently stated endpoint arithmetic, using the exact decimal units.
    assert screen(D('5.01'),D('4.25'),D('.05'),D('.55'),D('.20'))=={
        'rest_gap_mm':.16,'preload_interference_mm':0.,'imposed_switch_compression_at_stop_mm':.04}
    assert screen(D('5.01'),D('4.25'),D('.05'),D('.75'),D('.24'))=={
        'rest_gap_mm':-.04,'preload_interference_mm':.04,'imposed_switch_compression_at_stop_mm':.28}
    assert screen(D('5.01'),D('4.25'),D('.05'),D('.65'),D('.20'))['imposed_switch_compression_at_stop_mm']==.14
    pdf=OUT/'panasonic-3026s-202507.pdf'
    result={'result':'STACK CLOSURE FAILS EVEN THE NOMINAL-STROKE SCREEN',
            'native_input_sha256':hashlib.sha256((OUT/'native-stack.json').read_bytes()).hexdigest(),
            'manufacturer_pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
            'manufacturer_pdf_url':'https://mediap.industry.panasonic.eu/assets/imported/industrial.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_3026s.pdf',
            'height_basis':'printed page3, general±0.1mm on0.65mm height; specific+0.15/-0.1 is terminal width',
            'rows':rows,'minimum_travel_to_accommodate_height_spread_plus_nominal_stroke_mm':.35,
            'minimum_travel_is_only_a_screen_not_a_recommendation':True,
            'allowed_compression_mm':None,'guaranteed_actuation_stroke_mm':None,
            'closure_status':'NOT PROVEN','physical_tested':False,'product_modified':False,
            'limits':['Solder0.05mm fixed for this screen, not a guaranteed bound',
                      'PCB position, stem length, guide, material and thermal variation omitted; not RSS statistics',
                      '0.15mm nominal travel does not establish maximum permitted compression or guaranteed actuation',
                      '0.35mm is a necessary nominal-screen budget for0.20mm height spread plus0.15mm stroke, not a safe design target',
                      'Actual44 switch XY mismatches remain a separate owner-controlled blocker']}
    (OUT/'interval-screen.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['limits','manufacturer_pdf_url']}))
    if '--meshes' in sys.argv:
        from phase27_validate_meshes import validate
        fixture=json.loads((OUT/'fixture.json').read_text())
        meshes=[validate(item) for item in fixture['parts']]
        (OUT/'fixture-mesh.json').write_text(json.dumps({'result':'PASS','meshes':meshes,
                                                       'physical_tested':False},indent=2),encoding='utf8')
        print(json.dumps({'result':'PASS','fixture_meshes':len(meshes)}))


if __name__=='__main__':
    main()
