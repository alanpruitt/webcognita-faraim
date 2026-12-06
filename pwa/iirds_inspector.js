(function initIirdsInspector() {
  const main = document.querySelector('main');
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.innerHTML = `
    <div class="row">
      <div>
        <h2 style="margin:0; font-size:1rem;">iiRDS Package &amp; RDF Taxonomy Inspector (v1.3 Standard + JSON-LD / SKOS)</h2>
        <small style="color:var(--muted);">Artifact: build/webcognita_faraim_v1.iirds | Namespace: https://webcognita.com/ns/aviation-iirds#</small>
      </div>
      <button id="toggleIirdsBtn" type="button">Inspect iiRDS Graph</button>
    </div>
    <div id="iirdsPanel" style="display:none; margin-top:0.85rem; border-top:1px solid var(--border); padding-top:0.85rem;">
      <div id="iirdsStats" class="controls" style="margin-bottom:0.75rem;"></div>
      <pre id="iirdsRdfPreview" style="background:var(--bg); padding:0.75rem; border-radius:8px; border:1px solid var(--border); font-size:0.82rem; overflow-x:auto;"></pre>
    </div>`;
  main.appendChild(sec);
  $('toggleIirdsBtn').onclick = () => {
    const panel = $('iirdsPanel');
    const open = panel.style.display === 'none';
    panel.style.display = open ? 'block' : 'none';
    $('toggleIirdsBtn').textContent = open ? 'Hide iiRDS Graph' : 'Inspect iiRDS Graph';
    if (!open || !corpus.length) return;

    const roleCounts = {}, typeCounts = {};
    for (const r of corpus) {
      typeCounts[r.info_type] = (typeCounts[r.info_type] || 0) + 1;
      for (const role of (r.roles || [])) roleCounts[role] = (roleCounts[role] || 0) + 1;
    }
    $('iirdsStats').innerHTML =
      Object.entries(roleCounts).map(([k, v]) => `<span class="badge">wc:Role_${k}: ${v} Topics</span>`).join('') +
      Object.entries(typeCounts).map(([k, v]) => `<span class="badge">wc:${k}: ${v}</span>`).join('');

    const sample = topMatches[0] || corpus[0];
    $('iirdsRdfPreview').textContent = `<!-- Live META-INF/metadata.rdf Serialization Preview -->
<iirds:Package rdf:about="urn:webcognita:faraim:v1.3">
  <iirds:title>Webcognita FAR/AIM + sUAS + CTO Intelligent Delivery Package</iirds:title>
  <iirds:has-format>application/iirds+zip</iirds:has-format>
  <wc:totalTopicNodes>${corpus.length}</wc:totalTopicNodes>
</iirds:Package>

<iirds:Topic rdf:about="urn:webcognita:topic:${sample.id}">
  <iirds:title>${sample.citation}</iirds:title>
  <iirds:has-source>content/${sample.id}.xhtml</iirds:has-source>
  <wc:informationType>${sample.info_type}</wc:informationType>${sample.acs_task ? `\n  <wc:acsTask>${sample.acs_task}</wc:acsTask>` : ''}
${(sample.roles || []).map(r => `  <wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_${r}"/>`).join('\n')}
</iirds:Topic>`;
  };
})();
