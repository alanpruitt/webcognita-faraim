if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js').catch(() => {});
let corpus = [], corpusById = {}, skosConcepts = [], corpusModules = [], activeRole = 'ALL', activeType = 'ALL', topMatches = [], idf = {}, avgLen = 1;
const $ = id => document.getElementById(id);
const tok = s => s.toLowerCase().replace(/[^a-z0-9.áéíóúñü]+/g, ' ').split(/\s+/).filter(w => w.length > 1);

function escapeHtml(str) {
  return String(str || '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

function matchSkosConcepts(rawQuery) {
  const qLow = (rawQuery || '').toLowerCase().trim();
  if (!qLow || !skosConcepts.length) return [];
  const qTokens = qLow.split(/\s+/).filter(w => w.length >= 4);
  return skosConcepts.filter(sc => {
    const terms = [sc.en, sc.es, ...(sc.alt_en || []), ...(sc.alt_es || [])].map(t => String(t || '').toLowerCase());
    if (terms.some(t => t && (qLow.includes(t) || t.includes(qLow)))) return true;
    const bag = terms.join(' ');
    return qTokens.filter(tok => bag.includes(tok)).length >= 1 && qTokens.some(tok => tok.length >= 5 && bag.includes(tok));
  }).map(sc => sc.uri);
}

window.loadFaraimTopic = function(topicId) {
  const rec = corpusById[topicId];
  if (!rec) return;
  $('searchInput').value = rec.citation;
  runSearch();
  $('results').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
};

$('nightToggle').onclick = () => {
  const n = document.body.classList.toggle('cockpit-night');
  $('nightToggle').setAttribute('aria-pressed', String(n));
};
$('searchInput').oninput = runSearch;

fetch('./faraim_corpus.json').then(r => r.json()).then(d => {
  corpus = d.records || [];
  skosConcepts = d.skos_concepts || [];
  corpusModules = d.modules || [];
  corpusById = Object.fromEntries(corpus.map(r => [r.id, r]));
  const df = {}; let totalLen = 0;
  for (const rec of corpus) {
    const words = tok(rec.citation + ' ' + rec.citation + ' ' + (rec.acs_task || '') + ' ' + rec.text);
    rec._tf = {}; rec._len = words.length; totalLen += words.length;
    for (const w of words) rec._tf[w] = (rec._tf[w] || 0) + 1;
    for (const w of Object.keys(rec._tf)) df[w] = (df[w] || 0) + 1;
  }
  avgLen = totalLen / Math.max(1, corpus.length);
  for (const [w, n] of Object.entries(df)) idf[w] = Math.log(1 + (corpus.length - n + 0.5) / (n + 0.5));
  $('statusBar').textContent = `BM25 + SKOS DAG Index Ready: ${corpus.length} verified CFR, AIM & CTO units (${skosConcepts.length || 8} bilingual SKOS concepts) offline.`;
  runSearch();
});

function matchesTypeFilter(rec, filterVal) {
  if (filterVal === 'ALL') return true;
  if (filterVal.startsWith('iirds:')) return (rec.iirds_type || 'Reference') === filterVal.slice(6);
  return rec.info_type === filterVal;
}

function runSearch() {
  const rawQ = $('searchInput').value;
  const qTerms = tok(rawQ), scored = [], k1 = 1.5, b = 0.75;
  const matchedSkosSet = new Set(matchSkosConcepts(rawQ));

  for (const rec of corpus) {
    if (activeRole !== 'ALL' && !(rec.roles || []).includes(activeRole)) continue;
    if (!matchesTypeFilter(rec, activeType)) continue;
    if (!qTerms.length) { scored.push({ rec, score: 1 }); if (scored.length >= 15) break; continue; }
    let score = 0;
    for (const w of qTerms) {
      const f = rec._tf[w] || 0;
      if (f > 0) score += (idf[w] || 0) * ((f * (k1 + 1)) / (f + k1 * (1 - b + b * (rec._len / avgLen))));
    }
    if (matchedSkosSet.size && (rec.skos_concepts || []).some(u => matchedSkosSet.has(u))) {
      score += 4.5; // Governed W3C SKOS Language Twin (EN / es-MX) semantic boost
    }
    if (score > 0) scored.push({ rec, score });
  }
  scored.sort((a, b) => b.score - a.score);
  topMatches = scored.slice(0, 15).map(s => s.rec);
  $('results').innerHTML = topMatches.length ? scored.slice(0, 15).map(({ rec, score }) => {
    const iirdsCls = rec.iirds_type || 'Reference';
    const archetype = rec.cac_archetype || 'Rule';
    const reqIds = (rec.relations && rec.relations.requires) || [];
    const reqHtml = reqIds.length
      ? `<div class="controls" style="margin-top:0.55rem;"><small style="color:var(--muted);font-weight:600;">DAG Requires:</small>${reqIds.map(id => {
          const target = corpusById[id];
          const lbl = target ? target.citation : id;
          return `<button type="button" class="req-chip" onclick="window.loadFaraimTopic('${escapeHtml(id)}')">${escapeHtml(lbl)}</button>`;
        }).join('')}</div>`
      : '';
    const shaShort = rec.prov_sha256 ? `<span class="badge">sha256:${escapeHtml(rec.prov_sha256.slice(0, 10))}</span>` : '';
    return `
    <article class="card" style="margin-bottom:0.8rem;">
      <div class="controls" style="margin-bottom:0.4rem;">
        <span class="badge">${escapeHtml(rec.source)}</span>
        <span class="badge">iirds:${escapeHtml(iirdsCls)} (${escapeHtml(archetype)})</span>
        ${(rec.roles || []).map(r => `<span class="badge">Role: ${escapeHtml(r)}</span>`).join('')}
        ${rec.acs_task ? `<span class="badge">ACS: ${escapeHtml(rec.acs_task)}</span>` : ''}
        ${shaShort}
        ${qTerms.length ? `<span class="badge">Score: ${score.toFixed(2)}</span>` : ''}
      </div>
      <h3 style="margin:0.2rem 0; font-size:1rem;">${escapeHtml(rec.citation)}</h3>
      <pre>${escapeHtml(rec.text.slice(0, 1800))}${rec.text.length > 1800 ? '\n...[truncated]' : ''}</pre>
      ${reqHtml}
    </article>`;
  }).join('') : '<div class="card">No matching units for this iiRDS Role + Topic Type combination.</div>';

  if (typeof window.refreshFaraimIirdsInspector === 'function') window.refreshFaraimIirdsInspector();
}

function assembleDagGroundedContext(hits) {
  const selected = [];
  const seen = new Set();
  for (const m of hits.slice(0, 3)) {
    if (!seen.has(m.id)) {
      seen.add(m.id);
      selected.push({ node: m, hop: 'Primary Match' });
    }
    for (const reqId of ((m.relations && m.relations.requires) || []).slice(0, 2)) {
      if (!seen.has(reqId) && corpusById[reqId]) {
        seen.add(reqId);
        selected.push({ node: corpusById[reqId], hop: `DAG Prerequisite Rule for ${m.id}` });
      }
    }
  }
  return selected.map(({ node, hop }) => `[${node.citation} | iirds:${node.iirds_type || 'Reference'} | ${hop}]\n${node.text.slice(0, 1200)}`).join('\n\n---\n\n');
}

$('auditBtn').onclick = async () => {
  const stem = $('examStem').value.trim(), out = $('auditOutput'), model = $('modelSelect').value;
  if (!stem) { out.textContent = 'Enter an exam stem first.'; return; }
  const ctx = assembleDagGroundedContext(topMatches);
  const prompt = `You are the Webcognita Aviation Regulatory Auditor. Ground strictly in the iiRDS 1.3 DAG-expanded federal SSoT excerpts below using Clinical Framing Protocol (Pattern / Rule / Solve).\n\n### EXAM STEM ###\n${stem}\n###\n\n### RETRIEVED SSOT & DAG PREREQUISITES ###\n${ctx}\n###\n\n1. Pattern: Certificate role, airspace, and operational condition.\n2. Rule: Exact CFR section or AIM paragraph (and required prerequisite rules).\n3. Solve: Apply the regulatory threshold and explain why distractors fail.`;
  out.textContent = `Running local ${model} DAG audit...`;
  try {
    const res = await fetch('http://localhost:11434/api/generate', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model, prompt, stream: false })
    });
    const data = await res.json();
    out.textContent = data.response || 'No response returned.';
  } catch (e) {
    $('auditOutput').textContent = 'LIVE DEMO MODE (Cloud Browser): Instant BM25 + bilingual EN/es-MX W3C SKOS search, normative iiRDS 1.3 DAG prerequisite traversal (dcterms:requires), role filtering, and Pattern / Rule / Solve checkride drills are 100% active right here in your browser.\n\nAIR-GAPPED AI AUDITOR: Live generative auditing runs offline via local Ollama (Gemma) on Webcognita edge hardware (localhost:11434) with zero cloud telemetry, zero API fees, and strict SSoT-only grounding. Contact Webcognita LLC (webcognita.com) to schedule a live air-gapped edge demonstration.';
  }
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
