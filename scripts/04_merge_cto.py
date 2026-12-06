#!/usr/bin/env python3
import os, re, json, zipfile, datetime, subprocess
from xml.sax.saxutils import escape

BASE = os.path.expanduser("~/webcognita-faraim")
PDF_PATH = os.path.join(BASE, "raw_ssot", "cto", "cto_study_guide.pdf")
PWA_JSON = os.path.join(BASE, "pwa", "faraim_corpus.json")
IIRDS_OUT = os.path.join(BASE, "build", "webcognita_faraim_v1.iirds")

try:
    from pypdf import PdfReader
    pages = [p.extract_text() or "" for p in PdfReader(PDF_PATH).pages]
except ImportError:
    subprocess.run(["pdftotext", PDF_PATH, PDF_PATH + ".txt"], check=True)
    with open(PDF_PATH + ".txt", "r", encoding="utf-8", errors="ignore") as f:
        pages = f.read().split("\x0c")

cto_records = []
for idx, raw in enumerate(pages, 1):
    txt = re.sub(r"[ \t]+", " ", raw).strip()
    if len(txt) < 80:
        continue
    first = next((ln.strip() for ln in txt.splitlines() if len(ln.strip()) > 4), f"Page {idx}")
    cto_records.append({
        "id": f"cto-guide-p{idx:03d}",
        "source": "FAA CTO Study Guide (Bonus)",
        "citation": f"FAA CTO Study Guide — p.{idx} ({first[:70]})",
        "title": first[:120],
        "part": "CTO-65",
        "roles": ["CTO"],
        "info_type": "ATCQualificationGuide",
        "text": txt[:12000]
    })

with open(PWA_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

all_recs = [r for r in data["records"] if r.get("part") != "CTO-65"] + cto_records
data["records"], data["count"] = all_recs, len(all_recs)
data["generated_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
with open(PWA_JSON, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)

now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
rdf = ['<?xml version="1.0" encoding="UTF-8"?><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:iirds="http://iirds.tekom.de/iirds#" xmlns:wc="https://webcognita.com/ns/aviation-iirds#">', f'<iirds:Package rdf:about="urn:webcognita:faraim:v1"><iirds:title>Webcognita FAR/AIM + sUAS + CTO Package</iirds:title><iirds:dateOfCreation>{now_iso}</iirds:dateOfCreation></iirds:Package>']
with zipfile.ZipFile(IIRDS_OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for r in all_recs:
        rel = f"content/{r['id']}.xhtml"
        zf.writestr(rel, f'<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{escape(r["citation"])}</title></head><body><h1>{escape(r["citation"])}</h1><pre>{escape(r["text"])}</pre></body></html>'.encode("utf-8"))
        roles_xml = "".join(f'<wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_{x}"/>' for x in r["roles"])
        rdf.append(f'<iirds:Topic rdf:about="urn:webcognita:topic:{escape(r["id"])}"><iirds:title>{escape(r["citation"])}</iirds:title><iirds:has-source>{escape(rel)}</iirds:has-source><wc:informationType>{escape(r["info_type"])}</wc:informationType>{roles_xml}</iirds:Topic>')
    rdf.append('</rdf:RDF>')
    zf.writestr("META-INF/metadata.rdf", "\n".join(rdf).encode("utf-8"))

print(f"Added {len(cto_records)} CTO units. Total corpus: {len(all_recs)} units.")
