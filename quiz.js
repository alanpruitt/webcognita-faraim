const DRILL_BANK = [
  { role: "UAG", cite: "14 CFR § 107.29", query: "107.29", stem: "A remote pilot plans to operate a small unmanned aircraft 20 minutes after official sunset. What lighting and training conditions apply?", choices: ["A. No anti-collision lighting is required until 30 minutes after sunset within 400 feet AGL.", "B. Lighted anti-collision lighting visible for at least 3 statute miles and current night training/testing.", "C. Operations during civil twilight are prohibited without a Part 107.200 waiver."], ans: 1, prs: "Pattern: Part 107 civil twilight operation.\nRule: 14 CFR § 107.29(a)(2) & (b) require night training and 3 SM anti-collision lighting.\nSolve: Choice B satisfies both mandates." },
  { role: "UAG", cite: "14 CFR § 107.51", query: "107.51", stem: "What are the minimum cloud clearance and flight visibility requirements for operating a small unmanned aircraft under Part 107?", choices: ["A. 3 statute miles visibility; 500 feet below and 2,000 feet horizontally from clouds.", "B. 1 statute mile visibility; clear of clouds below 400 feet AGL.", "C. 5 statute miles visibility; 1,000 feet below and 1 statute mile horizontally from clouds."], ans: 0, prs: "Pattern: Part 107 weather minimum determination.\nRule: 14 CFR § 107.51(c)–(d) mandate 3 SM visibility and 500 ft below / 2,000 ft horizontal cloud clearances.\nSolve: Choice A matches the exact statutory thresholds." },
  { role: "PAR", cite: "14 CFR § 61.57", query: "61.57", stem: "To act as PIC carrying passengers at night, three takeoffs and landings to a full stop within the preceding 90 days must occur during what period?", choices: ["A. From official sunset to official sunrise.", "B. From end of evening civil twilight to beginning of morning civil twilight.", "C. Beginning 1 hour after sunset and ending 1 hour before sunrise."], ans: 2, prs: "Pattern: Private Pilot (PAR) night passenger-carrying currency.\nRule: 14 CFR § 61.57(b)(1) specifies 1 hour after sunset to 1 hour before sunrise.\nSolve: Choice C applies the 1-hour currency window." }
];
(function initDrill() {
  let idx = 0, score = 0, answered = false, activePoolRole = 'ALL';
  const main = document.querySelector('main');
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.setAttribute('aria-labelledby', 'drillHeading');
  sec.innerHTML = `<div class="row" style="margin-bottom:0.5rem;"><h2 id="drillHeading" style="margin:0; font-size:1rem;">Airman Knowledge Drill Mode (All Domains)</h2><span id="drillScore" class="badge">Score: 0 / 0</span></div><div id="drillMeta" class="controls" style="margin-bottom:0.5rem;"></div><p id="drillStem" style="font-weight:600; margin:0.4rem 0 0.75rem;"></p><div id="drillChoices" style="display:grid; gap:0.45rem;"></div><div class="controls" style="margin-top:0.75rem;"><button id="drillLoadRule" type="button">Load SSoT Rule in BM25 Search</button><button id="drillNext" type="button">Next Question &rarr;</button></div><pre id="drillFeedback" role="status" aria-live="polite" style="margin-top:0.65rem;"></pre>`;
  main.insertBefore(sec, document.getElementById('results'));

  function getPool() {
    if (activePoolRole === 'ALL') return DRILL_BANK;
    if (activePoolRole === 'CAX') return DRILL_BANK.filter(q => q.role === 'CAX' || q.role === 'PAR');
    return DRILL_BANK.filter(q => q.role === activePoolRole);
  }
  window.renderDrillDeck = function(newRole) {
    if (newRole) { activePoolRole = newRole; idx = 0; }
    answered = false;
    const pool = getPool();
    $('drillHeading').textContent = `Airman Knowledge Drill Mode (${activePoolRole === 'ALL' ? 'All Domains' : activePoolRole + ' Deck'})`;
    if (!pool.length) { $('drillStem').textContent = `No drill questions loaded for ${activePoolRole}.`; return; }
    const q = pool[idx % pool.length];
    $('drillMeta').innerHTML = `<span class="badge">Domain: ${q.role}</span><span class="badge">SSoT: ${q.cite}</span><span class="badge">Q ${(idx % pool.length) + 1} of ${pool.length}</span>`;
    $('drillStem').textContent = q.stem;
    $('drillFeedback').textContent = '';
    $('drillChoices').innerHTML = q.choices.map((c, i) => `<button type="button" class="choice-btn" data-i="${i}" aria-pressed="false" style="text-align:left;">${c}</button>`).join('');
    document.querySelectorAll('.choice-btn').forEach(btn => btn.onclick = () => {
      if (answered) return;
      answered = true;
      const ok = Number(btn.dataset.i) === q.ans;
      if (ok) score++;
      btn.setAttribute('aria-pressed', 'true');
      btn.style.borderWidth = '2px';
      btn.style.borderColor = ok ? '#4ade80' : '#f87171';
      btn.textContent = `${ok ? '[CORRECT] ' : '[RECALIBRATE] '}${btn.textContent}`;
      $('drillScore').textContent = `Score: ${score} / ${idx + 1} (${pool.length} Qs)`;
      $('drillFeedback').textContent = `${ok ? 'CORRECT' : 'RECALIBRATE'} — ${q.cite}\n\n${q.prs}`;
    });
    $('drillLoadRule').onclick = () => { $('searchInput').value = q.query; runSearch(); };
  };
  $('drillNext').onclick = () => { idx++; window.renderDrillDeck(); };
  window.renderDrillDeck('ALL');

  fetch('./drill_bank.json').then(r => r.ok ? r.json() : []).then(extra => {
    if (Array.isArray(extra) && extra.length) {
      DRILL_BANK.push(...extra);
      window.renderDrillDeck(activePoolRole);
      $('drillScore').textContent = `Score: 0 / 0 (${getPool().length} Qs)`;
    }
  }).catch(() => {});
})();
