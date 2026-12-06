const DEFAULT_TABS = [
  { label: "61.56 Flight Review", q: "61.56", role: "PAR", acs: "PA.I.A.K1" },
  { label: "61.57 Night Currency", q: "61.57", role: "PAR", acs: "PA.I.A.K2" },
  { label: "91.119 Safe Altitudes", q: "91.119", role: "PAR", acs: "PA.I.B.K1" },
  { label: "91.151 VFR Fuel", q: "91.151", role: "PAR", acs: "PA.I.D.K1" },
  { label: "91.155 VFR Weather", q: "91.155", role: "PAR", acs: "PA.I.C.K2" },
  { label: "91.157 Special VFR", q: "91.157", role: "PAR", acs: "PA.I.E.K1" },
  { label: "107.29 Night sUAS", q: "107.29", role: "UAG", acs: "UA.II.B.K1" },
  { label: "107.51 sUAS Weather", q: "107.51", role: "UAG", acs: "UA.III.B.K1" },
  { label: "89.105 Remote ID", q: "89.105", role: "UAG", acs: "UA.I.B.K4" }
];
(function initCheckrideTabs() {
  const KEY = 'wc_faraim_custom_tabs_v1';
  const loadCustom = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } };
  const saveCustom = list => localStorage.setItem(KEY, JSON.stringify(list));

  const main = document.querySelector('main');
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.setAttribute('aria-label', 'Digital Checkride Tabs');
  sec.innerHTML = `
    <div class="row" style="margin-bottom:0.5rem;">
      <div>
        <strong style="font-size:0.95rem;">Digital Checkride Tabs (ACS-Indexed Quick Jump)</strong>
        <span id="acsBadge" class="badge" style="margin-left:0.4rem;">ACS Task: All</span>
      </div>
      <button id="pinCurrentTabBtn" type="button">+ Pin Current Search</button>
    </div>
    <div id="checkrideTabStrip" class="controls" role="group" aria-label="Pinned Checkride Regulations"></div>`;
  main.insertBefore(sec, main.firstChild);

  function renderTabs() {
    const all = [...DEFAULT_TABS, ...loadCustom()];
    $('checkrideTabStrip').innerHTML = all.map((t, i) =>
      `<button type="button" class="cr-tab" data-i="${i}" title="ACS ${t.acs || 'General'}">${t.label}${t.acs ? ` <small>[${t.acs}]</small>` : ''}</button>`
    ).join('');
    document.querySelectorAll('.cr-tab').forEach(btn => btn.onclick = () => {
      const t = all[Number(btn.dataset.i)];
      $('searchInput').value = t.q;
      $('acsBadge').textContent = `ACS Task: ${t.acs || 'Custom Pin'}`;
      runSearch();
    });
  }

  $('pinCurrentTabBtn').onclick = () => {
    const q = $('searchInput').value.trim();
    if (!q) return;
    const custom = loadCustom();
    if (!custom.some(x => x.q.toLowerCase() === q.toLowerCase())) {
      custom.push({ label: q.slice(0, 24), q, acs: "CUSTOM" });
      saveCustom(custom);
      renderTabs();
    }
  };
  renderTabs();
})();
