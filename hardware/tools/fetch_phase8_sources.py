"""Preserve primary source evidence, independently hashed. No component purchase."""
from pathlib import Path
import hashlib,json,requests
V=Path(__file__).resolve().parents[1]/'validation/phase8';V.mkdir(exist_ok=True)
sources={
 'panasonic-evp0.pdf':'https://mediap.industry.panasonic.eu/assets/imported/industrial.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_3026s.pdf',
 'hosted-readme.md':'https://raw.githubusercontent.com/espressif/esp-hosted-mcu/main/README.md',
 'camera-sensor-readme.md':'https://raw.githubusercontent.com/espressif/esp-video-components/master/esp_cam_sensor/README.md',
 'module-current.html':'https://docs.waveshare.net/ESP32-P4-Module/',
 'display-shop.html':'https://www.hothmi.com/product/3-5-inch-sunlight-readable-tft-mipi-st7701s/'
}
rows=[]
for name,url in sources.items():
    try:
        r=requests.get(url,timeout=40);r.raise_for_status();(V/name).write_bytes(r.content)
        rows.append(dict(file=name,url=url,status=r.status_code,sha256=hashlib.sha256(r.content).hexdigest()))
    except Exception as e:rows.append(dict(file=name,url=url,error=str(e)))
(V/'sources.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
