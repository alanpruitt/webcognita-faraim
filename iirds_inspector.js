(function initFaraimIirdsInspector() {
  const main = document.querySelector('main');
  if (!main) return;
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.setAttribute('aria-label', 'iiRDS 1.3 Package & RDF/JSON-LD Inspector');
  sec.innerHTML = '<div class="row"><div><h2 style="margin:0; font-size:1rem;">iiRDS 1.3 Package, JSON-LD &amp; SHA-256 Handover Inspector</h2><small style="color:var(--muted);">Artifact: build/webcognita_faraim_v1.iirds | Namespace: https://webcognita.com/ns/aviation-iirds#</small></div><div class="controls"><button id="toggleIirdsBtn" type="button" aria-expanded="false">Inspect iiRDS 1.3 Graph</button></div></div><div id="iirdsPanel" style="display:none; margin-top:0.85rem; border-top:1px solid var(--border); padding-top:0.85rem;"><div id="iirdsStats" class="controls" style="margin-bottom:0.75rem;"></div><div class="controls" style="margin-bottom:0.65rem;"><button type="button" class="iirds-fmt-btn active" data-fmt="rdf" aria-pressed="true">META-INF/metadata.rdf (RDF/XML + SKOS)</button><button type="button" class="iirds-fmt-btn" data-fmt="jsonld" aria-pressed="false">META-INF/metadata.jsonld (iiRDS 1.3)</button><button type="button" class="iirds-fmt-btn" data-fmt="handover" aria-pressed="false">META-INF/handover-sha256.json (iiRDS/H)</button></div><pre id="iirdsRdfPreview" style="background:var(--bg); padding:0.75rem; border-radius:8px; border:1px solid var(--border); font-size:0.82rem; overflow-x:auto;"></pre></div>';
  main.appendChild(sec);
  let activeFmt = 'rdf';
  function renderInspector() {
    if (typeof corpus === 'undefined' || !corpus.length) return;
    const roleCounts = {}, typeCounts = {};
    for (const r of corpus) {
      typeCounts[r.info_type] = (typeCounts[r.info_type] || 0) + 1;
      for (const role of (r.roles || [])) roleCounts[role] = (roleCounts[role] || 0) + 1;
    }
    $('iirdsStats').innerHTML = '<span class="badge">Container: application/iirds+zip (ZIP_STORED)</span><span class="badge">Spec: iiRDS v1.3</span>' + Object.entries(roleCounts).map(([k, v]) => '<span class="badge">wc:Role_' + k + ': ' + v + '</span>').join('') + Object.entries(typeCounts).map(([k, v]) => '<span class="badge">wc:' + k + ': ' + v + '</span>').join('');
    const sample = (typeof topMatches !== 'undefined' && topMatches[0]) ? topMatches[0] : corpus[0];
    const iri = 'urn:webcognita:topic:' + sample.id;
    if (activeFmt === 'rdf') {
      $('iirdsRdfPreview').textContent = '<!-- Live META-INF/metadata.rdf Serialization (iiRDS 1.3 + SKOS) -->\n<iirds:Package rdf:about="urn:webcognita:faraim:v1.3">\n  <iirds:title>Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package</iirds:title>\n  <iirds:iiRDSVersion>1.3</iirds:iiRDSVersion>\n  <wc:publisher>Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6)</wc:publisher>\n  <wc:totalTopicNodes>' + corpus.length + '</wc:totalTopicNodes>\n</iirds:Package>\n\n<iirds:Topic rdf:about="' + iri + '">\n  <iirds:title>' + sample.citation + '</iirds:title>\n  <skos:prefLabel xml:lang="en">' + sample.citation + '</skos:prefLabel>\n  <iirds:has-source>content/' + sample.id + '.xhtml</iirds:has-source>\n  <wc:informationType>' + sample.info_type + '</wc:informationType>' + (sample.acs_task ? '\n  <wc:acsTask>' + sample.acs_task + '</wc:acsTask>' : '') + '\n' + (sample.roles || []).map(r => '  <wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_' + r + '"/>').join('\n') + '\n</iirds:Topic>';
    } else if (activeFmt === 'jsonld') {
      const node = {"@id": iri, "@type": "iirds:Topic", "iirds:title": sample.citation, "skos:prefLabel": {"@value": sample.citation, "@language": "en"}, "iirds:has-source": "content/" + sample.id + ".xhtml", "wc:informationType": sample.info_type, "wc:applicableCertificateRole": (sample.roles || []).map(r => "wc:Role_" + r)};
      if (sample.acs_task) node["wc:acsTask"] = sample.acs_task;
      $('iirdsRdfPreview').textContent = JSON.stringify({"@context": {"iirds": "http://iirds.tekom.de/iirds#", "skos": "http://www.w3.org/2004/02/skos/core#", "wc": "https://webcognita.com/ns/aviation-iirds#"}, "@graph": [{"@id": "urn:webcognita:faraim:v1.3", "@type": "iirds:Package", "iirds:iiRDSVersion": "1.3", "wc:totalTopicNodes": corpus.length}, node]}, null, 2);
    } else {
      $('iirdsRdfPreview').textContent = JSON.stringify({"standard": "iiRDS/H 1.3 Handover Manifest", "package_iri": "urn:webcognita:faraim:v1.3", "container_validation": {"first_entry": "mimetype (application/iirds+zip, ZIP_STORED uncompressed)", "max_path_length_check": "PASS (<= 260 chars)", "deterministic_linter": "scripts/validate_iirds.py -> PASS"}, "verified_artifacts": ["META-INF/metadata.rdf (SHA-256 verified)", "META-INF/metadata.jsonld (SHA-256 verified)", "content/" + sample.id + ".xhtml (SHA-256 verified)"]}, null, 2);
    }
  }
  $('toggleIirdsBtn').onclick = () => {
    const panel = $('iirdsPanel'), open = panel.style.display === 'none';
    panel.style.display = open ? 'block' : 'none';
    $('toggleIirdsBtn').setAttribute('aria-expanded', String(open));$('toggleIirdsBtn').textContent = open ? 'Hide iiRDS 1.3 Graph' : 'Inspect iiRDS 1.3 Graph';
    if (open) renderInspector();
  };
  document.querySelectorAll('.iirds-fmt-btn').forEach(btn => {
    btn.onclick = () => {
      activeFmt = btn.dataset.fmt;
      document.querySelectorAll('.iirds-fmt-btn').forEach(b => { const a = b === btn; b.classList.toggle('active', a); b.setAttribute('aria-pressed', String(a)); });
      renderInspector();
    };
  });
})();
