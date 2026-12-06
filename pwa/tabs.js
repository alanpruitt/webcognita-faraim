const DEFAULT_TABS = [
  { label: "61.56 Flight Review", q: "61.56", acs: "PA.I.A.K1" },
  { label: "61.57 Night Currency", q: "61.57", acs: "PA.I.A.K2" },
  { label: "91.119 Safe Altitudes", q: "91.119", acs: "PA.I.B.K1" },
  { label: "91.151 VFR Fuel", q: "91.151", acs: "PA.I.D.K1" },
  { label: "91.155 VFR Weather", q: "91.155", acs: "PA.I.C.K2" },
  { label: "91.157 Special VFR", q: "91.157", acs: "PA.I.E.K1" },
  { label: "107.29 Night sUAS", q: "107.29", acs: "UA.II.B.K1" },
  { label: "107.51 sUAS Weather", q: "107.51", acs: "UA.III.B.K1" },
  { label: "89.105 Remote ID", q: "89.105", acs: "UA.I.B.K4" },
  { label: "65.31 CTO Facility Rating", q: "65.31", acs: "CTO.14CFR65.B" },
  { label: "65.35 CTO Knowledge", q: "65.35", acs: "CTO.14CFR65.B" },
  { label: "65.37 CTO Skill Req", q: "65.37", acs: "CTO.14CFR65.B" },
  { label: "65.45 CTO Duty Rules", q: "65.45", acs: "CTO.14CFR65.B" }
];
(function initCheckrideTabs() {
  const KEY = 'wc_faraim_custom_tabs_v1', byId = id => document.getElementById(id);
  const loadCustom = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } };
  const main = document.querySelector('main');
  if (!main) return;
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.setAttribute('aria-label', 'Digital Checkride Tabs');
  sec.innerHTML = `<div class="row" style="margin-bottom:0.5rem;"><div><strong style="font-size:0.95rem;">Digital Checkride Tabs (ACS &amp; Part 65 Quick Jump)</strong> <span id="acsBadge" class="badge">Standard: All</span></div><button id="pinCurrentTabBtn" type="button">+ Pin Current Search</button></div><div id="checkrideTabStrip" class="controls" role="group" aria-label="Pinned Checkride Regulations"></div>`;
  const anchor = main.children[1] || main.firstChild;
  main.insertBefore(sec, anchor);
  function renderTabs(activeIdx = -1) {
    const all = [...DEFAULT_TABS, ...loadCustom()];
    byId('checkrideTabStrip').innerHTML = all.map((t, i) => `<button type="button" class="cr-tab${i === activeIdx ? ' active' : ''}" aria-pressed="${i === activeIdx}" data-i="${i}">${t.label}${t.acs ? ` <small>[${t.acs}]</small>` : ''}</button>`).join('');
    byId('checkrideTabStrip').onclick = e => {
      const btn = e.target.closest('.cr-tab');
      if (!btn) return;
      const idx = Number(btn.dataset.i), t = all[idx], inp = byId('searchInput');
      document.querySelector('.role-btn[data-role="ALL"]')?.click();
      if (inp) { inp.value = t.q; inp.dispatchEvent(new Event('input', { bubbles: true })); }
      byId('acsBadge').textContent = `Standard: ${t.acs || 'Custom Pin'}`;
      renderTabs(idx);
    };
  }
  byId('pinCurrentTabBtn').onclick = () => {
    const q = (byId('searchInput')?.value || '').trim();
    if (!q) return;
    const custom = loadCustom();
    if (!custom.some(x => x.q.toLowerCase() === q.toLowerCase())) {
      custom.push({ label: q.slice(0, 24), q, acs: "CUSTOM" });
      localStorage.setItem(KEY, JSON.stringify(custom));
      renderTabs(DEFAULT_TABS.length + custom.length - 1);
    }
  };
  renderTabs();
})();
