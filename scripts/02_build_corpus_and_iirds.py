#!/usr/bin/env python3
"""
Webcognita LLC — Hierarchical FAR/AIM + Drone Parser & iiRDS Package Compiler
Outputs:
  1. ~/webcognita-faraim/pwa/faraim_corpus.json
  2. ~/webcognita-faraim/build/webcognita_faraim_v1.iirds
"""
import os, re, json, zipfile, datetime
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from xml.sax.saxutils import escape

BASE_DIR = os.path.expanduser("~/webcognita-faraim")
RAW_ECFR = os.path.join(BASE_DIR, "raw_ssot", "ecfr")
RAW_AIM = os.path.join(BASE_DIR, "raw_ssot", "aim")
PWA_OUT = os.path.join(BASE_DIR, "pwa", "faraim_corpus.json")
IIRDS_OUT = os.path.join(BASE_DIR, "build", "webcognita_faraim_v1.iirds")

PART_ROLES = {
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

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "header", "footer"):
            self.skip = True
        elif tag in ("p", "div", "h1", "h2", "h3", "h4", "li", "tr"):
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "header", "footer"):
            self.skip = False
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
    def get_text(self):
        raw = "".join(self.parts)
        return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", raw)).strip()

def clean_xml_text(elem):
    return re.sub(r"\s+", " ", "".join(elem.itertext())).strip()

def parse_ecfr_files():
    records = []
    for fname in sorted(os.listdir(RAW_ECFR)):
        if not fname.endswith(".xml"):
            continue
        fpath = os.path.join(RAW_ECFR, fname)
        title_num = "49" if "title49" in fname else "14"
        part_match = re.search(r"part_(\d+)", fname)
        part_num = part_match.group(1) if part_match else "0"
        roles = PART_ROLES.get(part_num, ["PAR"])

        tree = ET.parse(fpath)
        root = tree.getroot()
        for div8 in root.findall(".//DIV8"):
            sec_num = div8.attrib.get("N", "").strip()
            head_el = div8.find("HEAD")
            heading = clean_xml_text(head_el) if head_el is not None else f"§ {sec_num}"
            paragraphs = []
            for child in div8:
                if child.tag != "HEAD":
                    txt = clean_xml_text(child)
                    if txt:
                        paragraphs.append(txt)
            body = "\n\n".join(paragraphs)
            if not body:
                continue
            uid = f"cfr-{title_num}-{sec_num}".replace(" ", "_")
            records.append({
                "id": uid,
                "source": f"{title_num} CFR Part {part_num}",
                "citation": f"{title_num} CFR {heading}",
                "title": heading,
                "part": part_num,
                "roles": roles,
                "info_type": "RegulatoryMandate",
                "text": body
            })
    return records

def parse_aim_files():
    records = []
    for fname in sorted(os.listdir(RAW_AIM)):
        if not fname.startswith("chap") or not fname.endswith(".html"):
            continue
        fpath = os.path.join(RAW_AIM, fname)
        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            html = f.read()
        parser = TextExtractor()
        parser.feed(html)
        text = parser.get_text()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        heading = lines[0][:140]
        roles = ["UAG", "PAR", "IRA", "CAX"] if "chap11" in fname else ["PAR", "IRA", "CAX", "UAG"]
        uid = f"aim-{fname.replace('.html', '')}"
        records.append({
            "id": uid,
            "source": "FAA AIM",
            "citation": f"FAA AIM ({fname.replace('.html', '')})",
            "title": heading,
            "part": "AIM",
            "roles": roles,
            "info_type": "AdvisoryProcedure",
            "text": "\n\n".join(lines[1:])[:12000]
        })
    return records

def build_iirds_zip(records):
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rdf_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"',
        '         xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"',
        '         xmlns:iirds="http://iirds.tekom.de/iirds#"',
        '         xmlns:wc="https://webcognita.com/ns/aviation-iirds#">',
        '  <iirds:Package rdf:about="urn:webcognita:faraim:v1">',
        '    <iirds:title>Webcognita FAR/AIM + sUAS Intelligent Information Package</iirds:title>',
        f'    <iirds:dateOfCreation>{now_iso}</iirds:dateOfCreation>',
        '    <wc:publisher>Webcognita LLC</wc:publisher>',
        '  </iirds:Package>'
    ]

    with zipfile.ZipFile(IIRDS_OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for rec in records:
            rel_path = f"content/{rec['id']}.xhtml"
            xhtml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE html>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                f'<head><title>{escape(rec["citation"])}</title></head>\n'
                '<body>\n'
                f'  <h1>{escape(rec["citation"])}</h1>\n'
                f'  <p><strong>Roles:</strong> {escape(", ".join(rec["roles"]))}</p>\n'
                f'  <div>{escape(rec["text"]).replace(chr(10)+chr(10), "</p><p>")}</div>\n'
                '</body>\n</html>'
            )
            zf.writestr(rel_path, xhtml.encode("utf-8"))

            role_tags = "\n".join(
                f'    <wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_{r}"/>'
                for r in rec["roles"]
            )
            rdf_lines.extend([
                f'  <iirds:Topic rdf:about="urn:webcognita:topic:{escape(rec["id"])}">',
                f'    <iirds:title>{escape(rec["citation"])}</iirds:title>',
                f'    <iirds:has-source>{escape(rel_path)}</iirds:has-source>',
                f'    <wc:regulatorySource>{escape(rec["source"])}</wc:regulatorySource>',
                f'    <wc:informationType>{escape(rec["info_type"])}</wc:informationType>',
                role_tags,
                '  </iirds:Topic>'
            ])

        rdf_lines.append('</rdf:RDF>')
        zf.writestr("META-INF/metadata.rdf", "\n".join(rdf_lines).encode("utf-8"))

if __name__ == "__main__":
    cfr_recs = parse_ecfr_files()
    aim_recs = parse_aim_files()
    all_recs = cfr_recs + aim_recs

    with open(PWA_OUT, "w", encoding="utf-8") as f:
        json.dump({
            "brand": "Webcognita LLC",
            "version": "1.0.0",
            "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "count": len(all_recs),
            "records": all_recs
        }, f, ensure_ascii=False)

    build_iirds_zip(all_recs)
    print(f"Built {len(cfr_recs)} CFR sections + {len(aim_recs)} AIM topics = {len(all_recs)} total units.")
    print(f"  -> PWA JSON:      {PWA_OUT}")
    print(f"  -> iiRDS Archive: {IIRDS_OUT}")
