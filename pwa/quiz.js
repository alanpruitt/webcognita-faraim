const DRILL_BANK = [
  {
    role: "UAG", cite: "14 CFR § 107.29", query: "107.29",
    stem: "A remote pilot plans to operate a small unmanned aircraft 20 minutes after official sunset. What lighting and training conditions apply?",
    choices: [
      "A. No anti-collision lighting is required until 30 minutes after sunset, provided the sUAS remains within 400 feet AGL.",
      "B. The sUAS must have lighted anti-collision lighting visible for at least 3 statute miles with a flash rate sufficient to avoid a collision, and the pilot must hold current night training/testing.",
      "C. Operations during civil twilight are prohibited without a Part 107.200 certificate of waiver."
    ],
    ans: 1,
    prs: "Pattern: Part 107 sUAS operation during civil twilight (within 30 min after sunset).\nRule: 14 CFR § 107.29(a)(2) & (b) require current night knowledge testing/training and anti-collision lighting visible for 3 SM.\nSolve: Choice B satisfies both the 3 SM visibility lighting mandate and recurrent/initial night training."
  },
  {
    role: "UAG", cite: "14 CFR § 107.51", query: "107.51",
    stem: "What are the minimum cloud clearance and flight visibility requirements for operating a small unmanned aircraft under Part 107?",
    choices: [
      "A. 3 statute miles visibility; 500 feet below and 2,000 feet horizontally from clouds.",
      "B. 1 statute mile visibility; clear of clouds when operating below 400 feet AGL.",
      "C. 5 statute miles visibility; 1,000 feet below and 1 statute mile horizontally from clouds."
    ],
    ans: 0,
    prs: "Pattern: Part 107 weather minimum determination.\nRule: 14 CFR § 107.51(c)–(d) mandate 3 SM minimum flight visibility and 500 ft below / 2,000 ft horizontal cloud clearances.\nSolve: Choice A matches the exact statutory thresholds; B reflects Class G manned minimums, not Part 107."
  },
  {
    role: "UAG", cite: "14 CFR § 89.105", query: "89.105",
    stem: "Unless operating within an FAA-Recognized Identification Area (FRIA), how must a registered sUAS comply with Remote Identification?",
    choices: [
      "A. Broadcast Remote ID message elements directly from a Standard Remote ID UAS or an attached Remote ID broadcast module.",
      "B. File an electronic LAANC flight plan at least 24 hours prior to takeoff.",
      "C. Equip the aircraft with a Mode C altitude-encoding transponder."
    ],
    ans: 0,
    prs: "Pattern: Part 89 Remote ID compliance outside a FRIA.\nRule: 14 CFR § 89.105 requires either Standard Remote ID (§ 89.110) or a Remote ID broadcast module (§ 89.115).\nSolve: Choice A is correct; LAANC authorizes controlled airspace entry, and transponders are generally prohibited on sUAS under § 107.52."
  },
  {
    role: "PAR", cite: "14 CFR § 61.57", query: "61.57",
    stem: "To act as pilot in command of an aircraft carrying passengers at night, a pilot must have made at least three takeoffs and three landings to a full stop within the preceding 90 days during what period?",
    choices: [
      "A. From official sunset to official sunrise.",
      "B. From the end of evening civil twilight to the beginning of morning civil twilight.",
      "C. Beginning 1 hour after sunset and ending 1 hour before sunrise."
    ],
    ans: 2,
    prs: "Pattern: Private Pilot (PAR) night passenger-carrying currency.\nRule: 14 CFR § 61.57(b)(1) specifies the period beginning 1 hour after sunset and ending 1 hour before sunrise.\nSolve: Choice C applies the stricter 1-hour currency window (distinct from § 91.209 position-light sunset-to-sunrise rules)."
  }
];
(function initDrill() {
  let idx = 0, score = 0, answered = false;
  const main = document.querySelector('main');
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.innerHTML = `
    <div class="row" style="margin-bottom:0.5rem;">
      <h2 style="margin:0; font-size:1rem;">Airman Knowledge Drill Mode (Offline UAG &amp; PAR)</h2>
      <span id="drillScore" class="badge">Score: 0 / 0</span>
    </div>
    <div id="drillMeta" class="controls" style="margin-bottom:0.5rem;"></div>
    <p id="drillStem" style="font-weight:600; margin:0.4rem 0 0.75rem;"></p>
    <div id="drillChoices" style="display:grid; gap:0.45rem;"></div>
    <div class="controls" style="margin-top:0.75rem;">
      <button id="drillLoadRule" type="button">Load SSoT Rule in BM25 Search</button>
      <button id="drillNext" type="button">Next Question &rarr;</button>
    </div>
    <pre id="drillFeedback" style="margin-top:0.65rem;"></pre>`;
  main.insertBefore(sec, document.getElementById('results'));
  function renderQ() {
    answered = false;
    const q = DRILL_BANK[idx % DRILL_BANK.length];
    $('drillMeta').innerHTML = `<span class="badge">Role: ${q.role}</span><span class="badge">SSoT: ${q.cite}</span><span class="badge">Q ${(idx % DRILL_BANK.length) + 1} of ${DRILL_BANK.length}</span>`;
    $('drillStem').textContent = q.stem;
    $('drillFeedback').textContent = '';
    $('drillChoices').innerHTML = q.choices.map((c, i) => `<button type="button" class="choice-btn" data-i="${i}" style="text-align:left;">${c}</button>`).join('');
    document.querySelectorAll('.choice-btn').forEach(btn => btn.onclick = () => {
      if (answered) return;
      answered = true;
      const ok = Number(btn.dataset.i) === q.ans;
      if (ok) score++;
      btn.style.borderColor = ok ? '#22c55e' : '#ef4444';
      $('drillScore').textContent = `Score: ${score} / ${idx + 1}`;
      $('drillFeedback').textContent = `${ok ? 'CORRECT' : 'RECALIBRATE'} — ${q.cite}\n\n${q.prs}`;
    });
    $('drillLoadRule').onclick = () => { $('searchInput').value = q.query; runSearch(); };
  }
  $('drillNext').onclick = () => { idx++; renderQ(); };
  renderQ();
})();

fetch('./drill_bank.json').then(r => r.ok ? r.json() : []).then(extra => {
  if (Array.isArray(extra) && extra.length) {
    DRILL_BANK.push(...extra);
    const badge = document.getElementById('drillScore');
    if (badge) badge.textContent = `Score: 0 / 0 (${DRILL_BANK.length} Qs)`;
  }
}).catch(() => {});
