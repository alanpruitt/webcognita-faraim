#!/usr/bin/env python3
import os, re, json, random, urllib.request

BASE = os.path.expanduser("~/webcognita-faraim")
CORPUS_PATH = os.path.join(BASE, "pwa", "faraim_corpus.json")
OUT_PATH = os.path.join(BASE, "pwa", "drill_bank.json")
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma4:e4b-it-qat"

with open(CORPUS_PATH, "r", encoding="utf-8") as f:
    records = json.load(f)["records"]

targets = [r for r in records if any(k in r["citation"] for k in ("Part 107", "Part 89", "Part 91", "Part 61", "CTO"))]
random.seed(42)
random.shuffle(targets)
def gen_q(rec):
    role = "UAG" if "UAG" in rec.get("roles", []) else ("CTO" if "CTO" in rec.get("roles", []) else "PAR")
    prompt = f"""Create 1 FAA Airman Knowledge Exam multiple-choice question grounded ONLY in the federal excerpt below.
Return valid JSON ONLY with keys: "role", "cite", "query", "stem", "choices" (array of 3 strings prefixed "A. ", "B. ", "C. "), "ans" (integer 0, 1, or 2), and "prs" (string formatted with "Pattern: ...", "Rule: ...", "Solve: ...").

### EXCERPT ({rec['citation']}) ###
{rec['text'][:2400]}
###"""
    body = json.dumps({"model": MODEL, "prompt": prompt, "format": "json", "stream": False}).encode()
    req = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = json.loads(resp.read().decode())["response"]
    q = json.loads(raw)
    if isinstance(q.get("choices"), list) and len(q["choices"]) == 3 and q.get("ans") in (0, 1, 2):
        q["role"], q["cite"], q["query"] = role, rec["citation"], rec["citation"].split("—")[0].strip()
        return q
    return None
bank = json.load(open(OUT_PATH)) if os.path.exists(OUT_PATH) else []
seen_cites = {q["cite"] for q in bank}
goal = int(os.sys.argv[1]) if len(os.sys.argv) > 1 else 15

for rec in targets:
    if len(bank) >= goal:
        break
    if rec["citation"] in seen_cites or len(rec["text"]) < 250:
        continue
    try:
        item = gen_q(rec)
        if item:
            bank.append(item)
            seen_cites.add(rec["citation"])
            with open(OUT_PATH, "w", encoding="utf-8") as f:
                json.dump(bank, f, indent=2, ensure_ascii=False)
            print(f"[{len(bank)}/{goal}] Generated: {item['role']} — {item['cite']}")
    except Exception as e:
        print(f"Skipped {rec['citation']}: {e}")
