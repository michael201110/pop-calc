"""Archive exact manufacturer resistor sheets; reject missing/mismatched parts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import io
import json
import unicodedata
import urllib.request
from pypdf import PdfReader

OUT = Path('D:/popcalc-offload/phase27-resistor-parts')
PARTS = {
    'RC0603FR-073K09L': ('3.09 kOhms', 3090),
    'RC0603FR-071K78L': ('1.78 kOhms', 1780),
    'RC0603FR-0710KL': ('10 kOhms', 10000),
    'RC0603FR-075K1L': ('5.1 kOhms', 5100),
    'RC0603FR-07470KL': ('470 kOhms', 470000),
    'RC0603FR-07150KL': ('150 kOhms', 150000),
    'RC0603FR-071ML': ('1 MOhms', 1000000),
    'RC0603FR-07300KL': ('300 kOhms', 300000),
    'RC0603FR-07100KL': ('100 kOhms', 100000),
    'RC0603FR-0768K1L': ('68.1 kOhms', 68100),
}


def compact(text):
    return ''.join(c for c in text if not c.isspace() and unicodedata.category(c) != 'Cf')


def fetch(item):
    mpn, (label, ohms) = item
    url = 'https://www.yageogroup.com/component-documentation/download/specsheet/' + mpn
    path = OUT / (mpn + '.pdf')
    # Catch only a failed HTTP fetch, report it explicitly, and do not choose
    # that part. Parsing/specification failures must propagate, not pass silently.
    if path.exists():
        data = path.read_bytes()
    else:
        try:
            data = urllib.request.urlopen(url, timeout=35).read()
        except Exception as error:
            return {'MPN': mpn, 'url': url, 'verified': False, 'fetch_error': str(error)}
        assert data.startswith(b'%PDF'), (mpn, 'Not a PDF')
        path.write_bytes(data)
    pdf = PdfReader(io.BytesIO(data))
    assert len(pdf.pages) == 1
    text = pdf.pages[0].extract_text()
    normalized = compact(text)
    assert mpn in text and compact(label) in normalized, (mpn, text)
    assert '0603/1608' in normalized and 'ResistanceTolerance1%' in normalized
    assert '0.1W(70C)' in normalized and '75V' in normalized
    assert all(x in normalized for x in ['1.6mm+/-0.1mm', '0.8mm+/-0.1mm',
                                         '0.45mm+/-0.1mm', '-/+100ppm/C'])
    (OUT / (mpn + '.txt')).write_text(text, encoding='utf8')
    return {'MPN': mpn, 'url': url, 'verified': True, 'resistance_ohm': ohms,
            'tolerance_percent': 1, 'case': '0603/1608', 'rated_W_at_70C': .1,
            'max_working_voltage_V': 75, 'temperature_coefficient_ppm_per_C': 100,
            'body_max_mm': [1.7, .9, .55], 'pdf_sha256': hashlib.sha256(data).hexdigest(),
            'source': str(path), 'stock_price': 'NOT refreshed; no order'}


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch, PARTS.items()))
    (OUT / 'manufacturer-specs.json').write_text(json.dumps(results, indent=2), encoding='utf8')
    print(json.dumps(results, indent=2))
