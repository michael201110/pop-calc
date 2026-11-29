"""Additional supplier/manufacturer captures, with no cart or communication."""
from pathlib import Path
import csv,hashlib,html,json,re,requests
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase8'
sources=[]
for name,url in [
 ('panasonic-product.html','https://na.industrial.panasonic.com/products/switches-encoders-interface-devices/switches/lineup/light-touch-tactile-switches/series/79146/model/79151'),
 ('tme-switch.html','https://www.tme.eu/en/details/evp0afb65/microswitches-tact/panasonic/')]:
    try:
        r=requests.get(url,timeout=40);r.raise_for_status();(V/name).write_bytes(r.content);sources.append({'file':name,'url':url,'sha256':hashlib.sha256(r.content).hexdigest(),'status':r.status_code})
    except Exception as e:sources.append({'url':url,'error':str(e)})
page=(V/'display-shop.html').read_text(encoding='utf8')
m=re.search(r'data-product_variations="([^"]+)"',page)
variants=json.loads(html.unescape(m.group(1))) if m else []
(V/'display-shop-variants.json').write_text(json.dumps(variants,indent=2)+'\n')
sources.append({'supplier':'TME','url':'https://www.tme.eu/en/details/evp0afb65/microswitches-tact/panasonic/','web_capture_price_USD':.39,'quantity_basis':'1+ displayed listing;49 x0.39=19.11 before shipping/tax','stock':'6309 shown in web page capture; not a live reservation or quotation','caution':'web crawl can lag; refresh with supplier before purchasing; raw fetch recorded independently'})
(V/'additional-sources.json').write_text(json.dumps(sources,indent=2)+'\n')
rows=list(csv.DictReader((HW/'docs/prototype-bom.csv').open()))
for row in rows:
    if row['reference'].startswith('SW') and int(row['reference'][2:])<=49:
        row['supplier']='TME / Panasonic; displayed listing, not quotation'
        row['indicative_unit_price']='USD0.39 at1+ in supplier web capture; refresh before order'
        row['availability']='6309 shown in supplier web capture; not guaranteed / reserved'
with (HW/'docs/prototype-bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(json.dumps(sources,indent=2))
