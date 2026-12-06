if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js').catch(() => {});
let corpus = [], activeRole = 'ALL', activeType = 'ALL', topMatches = [], idf = {}, avgLen = 1;
const $ = id => document.getElementById(id);
const tok = s => s.toLowerCase().replace(/[^a-z0-9.]+/g, ' ').split(/\s+/).filter(w => w.length > 1);

$('nightToggle').onclick = () => {
  const n = document.body.classList.toggle('cockpit-night');
  $('nightToggle').setAttribute('aria-pressed', String(n));
};
document.querySelectorAll('.role-btn').forEach(b => b.onclick = () => {
  document.querySelectorAll('.role-btn').forEach(x => { x.classList.remove('active'); x.setAttribute('aria-pressed', 'false'); });
  b.classList.add('active'); b.setAttribute('aria-pressed', 'true');
  activeRole = b.dataset.role; runSearch();
});
document.querySelectorAll('.type-btn').forEach(b => b.onclick = () => {
  document.querySelectorAll('.type-btn').forEach(x => { x.classList.remove('active'); x.setAttribute('aria-pressed', 'false'); });
  b.classList.add('active'); b.setAttribute('aria-pressed', 'true');
  activeType = b.dataset.type; runSearch();
});
$('searchInput').oninput = runSearch;

fetch('./faraim_corpus.json').then(r => r.json()).then(d => {
  corpus = d.records || [];
  const df = {}; let totalLen = 0;
  for (const rec of corpus) {
    const words = tok(rec.citation + ' ' + rec.citation + ' ' + rec.text);
    rec._tf = {}; rec._len = words.length; totalLen += words.length;
    for (const w of words) rec._tf[w] = (rec._tf[w] || 0) + 1;
    for (const w of Object.keys(rec._tf)) df[w] = (df[w] || 0) + 1;
  }
  avgLen = totalLen / Math.max(1, corpus.length);
  for (const [w, n] of Object.entries(df)) idf[w] = Math.log(1 + (corpus.length - n + 0.5) / (n + 0.5));
  $('statusBar').textContent = `BM25 Index Ready: ${corpus.length} verified CFR, AIM & CTO units offline.`;
  runSearch();
});
function runSearch() {
  const qTerms = tok($('searchInput').value), scored = [], k1 = 1.5, b = 0.75;
  for (const rec of corpus) {
    if (activeRole !== 'ALL' && !(rec.roles || []).includes(activeRole)) continue;
    if (activeType !== 'ALL' && rec.info_type !== activeType) continue;
    if (!qTerms.length) { scored.push({ rec, score: 1 }); if (scored.length >= 15) break; continue; }
    let score = 0;
    for (const w of qTerms) {
      const f = rec._tf[w] || 0;
      if (f > 0) score += (idf[w] || 0) * ((f * (k1 + 1)) / (f + k1 * (1 - b + b * (rec._len / avgLen))));
    }
    if (score > 0) scored.push({ rec, score });
  }
  scored.sort((a, b) => b.score - a.score);
  topMatches = scored.slice(0, 15).map(s => s.rec);
  $('results').innerHTML = topMatches.length ? scored.slice(0, 15).map(({ rec, score }) => `
    <article class="card" style="margin-bottom:0.8rem;">
      <div class="controls" style="margin-bottom:0.4rem;">
        <span class="badge">${rec.source}</span><span class="badge">${rec.info_type}</span>
        ${(rec.roles || []).map(r => `<span class="badge">Role: ${r}</span>`).join('')}
        ${rec.acs_task ? `<span class="badge">ACS: ${rec.acs_task}</span>` : ''}
        ${qTerms.length ? `<span class="badge">BM25: ${score.toFixed(2)}</span>` : ''}
      </div>
      <h3 style="margin:0.2rem 0; font-size:1rem;">${rec.citation}</h3>
      <pre>${rec.text.slice(0, 1800)}${rec.text.length > 1800 ? '\n...[truncated]' : ''}</pre>
    </article>`).join('') : '<div class="card">No matching units for this iiRDS Role + Info Type combination.</div>';
}

$('auditBtn').onclick = async () => {
  const stem = $('examStem').value.trim(), out = $('auditOutput'), model = $('modelSelect').value;
  if (!stem) { out.textContent = 'Enter an exam stem first.'; return; }
  const ctx = topMatches.slice(0, 3).map(m => `[${m.citation}]\n${m.text.slice(0, 1500)}`).join('\n\n---\n\n');
  const prompt = `You are the Webcognita Aviation Regulatory Auditor. Ground strictly in the federal SSoT excerpts below using Clinical Framing Protocol (Pattern / Rule / Solve).\n\n### EXAM STEM ###\n${stem}\n###\n\n### RETRIEVED SSOT EXCERPTS ###\n${ctx}\n###\n\n1. Pattern: Certificate role, airspace, and operational condition.\n2. Rule: Exact CFR section or AIM paragraph.\n3. Solve: Apply the regulatory threshold and explain why distractors fail.`;
  out.textContent = `Running local ${model} on C1...`;
  try {
    const res = await fetch('http://localhost:11434/api/generate', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model, prompt, stream: false })
    });
    const data = await res.json();
    out.textContent = data.response || 'No response returned.';
  } catch (e) { $("auditOutput").textContent = "LIVE DEMO MODE (Cloud Browser): Instant SSoT search, iiRDS role filtering, Pattern / Rule / Solve drills, and field audit checklists are 100% active right here in your browser.\n\nAIR-GAPPED AI AUDITOR: Live generative auditing runs offline via local Ollama (Gemma) on Webcognita edge hardware (localhost:11434) with zero cloud telemetry, zero API fees, and strict SSoT-only grounding. Contact Webcognita LLC (webcognita.com) to schedule a live air-gapped edge demonstration."; }
};

document.addEventListener('click', e => {
  const rb = e.target.closest('.role-btn');
  if (rb) {
    document.querySelectorAll('.role-btn').forEach(x => { x.classList.remove('active'); x.setAttribute('aria-pressed', 'false'); });
    rb.classList.add('active'); rb.setAttribute('aria-pressed', 'true');
    activeRole = rb.dataset.role;
    runSearch();
  }
  const tb = e.target.closest('.type-btn');
  if (tb) {
    document.querySelectorAll('.type-btn').forEach(x => { x.classList.remove('active'); x.setAttribute('aria-pressed', 'false'); });
    tb.classList.add('active'); tb.setAttribute('aria-pressed', 'true');
    activeType = tb.dataset.type;
    runSearch();
  }
});
