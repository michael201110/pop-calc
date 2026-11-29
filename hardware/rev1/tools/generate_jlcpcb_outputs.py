"""Generate the JLCPCB BOM and sourcing table for pop!calc Rev1.

Inputs
------
hardware/rev1/bom.csv
    Authoritative one-row-per-reference production BOM.

Outputs
-------
hardware/fabrication/rev1-20261111/popcalc-bom-jlcpcb.csv
    JLCPCB 5-column BOM.  Four lines use CONSIGN in the part column.
hardware/fabrication/rev1-20261111/popcalc-jlcpcb-sourcing.csv
    Full traceability: original MPN, selected MPN, LCSC number, stock
    snapshot, status and notes.

The LCSC stock figures are a 2026-11-12 snapshot from lcsc.com product
pages.  Recheck every line in the JLCPCB assembly viewer before payment.
"""

from __future__ import annotations

import csv
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BOM = ROOT / "hardware" / "rev1" / "bom.csv"
OUT_DIR = ROOT / "hardware" / "fabrication" / "rev1-20261111"
JLC_BOM = OUT_DIR / "popcalc-bom-jlcpcb.csv"
SOURCING = OUT_DIR / "popcalc-jlcpcb-sourcing.csv"

# ---------------------------------------------------------------------------
# Mapping.  key = cleaned original MPN.
# value = lcsc, mpn, manufacturer, status, comment, note, reference_lcsc
# ---------------------------------------------------------------------------
M = {
    # Capacitors -----------------------------------------------------------
    "CC0805KKX5R6BB106": dict(
        lcsc="C15850", mpn="CL21A106KAYNNNE", mfr="Samsung Electro-Mechanics",
        status="SUBSTITUTE", comment="10uF 25V X5R 0805",
        note="10 uF 25 V X5R 0805, SMT Basic; replaces the 10 V 0805 part with a higher voltage rating.",
    ),
    "GRM21BC71E106ME11L": dict(
        lcsc="C15850", mpn="CL21A106KAYNNNE", mfr="Samsung Electro-Mechanics",
        status="SUBSTITUTE", comment="10uF 25V X5R 0805",
        note="10 uF 25 V X5R 0805, SMT Basic; same value/voltage as the Murata reference part.",
    ),
    "MSAST105SB7104MFNB25": dict(
        lcsc="C307331", mpn="CL05B104KB54PNC", mfr="Samsung Electro-Mechanics",
        status="SUBSTITUTE", comment="100nF 50V X7R 0402",
        note="100 nF 50 V X7R 0402, SMT Basic; replaces the 25 V part with a higher voltage rating.",
    ),
    "GRM21BC81C226ME44L": dict(
        lcsc="C258782", mpn="GRM21BC81C226ME44L", mfr="Murata",
        status="READY", comment="22uF 16V X6S 0805",
        note="Exact MPN; 6,430 in stock (2026-11-12).",
    ),
    "MSAST168BB5106MTNA01": dict(
        lcsc="C7307463", mpn="MSAST168BB5106MTNA01", mfr="Taiyo Yuden",
        status="READY", comment="10uF 25V X5R 0603",
        note="Exact MPN; 1,540 in stock (2026-11-12).",
    ),
    "CC0603KRX7R7BB105": dict(
        lcsc="C106248", mpn="CC0603KRX7R7BB105", mfr="YAGEO",
        status="READY", comment="1uF 16V X7R 0603",
        note="Exact MPN; 376,550 in stock (2026-11-12).",
    ),
    "CC0603KRX7R7BB104": dict(
        lcsc="C14663", mpn="CC0603KRX7R9BB104", mfr="YAGEO",
        status="SUBSTITUTE", comment="100nF 50V X7R 0603",
        note="50 V X7R replaces the 16 V part; SMT Basic; 84,100 in stock (2026-11-12).",
    ),
    "CC0805KKX7R6BB475": dict(
        lcsc="C354262", mpn="CC0805KKX7R8BB475", mfr="YAGEO",
        status="SUBSTITUTE", comment="4.7uF 25V X7R 0805",
        note="25 V X7R replaces the 10 V part; 660,235 in stock (2026-11-12).",
    ),
    "CC0603KRX7R9BB104": dict(
        lcsc="C14663", mpn="CC0603KRX7R9BB104", mfr="YAGEO",
        status="READY", comment="100nF 50V X7R 0603",
        note="Exact MPN; SMT Basic; 84,100 in stock (2026-11-12).",
    ),
    "GMC10X7R475K10NT": dict(
        lcsc="C69335", mpn="CL10A475KA8NQNC", mfr="Samsung Electro-Mechanics",
        status="SUBSTITUTE", comment="4.7uF 25V X5R 0603",
        note="4.7 uF 25 V X5R 0603; replaces the 10 V part; 548,610 in stock (2026-11-12).",
    ),
    "MAASH31LSB7105KTCA01": dict(
        lcsc="C13832", mpn="CL31B105KCHNNNE", mfr="Samsung Electro-Mechanics",
        status="SUBSTITUTE", comment="1uF 100V X7R 1206",
        note="1 uF 100 V X7R 1206; same ratings; 207,860 in stock (2026-11-12).",
    ),

    # Resistors ------------------------------------------------------------
    "RC0603FR-073K09L": dict(
        lcsc="C185334", mpn="RC0603FR-073K09L", mfr="YAGEO",
        status="READY", comment="3.09k 1% 0603",
        note="Exact MPN; 1,400 in stock (2026-11-12).",
    ),
    "RC0603FR-0710KL": dict(
        lcsc="C98220", mpn="RC0603FR-0710KL", mfr="YAGEO",
        status="READY", comment="10k 1% 0603",
        note="Exact MPN; 7,574,900 in stock (2026-11-12).",
    ),
    "RC0603FR-071KL": dict(
        lcsc="C22548", mpn="RC0603FR-071KL", mfr="YAGEO",
        status="READY", comment="1k 1% 0603",
        note="Exact MPN; 12,342,000 in stock (2026-11-12).",
    ),
    "RC0603FR-071K78L": dict(
        lcsc="C22849", mpn="0603WAF1781T5E", mfr="UNI-ROYAL",
        status="SUBSTITUTE", comment="1.78k 1% 0603",
        note="Exact 1.78k 1% 0603 alternate; YAGEO exact was 0 stock; 5,900 in stock (2026-11-12).",
    ),
    "RC0603FR-0747KL": dict(
        lcsc="C105579", mpn="RC0603FR-0747KL", mfr="YAGEO",
        status="READY", comment="47k 1% 0603",
        note="Exact MPN; 928,500 in stock (2026-11-12).",
    ),
    "RC0603FR-07470KL": dict(
        lcsc="C114622", mpn="RC0603FR-07470KL", mfr="YAGEO",
        status="READY", comment="470k 1% 0603",
        note="Exact MPN; 450,200 in stock (2026-11-12).",
    ),
    "RC0603FR-07150KL": dict(
        lcsc="C114660", mpn="RC0603FR-07150KL", mfr="YAGEO",
        status="READY", comment="150k 1% 0603",
        note="Exact MPN; 221,600 in stock (2026-11-12).",
    ),
    "RC0603FR-071ML": dict(
        lcsc="C105578", mpn="RC0603FR-071ML", mfr="YAGEO",
        status="READY", comment="1M 1% 0603",
        note="Exact MPN; 1,295,400 in stock (2026-11-12).",
    ),
    "RC0603FR-07300KL": dict(
        lcsc="C114667", mpn="RC0603FR-07300KL", mfr="YAGEO",
        status="READY", comment="300k 1% 0603",
        note="Exact MPN; 762,400 in stock (2026-11-12).",
    ),
    "RC0603FR-07100KL": dict(
        lcsc="C14675", mpn="RC0603FR-07100KL", mfr="YAGEO",
        status="READY", comment="100k 1% 0603",
        note="Exact MPN; 9,958,500 in stock (2026-11-12).",
    ),
    "RC0603FR-0768K1L": dict(
        lcsc="C25976", mpn="0603WAF6812T5E", mfr="UNI-ROYAL",
        status="SUBSTITUTE", comment="68.1k 1% 0603",
        note="Exact 68.1k 1% 0603 alternate; YAGEO exact was 0 stock; 15,700 in stock (2026-11-12).",
    ),
    "CRCW0603100RFKEAHP": dict(
        lcsc="C22775", mpn="0603WAF1000T5E", mfr="UNI-ROYAL",
        status="SUBSTITUTE", comment="100R 1% 0603",
        note="100 R 1% 0603 SMT Basic replaces the Vishay part; 2,042,600 in stock (2026-11-12).",
    ),
    "RC0603FR-075K1L": dict(
        lcsc="C105580", mpn="RC0603FR-075K1L", mfr="YAGEO",
        status="READY", comment="5.1k 1% 0603",
        note="Exact MPN; 5,352,600 in stock (2026-11-12).",
    ),
    "RC0603FR-0733RL": dict(
        lcsc="C108661", mpn="RC0603FR-0733RL", mfr="YAGEO",
        status="READY", comment="33R 1% 0603",
        note="Exact MPN; 2,595,800 in stock (2026-11-12).",
    ),
    "RC0603FR-07330RL": dict(
        lcsc="C105881", mpn="RC0603FR-07330RL", mfr="YAGEO",
        status="READY", comment="330R 1% 0603",
        note="Exact MPN; 5,410,800 in stock (2026-11-12).",
    ),
    "RC0603FR-072K2L": dict(
        lcsc="C4190", mpn="0603WAF2201T5E", mfr="UNI-ROYAL",
        status="SUBSTITUTE", comment="2.2k 1% 0603",
        note="2.2 k 1% 0603 SMT Basic replaces the YAGEO part; 2,042,600 in stock (2026-11-12).",
    ),
    "RC0603FR-075R1L": dict(
        lcsc="C114626", mpn="RC0603FR-075R1L", mfr="YAGEO",
        status="READY", comment="5.1R 1% 0603",
        note="Exact MPN; 331,200 in stock (2026-11-12).",
    ),

    # Diodes / transistors ------------------------------------------------
    "1N4148W": dict(
        lcsc="C81598", mpn="1N4148W", mfr="ST (Semtech)",
        status="READY", comment="1N4148W SOD-123",
        note="Same MPN, SMT Basic; 1,943,950 in stock (2026-11-12).",
    ),
    "BAS16WS": dict(
        lcsc="C5334441", mpn="BAS16WS-E3-18", mfr="Vishay",
        status="SUBSTITUTE", comment="BAS16WS SOD-323",
        note="75 V 250 mA SOD-323; 250 mA replaces the 300 mA reference; 1,920 in stock (2026-11-12).",
    ),
    "RBR3MM60BTFTR": dict(
        lcsc="C2962747", mpn="RBR3MM60BTFTR", mfr="ROHM",
        status="READY", comment="RBR3MM60 60V 3A SOD-123F",
        note="Exact MPN; 2,895 in stock (2026-11-12).",
    ),
    "APT1608SGC": dict(
        lcsc="", mpn="APT1608SGC", mfr="Kingbright",
        status="CONSIGN", comment="Green LED 0603",
        note="LCSC C5875754 is 0 stock. Consign one exact Kingbright part, or approve an in-stock green 0603 LED after checking Vf/brightness and the series resistor.",
    ),
    "DMP2035U-7": dict(
        lcsc="C110499", mpn="DMP2035U-7", mfr="Diodes Incorporated",
        status="READY", comment="DMP2035U-7 SOT-23",
        note="Exact MPN; 251,275 in stock (2026-11-12).",
    ),
    "2N7002": dict(
        lcsc="C8545", mpn="2N7002", mfr="JSCJ",
        status="READY", comment="2N7002 SOT-23",
        note="Same MPN, SMT Basic; 5,535,000 in stock (2026-11-12).",
    ),

    # Power / ICs ---------------------------------------------------------
    "BQ24074RGTR": dict(
        lcsc="C54313", mpn="BQ24074RGTR", mfr="Texas Instruments",
        status="READY", comment="BQ24074RGTR",
        note="Exact MPN; 4,294 in stock (2026-11-12).",
    ),
    "USBLC6-2SC6": dict(
        lcsc="C7519", mpn="USBLC6-2SC6", mfr="STMicroelectronics",
        status="READY", comment="USBLC6-2SC6",
        note="Exact MPN; 21,440 in stock (2026-11-12).",
    ),
    "TPS63070RNMR": dict(
        lcsc="C109322", mpn="TPS63070RNMR", mfr="Texas Instruments",
        status="READY", comment="TPS63070RNMR",
        note="Exact MPN; 9,987 in stock (2026-11-12).",
    ),
    "TPS22919DCKR": dict(
        lcsc="C2149796", mpn="TPS22919DCKR", mfr="Texas Instruments",
        status="READY", comment="TPS22919DCKR",
        note="Exact MPN; 17,875 in stock (2026-11-12).",
    ),
    "TCA9517ADGKR": dict(
        lcsc="C201698", mpn="TCA9517ADGKR", mfr="Texas Instruments",
        status="READY", comment="TCA9517ADGKR",
        note="Exact MPN; 18,323 in stock (2026-11-12).",
    ),
    "MCP1700T-3002E/TT": dict(
        lcsc="C62244", mpn="MCP1700T-3002E/TT", mfr="Microchip",
        status="READY", comment="MCP1700T-3002E/TT",
        note="Exact MPN; 6,729 in stock (2026-11-12).",
    ),
    "TPS61169DCKR": dict(
        lcsc="C71045", mpn="TPS61169DCKR", mfr="Texas Instruments",
        status="READY", comment="TPS61169DCKR",
        note="Exact MPN; 21,565 in stock (2026-11-12).",
    ),
    "DRV8837DSGR": dict(
        lcsc="C39159", mpn="DRV8837DSGR", mfr="Texas Instruments",
        status="READY", comment="DRV8837DSGR",
        note="Exact MPN; 67,290 in stock (2026-11-12).",
    ),
    "TMAG5231C1GQDBZR": dict(
        lcsc="C17310747", mpn="TMAG5231C1GQDBZR", mfr="Texas Instruments",
        status="READY", comment="TMAG5231C1GQDBZR",
        note="Exact MPN; 745 in stock (2026-11-12); enough for two boards.",
    ),
    "W25Q512JVEIM": dict(
        lcsc="C7389628", mpn="W25Q512JVEIQ", mfr="Winbond",
        status="SUBSTITUTE", comment="W25Q512JVEIQ",
        note="512 Mbit SPI 133 MHz WSON-8 6x8, 2.7-3.6 V; IQ suffix; 5,100 in stock (2026-11-12). Verify package/pinout in the JLC viewer.",
    ),
    "ESP32-P4-Module": dict(
        lcsc="", mpn="ESP32-P4-Module /SKU28101", mfr="Waveshare",
        status="CONSIGN", comment="Waveshare ESP32-P4 module V1.1",
        note="No LCSC/JLCPCB catalog match. Consign one Waveshare SKU28101 module; the PCB footprint is project-specific.",
    ),

    # Inductors / fuse ----------------------------------------------------
    "XFL4020-152ME": dict(
        lcsc="C3033018", mpn="XFL4020-152MEC", mfr="Coilcraft",
        status="SUBSTITUTE", comment="XFL4020-152MEC",
        note="1.5 uH 4x4 mm shielded, 9.1 A saturation; automotive-grade C suffix; 17,201 in stock (2026-11-12).",
    ),
    "LPS4018-103MRC": dict(
        lcsc="C6127589", mpn="LPS4018-103MRC", mfr="Coilcraft",
        status="READY", comment="LPS4018-103MRC",
        note="Exact MPN; 2,211 in stock (2026-11-12).",
    ),
    "045102.5MRL": dict(
        lcsc="C178979", mpn="045102.5MRL", mfr="Littelfuse",
        status="READY", comment="2.5A fuse",
        note="Exact MPN; 2,465 in stock (2026-11-12).",
    ),

    # Connectors / switches ----------------------------------------------
    "USB4105-GF-A": dict(
        lcsc="C3020560", mpn="USB4105-GF-A", mfr="Global Connector Technology",
        status="READY", comment="USB-C receptacle",
        note="Exact MPN; 14,825 in stock (2026-11-12).",
    ),
    "BM03B-ADHSS-GAN-ETB(HF)": dict(
        lcsc="", mpn="BM03B-ADHSS-GAN-ETB(HF)", mfr="JST",
        status="CONSIGN", comment="JST ADH 3-pin",
        note="No LCSC exact match. Consign one JST ADH 3-pin connector; verify the harness side before ordering.",
    ),
    "BM02B-ACHSS-GAN-ETF": dict(
        lcsc="C5118738", mpn="BM02B-ACHSS-GAN-ETF(LF)(SN)", mfr="JST",
        status="READY", comment="JST ACH 2-pin",
        note="LF/SN suffix of the same series; 9,255 in stock (2026-11-12).",
    ),
    "BM03B-ACHSS-GAN-ETF": dict(
        lcsc="C5118705", mpn="BM03B-ACHSS-GAN-ETF(LF)(SN)", mfr="JST",
        status="READY", comment="JST ACH 3-pin",
        note="LF/SN suffix of the same series; 719 in stock (2026-11-12).",
    ),
    "TSM-103-01-L-SH": dict(
        lcsc="C6291597", mpn="TSM-103-01-L-SH", mfr="Samtec",
        status="READY", comment="Samtec 1x3 header",
        note="Exact MPN; 333 in stock (2026-11-12).",
    ),
    "FH12-40S-0.5SH(55)": dict(
        lcsc="C202114", mpn="FH12-40S-0.5SH(55)", mfr="Hirose",
        status="READY", comment="FH12-40S FPC",
        note="Exact MPN; 11,246 in stock (2026-11-12).",
    ),
    "52271-0679": dict(
        lcsc="C293742", mpn="522710679", mfr="Molex",
        status="READY", comment="Molex 52271 FPC",
        note="Exact MPN (LCSC displays 522710679); 4,375 in stock (2026-11-12).",
    ),
    "U.FL-R-SMT-1(80)": dict(
        lcsc="C88374", mpn="U.FL-R-SMT-1(80)", mfr="Hirose",
        status="READY", comment="U.FL receptacle",
        note="Exact MPN; 210 in stock (2026-11-12).",
    ),
    "B3U-3000P": dict(
        lcsc="C963349", mpn="B3U-3000P", mfr="Omron",
        status="READY", comment="B3U-3000P switch",
        note="Exact MPN; 7,765 in stock (2026-11-12).",
    ),
    "SFW15R-1STE1LF": dict(
        lcsc="C3168538", mpn="SFW15R-1STE1LF", mfr="Amphenol",
        status="READY", comment="SFW15R FPC",
        note="Exact MPN; 6,577 in stock (2026-11-12).",
    ),
    "SM02B-SRSS-TB": dict(
        lcsc="C160402", mpn="SM02B-SRSS-TB(LF)(SN)", mfr="JST",
        status="READY", comment="SM02B-SRSS connector",
        note="LF/SN suffix of the same series; 51,930 in stock (2026-11-12).",
    ),
    "EVP0AFB65": dict(
        lcsc="", mpn="EVP0AFB65", mfr="Panasonic",
        status="CONSIGN", comment="Tactile switch 1.6N",
        note="LCSC C79183 is 0 stock. Consign 52 exact Panasonic switches, or approve alternate C390639 (1.6 N, 0.6 mm, 3x2.6 mm, 31,490 stock) after a footprint, height and feel check.",
    ),
    "JS102011SABN": dict(
        lcsc="C221660", mpn="JS102011SAQN", mfr="C&K",
        status="SUBSTITUTE", comment="JS102011SAQN switch",
        note="The PCB footprint is SW_SPDT_CK_JS102011SAQN; C221660 is the matching SAQN part. The SABN MPN has no LCSC listing; 2,328 in stock (2026-11-12).",
    ),
}

# Canonical comment per selected LCSC number, used when two source MPNs merge.
CANON = {
    "C15850": "10uF 25V X5R 0805",
    "C14663": "100nF 50V X7R 0603",
}


def clean_mpn(value: str) -> str:
    value = re.sub(
        r"\s*\((?:reference|final packaging suffix unconfirmed|exact suffix unselected|silicon lot unconfirmed)\)\s*",
        "",
        value,
    )
    value = value.replace(" /SKU28101", "").strip()
    return value


def natural_key(ref: str):
    m = re.match(r"([A-Za-z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def short_fp(fp: str) -> str:
    return fp.split(":", 1)[-1]


rows = [r for r in csv.DictReader(BOM.open(encoding="utf-8")) if r["board"] == "main"]
placed = []
excluded = []
for r in rows:
    if r["reference"] == "JP1" or r["reference"].startswith("TP"):
        excluded.append(r)
    else:
        placed.append(r)

missing = sorted({clean_mpn(r["manufacturer_part_number"]) for r in placed} - set(M))
if missing:
    raise SystemExit(f"Unmapped MPNs: {missing}")

# Build source-level groups, preserving one row per original MPN.
groups: OrderedDict[tuple, dict] = OrderedDict()
for r in placed:
    original = r["manufacturer_part_number"]
    key_mpn = clean_mpn(original)
    mapping = M[key_mpn]
    key = (key_mpn, mapping["lcsc"])
    if key not in groups:
        groups[key] = dict(
            original=original, clean=key_mpn, mapping=mapping,
            refs=[], footprint=r["footprint"], description=r["description"],
        )
    groups[key]["refs"].append(r["reference"])

for g in groups.values():
    g["refs"].sort(key=natural_key)

# Sourcing CSV -------------------------------------------------------------
with SOURCING.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "Designators", "Quantity", "Value", "Target Footprint",
        "Original MPN", "Manufacturer", "Manufacturer Part Number",
        "LCSC Part Number", "Assembly", "Status", "Notes",
    ])
    for g in groups.values():
        m = g["mapping"]
        assembly = "Consign" if m["status"] == "CONSIGN" else "SMT"
        w.writerow([
            ",".join(g["refs"]), len(g["refs"]), g["description"],
            short_fp(g["footprint"]), g["original"], m["mfr"], m["mpn"],
            m["lcsc"], assembly, m["status"], m["note"],
        ])
    for r in excluded:
        w.writerow([
            r["reference"], 1, r["description"], short_fp(r["footprint"]),
            r["manufacturer_part_number"], "", "", "", "Do not place",
            "EXCLUDED",
            "Test point / open solder jumper; copper only, not an assembly line.",
        ])

# JLCPCB BOM ---------------------------------------------------------------
bom_groups: OrderedDict[tuple, dict] = OrderedDict()
for g in groups.values():
    m = g["mapping"]
    key = (m["lcsc"] or f"CONSIGN:{m['mpn']}", g["footprint"])
    if key not in bom_groups:
        bom_groups[key] = dict(
            lcsc=m["lcsc"] or "CONSIGN",
            mpn=m["mpn"],
            comment=CANON.get(m["lcsc"], m["comment"]),
            footprint=g["footprint"],
            refs=[],
        )
    bom_groups[key]["refs"].extend(g["refs"])

for g in bom_groups.values():
    g["refs"].sort(key=natural_key)

with JLC_BOM.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "Manufacturer Part #"])
    for g in bom_groups.values():
        w.writerow([
            g["comment"], ",".join(g["refs"]), g["footprint"],
            g["lcsc"], g["mpn"],
        ])

all_refs = [r for g in bom_groups.values() for r in g["refs"]]
consign_refs = [r for g in bom_groups.values() if g["lcsc"] == "CONSIGN" for r in g["refs"]]
print(f"placed refs         {len(placed)}")
print(f"excluded refs       {len(excluded)}")
print(f"sourcing rows       {len(groups)}")
print(f"JLC BOM lines       {len(bom_groups)}")
print(f"JLC BOM refs        {len(all_refs)} unique {len(set(all_refs))}")
print(f"mapped refs         {len(all_refs) - len(consign_refs)}")
print(f"consign refs        {len(consign_refs)}")
print(f"consign designators {','.join(sorted(set(consign_refs), key=natural_key))}")
print(f"wrote {JLC_BOM}")
print(f"wrote {SOURCING}")
