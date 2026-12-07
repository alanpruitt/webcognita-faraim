(function enhanceDrillModes() {
  const EXAM_SPECS = {
    ALL: { label: "All Categories (Study Mode)", mins: 0 },
    UAG: { label: "Part 107 sUAS (UAG — 60 Q / 120m)", mins: 120 },
    PAR: { label: "Private Pilot (PAR — 60 Q / 120m)", mins: 120 },
    CAX: { label: "Commercial Pilot (CAX — 100 Q / 150m)", mins: 150 },
    CTO: { label: "Control Tower Operator (CTO)", mins: 90 }
  };
  let roleFilter = "ALL", timerId = null, secsLeft = 0;
  const meta = $('drillMeta');
  if (!meta) return;

  const bar = document.createElement('div');
  bar.className = 'controls';
  bar.style.marginBottom = '0.6rem';
  bar.innerHTML = `
    <label for="drillRoleFilter" class="field-label" style="margin:0;">Exam Category:</label>
    <select id="drillRoleFilter">
      ${Object.entries(EXAM_SPECS).map(([k, v]) => `<option value="${k}">${v.label}</option>`).join('')}
    </select>
    <button id="startTimedExamBtn" type="button">Start Timed Exam</button>
    <span id="examClock" class="badge">Untimed Study</span>`;
  meta.parentNode.insertBefore(bar, meta);
  $('drillRoleFilter').onchange = e => {
    roleFilter = e.target.value;
    const pool = roleFilter === 'ALL' ? DRILL_BANK : DRILL_BANK.filter(q => q.role === roleFilter);
    if (window.renderDrillDeck) window.renderDrillDeck(roleFilter);
    $('drillScore').textContent = `Pool: ${pool.length} Qs (${roleFilter})`;
    if (pool.length) {
      const targetIdx = DRILL_BANK.indexOf(pool[0]);
      if (targetIdx >= 0) {
        $('drillNext').dataset.filterRole = roleFilter;
        $('drillMeta').innerHTML = `<span class="badge">Filtered: ${roleFilter} (${pool.length} Qs)</span>`;
      }
    }
  };

  $('startTimedExamBtn').onclick = () => {
    clearInterval(timerId);
    const mins = EXAM_SPECS[roleFilter]?.mins || 120;
    secsLeft = mins * 60;
    timerId = setInterval(() => {
      if (secsLeft <= 0) { clearInterval(timerId); $('examClock').textContent = 'TIME EXPIRED'; return; }
      secsLeft--;
      const m = String(Math.floor(secsLeft / 60)).padStart(2, '0');
      const s = String(secsLeft % 60).padStart(2, '0');
      $('examClock').textContent = `Remaining: ${m}:${s}`;
    }, 1000);
  };
})();
