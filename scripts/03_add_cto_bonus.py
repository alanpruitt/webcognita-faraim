#!/usr/bin/env python3
import os, re, urllib.request
from urllib.parse import urljoin

CTO_DIR = os.path.expanduser("~/webcognita-faraim/raw_ssot/cto")
os.makedirs(CTO_DIR, exist_ok=True)
LANDING = "https://www.faa.gov/headquartersoffices/avs/control-tower-operator-cto-study-guide"

req = urllib.request.Request(LANDING, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")
pdfs = re.findall(r'href=["\']([^"\']*\.pdf)["\']', html, re.I)
pdf_url = urljoin(LANDING, pdfs[0]) if pdfs else "https://www.faa.gov/sites/faa.gov/files/about/office_org/headquarters_offices/avs/CTO_Study_Guide.pdf"
pdf_path = os.path.join(CTO_DIR, "cto_study_guide.pdf")
urllib.request.urlretrieve(pdf_url, pdf_path)
print("Downloaded CTO Study Guide PDF:", pdf_url, os.path.getsize(pdf_path), "bytes")
