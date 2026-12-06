(function initDomainNav() {
  const byId = id => document.getElementById(id);
  const DOMAINS = [
    { id: 'ALL', label: 'All Study Domains', role: 'ALL', drill: 'ALL', q: '' },
    { id: 'PAR', label: 'Private Pilot (PAR)', role: 'PAR', drill: 'PAR', q: '91.155' },
    { id: 'IRA', label: 'Instrument / Comm (IRA/CAX)', role: 'IRA', drill: 'CAX', q: '91.175' },
    { id: 'UAG', label: 'Drone / Part 107 (UAG)', role: 'UAG', drill: 'UAG', q: '107.51' },
    { id: 'CTO', label: 'Control Tower Operator (CTO)', role: 'CTO', drill: 'CTO', q: 'Part 65' }
  ];
  const main = document.querySelector('main');
  if (!main) return;
  const nav = document.createElement('nav');
  nav.className = 'card';
  nav.setAttribute('aria-label', 'Study Domain Switcher');
  nav.innerHTML = `<div class="row" style="margin-bottom:0.45rem;"><strong>Active Study Domain (Syncs Tabs, iiRDS Filter &amp; Drills)</strong><span id="domainBadge" class="badge">Domain: All</span></div><div id="domainStrip" class="controls" role="group"></div>`;
  main.insertBefore(nav, main.firstChild);
  function render(active = 'ALL') {
    byId('domainStrip').innerHTML = DOMAINS.map(d => `<button type="button" class="dom-btn${d.id === active ? ' active' : ''}" aria-pressed="${d.id === active}" data-id="${d.id}">${d.label}</button>`).join('');
    byId('domainStrip').onclick = e => {
      const btn = e.target.closest('.dom-btn');
      if (!btn) return;
      const d = DOMAINS.find(x => x.id === btn.dataset.id);
      document.querySelector(`.role-btn[data-role="${d.role}"]`)?.click();
      const sel = byId('drillRoleFilter');
      if (sel) { sel.value = d.drill; sel.dispatchEvent(new Event('change')); }
      const inp = byId('searchInput');
      if (inp && d.q) { inp.value = d.q; inp.dispatchEvent(new Event('input', { bubbles: true })); }
      byId('domainBadge').textContent = `Domain: ${d.label}`;
      render(d.id);
    };
  }
  render();
})();
