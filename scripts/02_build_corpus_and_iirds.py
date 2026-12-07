#!/usr/bin/env python3
"""
Webcognita LLC — Hierarchical FAR/AIM + sUAS + CTO iiRDS 1.3 DAG, SKOS & PROV-O Compiler
========================================================================================
Upgrades the 796-unit Aviation, sUAS & Control Tower Operator (CTO) SSoT into a normative
tekom iiRDS 1.3 Directed Acyclic Graph (DAG) uniting:
  1. Normative iiRDS v1.3 Topic Classes (`iirds#Concept`, `iirds#Reference`, `iirds#Task`)
     mapped deterministically from Curriculum-as-Code (`Pattern / Rule / Solve`).
  2. Directed Acyclic Graph (`DAG`) containment & prerequisite edges (`iirds:is-part-of`,
     `dcterms:isPartOf`, `dcterms:hasPart`, `dcterms:requires`) across 14 parent modules.
  3. Standalone Bilingual `W3C SKOS` (`en` + Norteño-Spanish `es-MX`) Aviation Ontology
     (`8` governed concept URIs) + FAA Airman Certification Standards (`wc:acsTask`).
  4. XML-validated (`ET.fromstring`) `content/*.xhtml` topics (`796/796`), per-topic
     `W3C PROV-O` (`prov:value`) SHA-256 receipts, and `iiRDS/H 1.3` container handover.
"""
from __future__ import annotations

import datetime
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Set, Tuple
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_ECFR = BASE_DIR / "raw_ssot" / "ecfr"
RAW_AIM = BASE_DIR / "raw_ssot" / "aim"
PWA_OUT = BASE_DIR / "pwa" / "faraim_corpus.json"
IIRDS_OUT = BASE_DIR / "build" / "webcognita_faraim_v1.iirds"
IIRDS_SPEC_VERSION = "1.3"

IIRDS_NS = "http://iirds.tekom.de/iirds#"
SKOS_NS = "http://www.w3.org/2004/02/skos/core#"
PROV_NS = "http://www.w3.org/ns/prov#"
DCTERMS_NS = "http://purl.org/dc/terms/"
WC_NS = "https://webcognita.com/ns/aviation-iirds#"
TOPIC_PREFIX = "urn:webcognita:topic:"

PART_ROLES: Dict[str, List[str]] = {
    "1": ["PAR", "IRA", "CAX", "UAG"],
    "43": ["PAR", "CAX"],
    "48": ["UAG"],
    "61": ["PAR", "IRA", "CAX"],
    "65": ["CTO", "CAX"],
    "68": ["PAR"],
    "71": ["PAR", "IRA", "CAX", "UAG"],
    "73": ["PAR", "IRA", "CAX", "UAG"],
    "89": ["UAG"],
    "91": ["PAR", "IRA", "CAX"],
    "97": ["IRA", "CAX"],
    "107": ["UAG"],
    "830": ["PAR", "IRA", "CAX", "UAG"],
}

MODULES: Dict[str, Dict[str, str]] = {
    "1": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-1",
        "title": "14 CFR Part 1 — Definitions and Abbreviations",
        "skos": "https://webcognita.com/skos/faa-definitions-airspace",
    },
    "43": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-43",
        "title": "14 CFR Part 43 — Maintenance, Preventive Maintenance, Rebuilding, and Alteration",
        "skos": "https://webcognita.com/skos/aircraft-maintenance-part43",
    },
    "48": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-48",
        "title": "14 CFR Part 48 — Registration and Marking Requirements for Small Unmanned Aircraft",
        "skos": "https://webcognita.com/skos/suas-part107-remote-id",
    },
    "61": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-61",
        "title": "14 CFR Part 61 — Certification: Pilots, Flight Instructors, and Ground Instructors",
        "skos": "https://webcognita.com/skos/airman-certification-part61",
    },
    "65": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-65",
        "title": "14 CFR Part 65 — Certification: Air Traffic Control Tower Operators & Airmen Other Than Flight Crewmembers",
        "skos": "https://webcognita.com/skos/atc-control-tower-cto-part65",
    },
    "68": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-68",
        "title": "14 CFR Part 68 — BasicMed Pilot Medical Qualification Requirements",
        "skos": "https://webcognita.com/skos/airman-certification-part61",
    },
    "71": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-71",
        "title": "14 CFR Part 71 — Designation of Class A, B, C, D, and E Airspace Areas",
        "skos": "https://webcognita.com/skos/faa-definitions-airspace",
    },
    "73": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-73",
        "title": "14 CFR Part 73 — Special Use Airspace (Restricted, Prohibited & Warning Areas)",
        "skos": "https://webcognita.com/skos/faa-definitions-airspace",
    },
    "89": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-89",
        "title": "14 CFR Part 89 — Remote Identification of Unmanned Aircraft",
        "skos": "https://webcognita.com/skos/suas-part107-remote-id",
    },
    "91": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-91",
        "title": "14 CFR Part 91 — General Operating and Flight Rules",
        "skos": "https://webcognita.com/skos/general-flight-rules-part91",
    },
    "97": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-97",
        "title": "14 CFR Part 97 — Standard Instrument Procedures (SIAP / IFR Minimums)",
        "skos": "https://webcognita.com/skos/instrument-procedures-ifr",
    },
    "107": {
        "uri": "urn:webcognita:faraim:module:14cfr-part-107",
        "title": "14 CFR Part 107 — Small Unmanned Aircraft Systems (sUAS)",
        "skos": "https://webcognita.com/skos/suas-part107-remote-id",
    },
    "830": {
        "uri": "urn:webcognita:faraim:module:49cfr-part-830",
        "title": "49 CFR Part 830 — NTSB Notification and Reporting of Aircraft Accidents or Incidents",
        "skos": "https://webcognita.com/skos/ntsb-incident-reporting-830",
    },
    "AIM": {
        "uri": "urn:webcognita:faraim:module:faa-aim",
        "title": "FAA Aeronautical Information Manual (AIM) — Official Airmen Guide",
        "skos": "https://webcognita.com/skos/general-flight-rules-part91",
    },
    "CTO-65": {
        "uri": "urn:webcognita:faraim:module:faa-cto-65",
        "title": "FAA Control Tower Operator (CTO) & Air Traffic Control Qualification Guide",
        "skos": "https://webcognita.com/skos/atc-control-tower-cto-part65",
    },
}

SKOS_CONCEPTS: List[Dict[str, Any]] = [
    {
        "uri": "https://webcognita.com/skos/faa-definitions-airspace",
        "en": "National Airspace System (NAS) Classifications, Special Use Airspace & Definitions (14 CFR Parts 1, 71, 73)",
        "es": "Clasificación del Espacio Aéreo Nacional (NAS), Uso Especial y Definiciones (14 CFR Partes 1, 71, 73)",
        "alt_en": ["Class Bravo Charlie Delta Echo", "Restricted Area", "Prohibited Area", "MOA", "Airspace"],
        "alt_es": ["Espacio Aéreo Controlado", "Área Restringida", "Definiciones Aeronáuticas"],
    },
    {
        "uri": "https://webcognita.com/skos/aircraft-maintenance-part43",
        "en": "Aircraft Maintenance, Preventive Maintenance, Inspections & Airworthiness Records (14 CFR Part 43)",
        "es": "Mantenimiento de Aeronaves, Inspecciones y Registros de Aeronavegabilidad (14 CFR Parte 43)",
        "alt_en": ["Return to Service", "Annual Inspection", "Preventive Maintenance", "Logbook Entry"],
        "alt_es": ["Mantenimiento Preventivo", "Aeronavegabilidad", "Inspección Anual"],
    },
    {
        "uri": "https://webcognita.com/skos/airman-certification-part61",
        "en": "Pilot Certification, Flight Review, Night Currency & BasicMed Medical Standards (14 CFR Parts 61 & 68)",
        "es": "Certificación de Pilotos, Revisión de Vuelo, Vigencia Nocturna y BasicMed (14 CFR Partes 61 y 68)",
        "alt_en": ["Flight Review 61.56", "Recent Flight Experience 61.57", "Medical Certificate 61.23", "BasicMed"],
        "alt_es": ["Licencia de Piloto", "Experiencia Reciente Nocturna", "Certificado Médico"],
    },
    {
        "uri": "https://webcognita.com/skos/atc-control-tower-cto-part65",
        "en": "Air Traffic Control Tower Operator (CTO) Certification, Facility Ratings & Runway Separation (14 CFR Part 65)",
        "es": "Certificación de Operador de Torre de Control (CTO), Habilitación y Separación ATC (14 CFR Parte 65)",
        "alt_en": ["Control Tower Operator", "65.31 Facility Rating", "65.45 Performance of Duties", "Light Gun Signals", "LUAW"],
        "alt_es": ["Torre de Control ATC", "Controlador de Tránsito Aéreo", "Señales Luminosas", "Separación de Pista"],
    },
    {
        "uri": "https://webcognita.com/skos/general-flight-rules-part91",
        "en": "General Operating and Flight Rules, VFR Weather Minimums, Fuel & Safe Altitudes (14 CFR Part 91)",
        "es": "Reglas Generales de Operación y Vuelo, Mínimos Meteorológicos VFR, Combustible y Altitudes (14 CFR Parte 91)",
        "alt_en": ["91.155 Basic VFR Weather", "91.157 Special VFR", "91.151 Fuel Reserve", "91.119 Minimum Safe Altitude", "91.103 Preflight"],
        "alt_es": ["Mínimos Meteorológicos VFR", "VFR Especial", "Reserva de Combustible", "Altitud Mínima Segura", "Prevuelo"],
    },
    {
        "uri": "https://webcognita.com/skos/instrument-procedures-ifr",
        "en": "Instrument Flight Rules (IFR), Alternate Minimums & Standard Instrument Approach Procedures (14 CFR Parts 91 & 97)",
        "es": "Reglas de Vuelo por Instrumentos (IFR), Alternos y Procedimientos de Aproximación (14 CFR Partes 91 y 97)",
        "alt_en": ["91.175 Takeoff and Landing under IFR", "91.167 IFR Fuel", "ILS Approach", "Holding Pattern"],
        "alt_es": ["Vuelo por Instrumentos IFR", "Aproximación por Instrumentos", "Aeropuerto Alterno"],
    },
    {
        "uri": "https://webcognita.com/skos/suas-part107-remote-id",
        "en": "Small Unmanned Aircraft Systems (sUAS), Night Operations, Remote ID & Registration (14 CFR Parts 48, 89, 107)",
        "es": "Sistemas de Aeronaves No Tripuladas (Drones / sUAS), Vuelo Nocturno e Identificación Remota (14 CFR Partes 48, 89, 107)",
        "alt_en": ["Part 107 Drone", "107.29 Night Anti-Collision Light", "107.51 400 Feet AGL", "89.105 Remote ID", "VLOS"],
        "alt_es": ["Drones Parte 107", "Vuelo Nocturno de Drones", "Identificación Remota", "Línea Visual VLOS"],
    },
    {
        "uri": "https://webcognita.com/skos/ntsb-incident-reporting-830",
        "en": "NTSB Immediate Notification and Aircraft Accident or Incident Reporting (49 CFR Part 830)",
        "es": "Notificación Inmediata a la NTSB y Reporte de Accidentes o Incidentes Aéreos (49 CFR Parte 830)",
        "alt_en": ["830.5 Immediate Notification", "830.15 Accident Report", "Preservation of Wreckage"],
        "alt_es": ["Notificación de Accidente Aéreo", "Reporte NTSB", "Incidente de Aviación"],
    },
]


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: List[str] = []
        self.skip = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style", "nav", "header", "footer"):
            self.skip = True
        elif tag in ("p", "div", "h1", "h2", "h3", "h4", "li", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "header", "footer"):
            self.skip = False

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self.parts)
        return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", raw)).strip()


def clean_xml_text(elem: ET.Element) -> str:
    return re.sub(r"\s+", " ", "".join(elem.itertext())).strip()


def parse_ecfr_files() -> List[Dict[str, Any]]:
    if not RAW_ECFR.is_dir():
        return []
    records: List[Dict[str, Any]] = []
    for fname in sorted(os.listdir(RAW_ECFR)):
        if not fname.endswith(".xml"):
            continue
        fpath = RAW_ECFR / fname
        title_num = "49" if "title49" in fname else "14"
        part_match = re.search(r"part_(\d+)", fname)
        part_num = part_match.group(1) if part_match else "0"
        roles = PART_ROLES.get(part_num, ["PAR"])
        tree = ET.parse(fpath)
        for div8 in tree.getroot().findall(".//DIV8"):
            sec_num = div8.attrib.get("N", "").strip()
            head_el = div8.find("HEAD")
            heading = clean_xml_text(head_el) if head_el is not None else f"§ {sec_num}"
            paragraphs = [clean_xml_text(c) for c in div8 if c.tag != "HEAD" and clean_xml_text(c)]
            body = "\n\n".join(paragraphs)
            if not body:
                continue
            uid = f"cfr-{title_num}-{sec_num}".replace(" ", "_")
            records.append(
                {
                    "id": uid,
                    "source": f"{title_num} CFR Part {part_num}",
                    "citation": f"{title_num} CFR {heading}",
                    "title": heading,
                    "part": part_num,
                    "roles": roles,
                    "info_type": "RegulatoryMandate",
                    "text": body,
                }
            )
    return records


def parse_aim_files() -> List[Dict[str, Any]]:
    if not RAW_AIM.is_dir():
        return []
    records: List[Dict[str, Any]] = []
    for fname in sorted(os.listdir(RAW_AIM)):
        if not fname.startswith("chap") or not fname.endswith(".html"):
            continue
        html = (RAW_AIM / fname).read_text(encoding="utf-8", errors="ignore")
        parser = TextExtractor()
        parser.feed(html)
        lines = [ln.strip() for ln in parser.get_text().splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        roles = ["UAG", "PAR", "IRA", "CAX"] if "chap11" in fname else ["PAR", "IRA", "CAX", "UAG"]
        uid = f"aim-{fname.replace('.html', '')}"
        records.append(
            {
                "id": uid,
                "source": "FAA AIM",
                "citation": f"FAA AIM ({fname.replace('.html', '')})",
                "title": lines[0][:140],
                "part": "AIM",
                "roles": roles,
                "info_type": "AdvisoryProcedure",
                "text": "\n\n".join(lines[1:])[:12000],
            }
        )
    return records


def classify_cac_and_iirds(rec: Dict[str, Any]) -> Tuple[str, str]:
    """Deterministically maps FAR/AIM/sUAS/CTO units onto CaC (Pattern/Rule/Solve) and normative iiRDS 1.3 classes."""
    part = str(rec.get("part", ""))
    it = rec.get("info_type", "RegulatoryMandate")
    title_l = str(rec.get("title", "")).lower()
    cite_l = str(rec.get("citation", "")).lower()
    rid = rec["id"]

    if part == "1" or rid.endswith((".1", ".3")) and any(
        k in title_l for k in ("definition", "abbreviation", "applicability", "general", "scope")
    ):
        return "Pattern", "Concept"

    if it == "ATCQualificationGuide":
        if any(
            k in title_l or k in cite_l
            for k in ("procedure", "clearance", "phraseology", "instruction", "operation", "signal", "emergency", "check")
        ):
            return "Solve", "Task"
        if any(k in title_l or k in cite_l for k in ("minimum", "separation", "requirement", "rule", "standard", "limit")):
            return "Rule", "Reference"
        return "Pattern", "Concept"

    if it == "AdvisoryProcedure":
        return "Solve", "Task"

    # 14 / 49 CFR sections
    if any(
        k in title_l
        for k in ("definition", "applicability", "scope", "general", "classification", "designation", "overview")
    ):
        return "Pattern", "Concept"
    if any(
        k in title_l
        for k in (
            "application",
            "notification",
            "reporting",
            "preflight",
            "flight review",
            "recent flight experience",
            "waiver",
            "inspection",
            "logbook",
            "record",
            "check",
            "test",
            "procedure",
            "registration",
        )
    ):
        return "Solve", "Task"
    return "Rule", "Reference"


def enrich_records_as_dag(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Enriches all 796 units with normative iiRDS 1.3 classes, acyclic DAG relations, SKOS URIs & PROV-O SHA-256."""
    id_order = {r["id"]: idx for idx, r in enumerate(records)}
    valid_ids: Set[str] = set(id_order.keys())

    # Map bare section number (e.g., "91.155", "107.29", "830.5") -> canonical id
    sec_to_id: Dict[str, str] = {}
    for r in records:
        m = re.match(r"^cfr-(?:14|49)-(.+)$", r["id"])
        if m:
            sec_to_id[m.group(1)] = r["id"]

    # Foundational Part anchors
    part_anchors: Dict[str, List[str]] = {}
    for p_key in MODULES:
        anchors: List[str] = []
        for suffix in ("1", "3", "11", "31"):
            cand = sec_to_id.get(f"{p_key}.{suffix}")
            if cand:
                anchors.append(cand)
                break
        part_anchors[p_key] = anchors

    sec_ref_re = re.compile(r"§+\s*(\d{1,3}\.\d+[a-zA-Z0-9\-]*)")

    for idx, r in enumerate(records):
        rid = r["id"]
        part = str(r.get("part", "91"))
        mod_key = part if part in MODULES else "91"
        mod_cfg = MODULES[mod_key]

        archetype, iirds_cls = classify_cac_and_iirds(r)
        r["cac_archetype"] = archetype
        r["iirds_type"] = iirds_cls

        # Assign governed W3C SKOS concepts
        skos_list = [mod_cfg["skos"]]
        roles = set(r.get("roles") or [])
        txt_low = r["text"].lower()
        if "IRA" in roles and ("ifr" in txt_low or "instrument" in txt_low):
            skos_list.append("https://webcognita.com/skos/instrument-procedures-ifr")
        if "UAG" in roles and part in ("89", "107", "48"):
            skos_list.append("https://webcognita.com/skos/suas-part107-remote-id")
        if "CTO" in roles or "air traffic" in txt_low or "control tower" in txt_low:
            skos_list.append("https://webcognita.com/skos/atc-control-tower-cto-part65")
        if "airspace" in txt_low or "class b" in txt_low or "class c" in txt_low or "class d" in txt_low:
            skos_list.append("https://webcognita.com/skos/faa-definitions-airspace")
        r["skos_concepts"] = list(dict.fromkeys(skos_list))

        # Build acyclic `requires` prerequisite edges (strictly pointing to earlier index nodes -> 0 cycles)
        reqs: List[str] = []
        for m in sec_ref_re.finditer(r["text"]):
            cand = sec_to_id.get(m.group(1))
            if cand and cand in valid_ids and cand != rid and id_order[cand] < idx:
                reqs.append(cand)

        # Ground CTO Study Guide units in 14 CFR Part 65 Subpart B statutory rules
        if part == "CTO-65":
            for cto_sec in ("65.31", "65.35", "65.37", "65.45"):
                cand = sec_to_id.get(cto_sec)
                if cand and id_order[cand] < idx:
                    reqs.append(cand)
            if "weather" in txt_low or "visibility" in txt_low or "ceiling" in txt_low:
                cand91 = sec_to_id.get("91.155")
                if cand91 and id_order[cand91] < idx:
                    reqs.append(cand91)

        # Fallback to Part Applicability/Scope anchor or 14 CFR § 1.1 General Definitions
        if not reqs:
            for anc in part_anchors.get(mod_key, []):
                if anc != rid and id_order[anc] < idx:
                    reqs.append(anc)
            if not reqs and "cfr-14-1.1" in valid_ids and rid != "cfr-14-1.1" and id_order["cfr-14-1.1"] < idx:
                reqs.append("cfr-14-1.1")

        r["relations"] = {
            "is_part_of": mod_cfg["uri"],
            "requires": list(dict.fromkeys(reqs))[:4],
        }
        canonical_payload = f"{rid}|{r['citation']}|{iirds_cls}|{r['text']}".encode("utf-8")
        r["prov_sha256"] = hashlib.sha256(canonical_payload).hexdigest()

    return records


def render_topic_xhtml5(rec: Dict[str, Any]) -> bytes:
    """Renders strict XML-valid XHTML5 (`>= 9:1` contrast) and verifies via ET.fromstring."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", rec["text"]) if p.strip()]
    if not paras:
        paras = [rec["text"].strip()]
    body_paras = "\n".join(f"    <p>{escape(p)}</p>" for p in paras)
    reqs = (rec.get("relations") or {}).get("requires") or []
    req_line = (
        f'  <p><strong>DAG Prerequisites:</strong> <code>{escape(", ".join(reqs))}</code></p>\n'
        if reqs
        else ""
    )
    xhtml_str = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en" lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        f'  <title>{escape(rec["citation"])} &#8212; Webcognita FAR/AIM iiRDS 1.3</title>\n'
        '  <style type="text/css">body{font-family:system-ui,sans-serif;background:#FFFFFF;color:#0B1D3A;line-height:1.5;margin:1.5rem;}code{background:#F4F7FB;color:#0B1D3A;padding:0.1rem 0.3rem;}</style>\n'
        "</head>\n"
        "<body>\n"
        "  <main>\n"
        f'    <h1>{escape(rec["citation"])}</h1>\n'
        f'    <p><strong>iiRDS Type:</strong> <code>iirds:{escape(rec["iirds_type"])}</code> ({escape(rec["cac_archetype"])}) &#8226; '
        f'<strong>Source:</strong> {escape(rec["source"])} &#8226; '
        f'<strong>Roles:</strong> {escape(", ".join(rec["roles"]))}</p>\n'
        f"{req_line}"
        "    <section>\n"
        f"{body_paras}\n"
        "    </section>\n"
        "  </main>\n"
        "</body>\n"
        "</html>\n"
    )
    raw = xhtml_str.encode("utf-8")
    ET.fromstring(raw)
    return raw


def build_iirds_zip(records: List[Dict[str, Any]], active_modules: List[Dict[str, Any]], now_iso: str) -> None:
    IIRDS_OUT.parent.mkdir(parents=True, exist_ok=True)
    rdf_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"',
        '         xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"',
        f'         xmlns:skos="{SKOS_NS}"',
        f'         xmlns:iirds="{IIRDS_NS}"',
        f'         xmlns:dcterms="{DCTERMS_NS}"',
        f'         xmlns:prov="{PROV_NS}"',
        f'         xmlns:wc="{WC_NS}">',
        '  <iirds:Package rdf:about="urn:webcognita:faraim:v1.3">',
        '    <iirds:title>Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package</iirds:title>',
        f'    <iirds:iiRDSVersion>{IIRDS_SPEC_VERSION}</iirds:iiRDSVersion>',
        f'    <iirds:dateOfCreation>{now_iso}</iirds:dateOfCreation>',
        '    <dcterms:creator>Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6 | City of Yuma #SERV-053311-12-2026)</dcterms:creator>',
        '    <wc:publisher>Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6)</wc:publisher>',
        f'    <wc:totalTopicNodes>{len(records)}</wc:totalTopicNodes>',
        '  </iirds:Package>',
    ]
    jsonld_graph: List[Dict[str, Any]] = [
        {
            "@id": "urn:webcognita:faraim:v1.3",
            "@type": "iirds:Package",
            "iirds:title": "Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package",
            "iirds:iiRDSVersion": IIRDS_SPEC_VERSION,
            "iirds:dateOfCreation": now_iso,
            "dcterms:creator": "Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6 | City of Yuma #SERV-053311-12-2026)",
            "wc:publisher": "Webcognita LLC",
            "wc:totalTopicNodes": len(records),
        }
    ]

    # 1. Emit Standalone Bilingual W3C SKOS Concepts (en + Norteño-Spanish es-MX)
    for sc in SKOS_CONCEPTS:
        rdf_lines.append(f'  <skos:Concept rdf:about="{escape(sc["uri"])}">')
        rdf_lines.append(f'    <skos:prefLabel xml:lang="en">{escape(sc["en"])}</skos:prefLabel>')
        rdf_lines.append(f'    <skos:prefLabel xml:lang="es-MX">{escape(sc["es"])}</skos:prefLabel>')
        for a_en in sc.get("alt_en", []):
            rdf_lines.append(f'    <skos:altLabel xml:lang="en">{escape(a_en)}</skos:altLabel>')
        for a_es in sc.get("alt_es", []):
            rdf_lines.append(f'    <skos:altLabel xml:lang="es-MX">{escape(a_es)}</skos:altLabel>')
        rdf_lines.append("  </skos:Concept>")

        jsonld_graph.append(
            {
                "@id": sc["uri"],
                "@type": "skos:Concept",
                "skos:prefLabel": [
                    {"@value": sc["en"], "@language": "en"},
                    {"@value": sc["es"], "@language": "es-MX"},
                ],
                "skos:altLabel": [
                    *[{"@value": a, "@language": "en"} for a in sc.get("alt_en", [])],
                    *[{"@value": a, "@language": "es-MX"} for a in sc.get("alt_es", [])],
                ],
            }
        )

    # 2. Emit Parent Module Concept Containers (`dcterms:hasPart` DAG roots)
    for mod in active_modules:
        rdf_lines.extend(
            [
                f'  <iirds:Topic rdf:about="{escape(mod["uri"])}">',
                f'    <iirds:title>{escape(mod["title"])}</iirds:title>',
                f'    <iirds:has-topic-type rdf:resource="{IIRDS_NS}Concept"/>',
                f'    <iirds:relates-to-concept rdf:resource="{escape(mod["skos_concept"])}"/>',
            ]
        )
        for cid in mod["member_ids"]:
            rdf_lines.append(f'    <dcterms:hasPart rdf:resource="{escape(TOPIC_PREFIX + cid)}"/>')
        rdf_lines.append("  </iirds:Topic>")

        jsonld_graph.append(
            {
                "@id": mod["uri"],
                "@type": "iirds:Topic",
                "iirds:title": mod["title"],
                "iirds:has-topic-type": f"{IIRDS_NS}Concept",
                "wc:cacArchetype": "Pattern",
                "iirds:relates-to-concept": [mod["skos_concept"]],
                "dcterms:hasPart": [f"{TOPIC_PREFIX}{cid}" for cid in mod["member_ids"]],
            }
        )

    checksums: Dict[str, str] = {}
    with zipfile.ZipFile(IIRDS_OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", b"application/iirds+zip", compress_type=zipfile.ZIP_STORED)

        for rec in records:
            rel_path = f"content/{rec['id']}.xhtml"
            xhtml_bytes = render_topic_xhtml5(rec)
            zf.writestr(rel_path, xhtml_bytes)
            xhtml_sha = hashlib.sha256(xhtml_bytes).hexdigest()
            checksums[rel_path] = xhtml_sha

            topic_iri = f"{TOPIC_PREFIX}{rec['id']}"
            iirds_cls = rec["iirds_type"]
            rels = rec["relations"]
            rdf_lines.extend(
                [
                    f'  <iirds:Topic rdf:about="{escape(topic_iri)}">',
                    f'    <iirds:title>{escape(rec["citation"])}</iirds:title>',
                    f'    <skos:prefLabel xml:lang="en">{escape(rec["citation"])}</skos:prefLabel>',
                    f'    <iirds:has-topic-type rdf:resource="{IIRDS_NS}{escape(iirds_cls)}"/>',
                    f'    <iirds:has-source>{escape(rel_path)}</iirds:has-source>',
                    f'    <wc:regulatorySource>{escape(rec["source"])}</wc:regulatorySource>',
                    f'    <wc:informationType>{escape(rec["info_type"])}</wc:informationType>',
                    f'    <wc:cacArchetype>{escape(rec["cac_archetype"])}</wc:cacArchetype>',
                    f'    <iirds:is-part-of rdf:resource="{escape(rels["is_part_of"])}"/>',
                    f'    <dcterms:isPartOf rdf:resource="{escape(rels["is_part_of"])}"/>',
                    f'    <prov:value>sha256:{rec["prov_sha256"]}</prov:value>',
                ]
            )
            if rec.get("acs_task"):
                rdf_lines.append(f'    <wc:acsTask>{escape(rec["acs_task"])}</wc:acsTask>')
            for req_id in rels.get("requires", []):
                rdf_lines.append(f'    <dcterms:requires rdf:resource="{escape(TOPIC_PREFIX + req_id)}"/>')
            for sk_uri in rec.get("skos_concepts", []):
                rdf_lines.append(f'    <iirds:relates-to-concept rdf:resource="{escape(sk_uri)}"/>')
            for r_code in rec["roles"]:
                rdf_lines.append(f'    <wc:applicableCertificateRole rdf:resource="{WC_NS}Role_{escape(r_code)}"/>')
            rdf_lines.append("  </iirds:Topic>")

            j_node: Dict[str, Any] = {
                "@id": topic_iri,
                "@type": "iirds:Topic",
                "iirds:title": rec["citation"],
                "skos:prefLabel": {"@value": rec["citation"], "@language": "en"},
                "iirds:has-topic-type": f"iirds:{iirds_cls}",
                "iirds:has-source": rel_path,
                "wc:regulatorySource": rec["source"],
                "wc:informationType": rec["info_type"],
                "wc:cacArchetype": rec["cac_archetype"],
                "iirds:is-part-of": rels["is_part_of"],
                "dcterms:requires": [f"{TOPIC_PREFIX}{req_id}" for req_id in rels.get("requires", [])],
                "iirds:relates-to-concept": rec.get("skos_concepts", []),
                "wc:applicableCertificateRole": [f"wc:Role_{r_code}" for r_code in rec["roles"]],
                "prov:value": f"sha256:{rec['prov_sha256']}",
            }
            if rec.get("acs_task"):
                j_node["wc:acsTask"] = rec["acs_task"]
            jsonld_graph.append(j_node)

        rdf_lines.append("</rdf:RDF>")
        rdf_bytes = ("\n".join(rdf_lines) + "\n").encode("utf-8")
        ET.fromstring(rdf_bytes)
        zf.writestr("META-INF/metadata.rdf", rdf_bytes)
        checksums["META-INF/metadata.rdf"] = hashlib.sha256(rdf_bytes).hexdigest()

        jld_bytes = (
            json.dumps(
                {
                    "@context": {
                        "iirds": IIRDS_NS,
                        "skos": SKOS_NS,
                        "dcterms": DCTERMS_NS,
                        "prov": PROV_NS,
                        "wc": WC_NS,
                    },
                    "@graph": jsonld_graph,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        ).encode("utf-8")
        zf.writestr("META-INF/metadata.jsonld", jld_bytes)
        checksums["META-INF/metadata.jsonld"] = hashlib.sha256(jld_bytes).hexdigest()

        dag_edge_count = sum(1 + len(r["relations"].get("requires", [])) for r in records)
        handover_bytes = (
            json.dumps(
                {
                    "standard": "iiRDS/H 1.3 Handover Manifest",
                    "generated_utc": now_iso,
                    "package_iri": "urn:webcognita:faraim:v1.3",
                    "graph_metrics": {
                        "topic_units": len(records),
                        "module_containers": len(active_modules),
                        "skos_concepts_bilingual_en_es_mx": len(SKOS_CONCEPTS),
                        "dag_edges_total": dag_edge_count,
                    },
                    "files": checksums,
                },
                indent=2,
            )
            + "\n"
        ).encode("utf-8")
        zf.writestr("META-INF/handover-sha256.json", handover_bytes)

    pkg_sha = hashlib.sha256(IIRDS_OUT.read_bytes()).hexdigest()
    Path(str(IIRDS_OUT) + ".sha256").write_text(f"{pkg_sha}  {IIRDS_OUT.name}\n", encoding="utf-8")


def main() -> None:
    existing_list: List[Dict[str, Any]] = []
    existing_by_id: Dict[str, Dict[str, Any]] = {}
    if PWA_OUT.is_file():
        for r in json.loads(PWA_OUT.read_text(encoding="utf-8")).get("records", []):
            clean_r = {
                "id": r["id"],
                "source": r["source"],
                "citation": r["citation"],
                "title": r.get("title", r["citation"]),
                "part": str(r.get("part", "91")),
                "roles": r.get("roles", ["PAR"]),
                "info_type": r.get("info_type", "RegulatoryMandate"),
                "text": r["text"],
            }
            if r.get("acs_task"):
                clean_r["acs_task"] = r["acs_task"]
            existing_list.append(clean_r)
            existing_by_id[clean_r["id"]] = clean_r

    cfr_recs = parse_ecfr_files()
    aim_recs = parse_aim_files()
    if cfr_recs or aim_recs:
        merged = {r["id"]: r for r in (cfr_recs + aim_recs)}
        for k, v in existing_by_id.items():
            if k not in merged:
                merged[k] = v
            elif "acs_task" in v:
                merged[k]["acs_task"] = v["acs_task"]
        base_recs = list(merged.values())
    else:
        base_recs = existing_list

    all_recs = enrich_records_as_dag(base_recs)
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    mod_members: Dict[str, List[str]] = {}
    for r in all_recs:
        p = str(r.get("part", "91"))
        m_key = p if p in MODULES else "91"
        mod_members.setdefault(m_key, []).append(r["id"])

    active_modules = [
        {
            "part": m_key,
            "uri": m_cfg["uri"],
            "title": m_cfg["title"],
            "iirds_type": "Concept",
            "cac_archetype": "Pattern",
            "skos_concept": m_cfg["skos"],
            "topic_count": len(mod_members[m_key]),
            "member_ids": mod_members[m_key],
        }
        for m_key, m_cfg in MODULES.items()
        if mod_members.get(m_key)
    ]

    PWA_OUT.parent.mkdir(parents=True, exist_ok=True)
    PWA_OUT.write_text(
        json.dumps(
            {
                "brand": "Webcognita LLC",
                "iirds_version": IIRDS_SPEC_VERSION,
                "version": "1.3.0",
                "generated_utc": now_iso,
                "source": "Webcognita LLC FAR/AIM + sUAS + CTO SSoT (Normative iiRDS 1.3 DAG + W3C SKOS en/es-MX + W3C PROV-O)",
                "count": len(all_recs),
                "skos_concepts": SKOS_CONCEPTS,
                "modules": [{k: v for k, v in m.items() if k != "member_ids"} for m in active_modules],
                "records": all_recs,
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    build_iirds_zip(all_recs, active_modules, now_iso)
    print(
        f"Built iiRDS {IIRDS_SPEC_VERSION} DAG package: {len(all_recs)} units, "
        f"{len(active_modules)} modules, {len(SKOS_CONCEPTS)} bilingual SKOS concepts -> {IIRDS_OUT}"
    )


if __name__ == "__main__":
    main()
