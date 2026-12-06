#!/usr/bin/env python3
import os, json

p = os.path.expanduser("~/webcognita-faraim/pwa/faraim_corpus.json")
data = json.load(open(p, encoding="utf-8"))

ACS_MAP = {
    "61.3": "PA.I.A.K1 (Certificates & Documents)",
    "61.23": "PA.I.A.K3 (Medical Certificates)",
    "61.56": "PA.I.A.K1 (Flight Review)",
    "61.57": "PA.I.A.K2 (Recent Flight Experience)",
    "91.3": "PA.I.A.K1 (PIC Authority & Responsibility)",
    "91.103": "PA.I.D.K1 (Preflight Action)",
    "91.119": "PA.I.B.K1 (Minimum Safe Altitudes)",
    "91.151": "PA.I.D.K2 (VFR Fuel Requirements)",
    "91.155": "PA.I.C.K2 (Basic VFR Weather Minimums)",
    "91.157": "PA.I.E.K1 (Special VFR Weather Minimums)",
    "91.205": "PA.I.B.K2 (Required Instruments & Equipment)",
    "91.209": "PA.I.B.K2 (Aircraft Lights)",
    "107.15": "UA.V.A.K1 (Condition for Safe Operation)",
    "107.19": "UA.I.A.K2 (Remote PIC Responsibility)",
    "107.25": "UA.V.B.K2 (Operation from Moving Vehicle)",
    "107.29": "UA.II.B.K1 (Operation at Night)",
    "107.31": "UA.V.B.K1 (Visual Line of Sight)",
    "107.39": "UA.I.B.K2 (Operations Over Human Beings)",
    "107.41": "UA.II.A.K1 (Operation in Controlled Airspace)",
    "107.51": "UA.III.B.K1 (Operating Limitations & Weather)",
    "89.105": "UA.I.B.K4 (Remote Identification Requirement)"
}

tagged = 0
for rec in data["records"]:
    cite = rec.get("citation", "")
    for sec, acs in ACS_MAP.items():
        if f"§ {sec}" in cite or f" {sec} " in cite:
            rec["acs_task"] = acs
            tagged += 1
            break

json.dump(data, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"Enriched {tagged} regulatory records with FAA ACS Task codes.")
