#!/usr/bin/env python3
"""
Webcognita LLC — Hierarchical FAR/AIM + sUAS + CTO Parser & iiRDS 1.3 Compiler
Outputs:
1. ~/webcognita-faraim/pwa/faraim_corpus.json
2. ~/webcognita-faraim/build/webcognita_faraim_v1.iirds (+ .sha256)
"""
import os, re, json, zipfile, hashlib, datetime
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from xml.sax.saxutils import escape

BASE_DIR = os.path.expanduser("~/webcognita-faraim")
RAW_ECFR = os.path.join(BASE_DIR, "raw_ssot", "ecfr")
RAW_AIM = os.path.join(BASE_DIR, "raw_ssot", "aim")
PWA_OUT = os.path.join(BASE_DIR, "pwa", "faraim_corpus.json")
IIRDS_OUT = os.path.join(BASE_DIR, "build", "webcognita_faraim_v1.iirds")
IIRDS_SPEC_VERSION = "1.3"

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
        for div8 in tree.getroot().findall(".//DIV8"):
            sec_num = div8.attrib.get("N", "").strip()
            head_el = div8.find("HEAD")
            heading = clean_xml_text(head_el) if head_el is not None else f"§ {sec_num}"
            paragraphs = [clean_xml_text(c) for c in div8 if c.tag != "HEAD" and clean_xml_text(c)]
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
        with open(os.path.join(RAW_AIM, fname), "r", encoding="utf-8", errors="ignore") as f:
            html = f.read()
        parser = TextExtractor()
        parser.feed(html)
        lines = [ln.strip() for ln in parser.get_text().splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        roles = ["UAG", "PAR", "IRA", "CAX"] if "chap11" in fname else ["PAR", "IRA", "CAX", "UAG"]
        uid = f"aim-{fname.replace('.html', '')}"
        records.append({
            "id": uid,
            "source": "FAA AIM",
            "citation": f"FAA AIM ({fname.replace('.html', '')})",
            "title": lines[0][:140],
            "part": "AIM",
            "roles": roles,
            "info_type": "AdvisoryProcedure",
            "text": "\n\n".join(lines[1:])[:12000]
        })
    return records

def build_iirds_zip(records):
    os.makedirs(os.path.dirname(IIRDS_OUT), exist_ok=True)
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rdf_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"',
        '         xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"',
        '         xmlns:skos="http://www.w3.org/2004/02/skos/core#"',
        '         xmlns:iirds="http://iirds.tekom.de/iirds#"',
        '         xmlns:wc="https://webcognita.com/ns/aviation-iirds#">',
        '  <iirds:Package rdf:about="urn:webcognita:faraim:v1.3">',
        '    <iirds:title>Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package</iirds:title>',
        f'    <iirds:iiRDSVersion>{IIRDS_SPEC_VERSION}</iirds:iiRDSVersion>',
        f'    <iirds:dateOfCreation>{now_iso}</iirds:dateOfCreation>',
        '    <wc:publisher>Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6)</wc:publisher>',
        '  </iirds:Package>'
    ]
    jsonld_graph = [{
        "@id": "urn:webcognita:faraim:v1.3",
        "@type": "iirds:Package",
        "iirds:title": "Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package",
        "iirds:iiRDSVersion": IIRDS_SPEC_VERSION,
        "iirds:dateOfCreation": now_iso,
        "wc:publisher": "Webcognita LLC"
    }]
    checksums = {}

    with zipfile.ZipFile(IIRDS_OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        # Mandatory iiRDS rule #1: uncompressed 'mimetype' as first ZIP entry
        zf.writestr("mimetype", b"application/iirds+zip", compress_type=zipfile.ZIP_STORED)

        for rec in records:
            rel_path = f"content/{rec['id']}.xhtml"
            xhtml_bytes = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE html>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                f'<head><title>{escape(rec["citation"])}</title></head>\n'
                '<body>\n'
                f'  <h1>{escape(rec["citation"])}</h1>\n'
                f'  <p><strong>Roles:</strong> {escape(", ".join(rec["roles"]))}</p>\n'
                f'  <div>{escape(rec["text"]).replace(chr(10)+chr(10), "</p><p>")}</div>\n'
                '</body>\n</html>'
            ).encode("utf-8")
            zf.writestr(rel_path, xhtml_bytes)
            checksums[rel_path] = hashlib.sha256(xhtml_bytes).hexdigest()

            topic_iri = f"urn:webcognita:topic:{rec['id']}"
            role_tags = "\n".join(
                f'    <wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_{r}"/>'
                for r in rec["roles"]
            )
            rdf_lines.extend([
                f'  <iirds:Topic rdf:about="{escape(topic_iri)}">',
                f'    <iirds:title>{escape(rec["citation"])}</iirds:title>',
                f'    <skos:prefLabel xml:lang="en">{escape(rec["citation"])}</skos:prefLabel>',
                f'    <iirds:has-source>{escape(rel_path)}</iirds:has-source>',
                f'    <wc:regulatorySource>{escape(rec["source"])}</wc:regulatorySource>',
                f'    <wc:informationType>{escape(rec["info_type"])}</wc:informationType>',
                role_tags,
                '  </iirds:Topic>'
            ])
            jsonld_graph.append({
                "@id": topic_iri,
                "@type": "iirds:Topic",
                "iirds:title": rec["citation"],
                "skos:prefLabel": {"@value": rec["citation"], "@language": "en"},
                "iirds:has-source": rel_path,
                "wc:regulatorySource": rec["source"],
                "wc:informationType": rec["info_type"],
                "wc:applicableCertificateRole": [f"wc:Role_{r}" for r in rec["roles"]]
            })

        rdf_lines.append('</rdf:RDF>')
        rdf_bytes = "\n".join(rdf_lines).encode("utf-8")
        zf.writestr("META-INF/metadata.rdf", rdf_bytes)
        checksums["META-INF/metadata.rdf"] = hashlib.sha256(rdf_bytes).hexdigest()

        jld_bytes = json.dumps({
            "@context": {
                "iirds": "http://iirds.tekom.de/iirds#",
                "skos": "http://www.w3.org/2004/02/skos/core#",
                "wc": "https://webcognita.com/ns/aviation-iirds#"
            },
            "@graph": jsonld_graph
        }, indent=2, ensure_ascii=False).encode("utf-8")
        zf.writestr("META-INF/metadata.jsonld", jld_bytes)
        checksums["META-INF/metadata.jsonld"] = hashlib.sha256(jld_bytes).hexdigest()

        handover_bytes = json.dumps({
            "standard": "iiRDS/H 1.3 Handover Manifest",
            "generated_utc": now_iso,
            "package_iri": "urn:webcognita:faraim:v1.3",
            "files": checksums
        }, indent=2).encode("utf-8")
        zf.writestr("META-INF/handover-sha256.json", handover_bytes)

    pkg_sha = hashlib.sha256(open(IIRDS_OUT, "rb").read()).hexdigest()
    open(IIRDS_OUT + ".sha256", "w", encoding="utf-8").write(f"{pkg_sha}  {os.path.basename(IIRDS_OUT)}\n")

if __name__ == "__main__":
    existing = {}
    if os.path.exists(PWA_OUT):
        try:
            for r in json.load(open(PWA_OUT, encoding="utf-8")).get("records", []):
                existing[r["id"]] = r
        except Exception:
            pass
    cfr_recs = parse_ecfr_files()
    aim_recs = parse_aim_files()
    merged = {r["id"]: r for r in (cfr_recs + aim_recs)}
    # Preserve CTO Study Guide & ACS enriched records already compiled into faraim_corpus.json
    for k, v in existing.items():
        if k not in merged:
            merged[k] = v
        elif "acs_task" in v:
            merged[k]["acs_task"] = v["acs_task"]
    all_recs = list(merged.values())

    with open(PWA_OUT, "w", encoding="utf-8") as f:
        json.dump({
            "brand": "Webcognita LLC",
            "iirds_version": IIRDS_SPEC_VERSION,
            "version": "1.3.0",
            "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "count": len(all_recs),
            "records": all_recs
        }, f, ensure_ascii=False)

    build_iirds_zip(all_recs)
    print(f"Built iiRDS {IIRDS_SPEC_VERSION} package with {len(all_recs)} total units -> {IIRDS_OUT}")
