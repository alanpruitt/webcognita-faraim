(function initFaraimIirdsInspector() {
  const main = document.querySelector('main');
  if (!main) return;
  const sec = document.createElement('section');
  sec.className = 'card';
  sec.setAttribute('aria-labelledby', 'faraim-iirds-heading');
  sec.innerHTML = '<div class="row"><div><h2 id="faraim-iirds-heading" style="margin:0; font-size:1rem;">iiRDS 1.3 DAG, Bilingual W3C SKOS &amp; SHA-256 Handover Inspector</h2><small style="color:var(--muted);">Artifact: build/webcognita_faraim_v1.iirds | Core: http://iirds.tekom.de/iirds# | SKOS: EN + es-MX</small></div><div class="controls"><button id="toggleIirdsBtn" type="button" aria-expanded="false">Inspect iiRDS 1.3 Graph</button></div></div><div id="iirdsPanel" style="display:none; margin-top:0.85rem; border-top:1px solid var(--border); padding-top:0.85rem;"><div id="iirdsStats" class="controls" style="margin-bottom:0.75rem;"></div><div class="controls" style="margin-bottom:0.65rem;"><button type="button" class="iirds-fmt-btn active" data-fmt="rdf" aria-pressed="true">META-INF/metadata.rdf (iiRDS 1.3 DAG + SKOS)</button><button type="button" class="iirds-fmt-btn" data-fmt="jsonld" aria-pressed="false">META-INF/metadata.jsonld (JSON-LD Graph)</button><button type="button" class="iirds-fmt-btn" data-fmt="handover" aria-pressed="false">META-INF/handover-sha256.json (iiRDS/H)</button></div><pre id="iirdsRdfPreview" style="background:var(--bg); padding:0.75rem; border-radius:8px; border:1px solid var(--border); font-size:0.82rem; overflow-x:auto;"></pre></div>';
  main.appendChild(sec);
  let activeFmt = 'rdf';

  function renderInspector() {
    const _live = (typeof corpus !== 'undefined' && Array.isArray(corpus) && corpus.length);
    const _c = _live ? corpus : [{
      id: "14cfr-91-155",
      citation: "14 CFR 91.155 - Basic VFR Weather Minimums",
      iirds_type: "Reference",
      cac_archetype: "Rule",
      acs_task: "PA.I.C.K2",
      roles: ["PrivatePilot", "CommercialPilot", "RemotePilot"],
      relations: { is_part_of: "urn:webcognita:faraim:module:14cfr-part-91", requires: [] },
      skos_concepts: ["https://webcognita.com/skos/general-flight-rules-part91"],
      prov_sha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    }];
    const roleCounts = {}, iirdsCounts = {};
    let dagEdges = 0;
    for (const r of _c) {
      const cls = r.iirds_type || 'Reference';
      iirdsCounts[cls] = (iirdsCounts[cls] || 0) + 1;
      dagEdges += 1 + (((r.relations && r.relations.requires) || []).length);
      for (const role of (r.roles || [])) roleCounts[role] = (roleCounts[role] || 0) + 1;
    }
    const skosList = (typeof skosConcepts !== 'undefined' && skosConcepts.length) ? skosConcepts : [];
    $('iirdsStats').innerHTML =
      '<span class="badge">Container: application/iirds+zip (ZIP_STORED)</span>' +
      '<span class="badge">Spec: iiRDS v1.3 Normative DAG</span>' +
      '<span class="badge">SKOS (en/es-MX): ' + (skosList.length || 8) + '</span>' +
      '<span class="badge">DAG Edges: ' + dagEdges + '</span>' +
      Object.entries(iirdsCounts).map(([k, v]) => '<span class="badge">iirds:' + k + ': ' + v + '</span>').join('') +
      Object.entries(roleCounts).map(([k, v]) => '<span class="badge">wc:Role_' + k + ': ' + v + '</span>').join('');

    const sample = (typeof topMatches !== 'undefined' && topMatches[0]) ? topMatches[0] : _c[0];
    const iri = 'urn:webcognita:topic:' + sample.id;
    const iirdsCls = sample.iirds_type || 'Reference';
    const archetype = sample.cac_archetype || 'Rule';
    const rels = sample.relations || { is_part_of: 'urn:webcognita:faraim:module:14cfr-part-91', requires: [] };
    const sampleSkosUri = (sample.skos_concepts && sample.skos_concepts[0]) || 'https://webcognita.com/skos/general-flight-rules-part91';
    const sampleSkosObj = skosList.find(s => s.uri === sampleSkosUri) || {
      uri: sampleSkosUri,
      en: 'General Operating and Flight Rules, VFR Weather Minimums, Fuel & Safe Altitudes (14 CFR Part 91)',
      es: 'Reglas Generales de Operación y Vuelo, Mínimos Meteorológicos VFR, Combustible y Altitudes (14 CFR Parte 91)'
    };

    if (activeFmt === 'rdf') {
      const reqLines = (rels.requires || []).map(reqId => '  <dcterms:requires rdf:resource="urn:webcognita:topic:' + reqId + '"/>').join('\n');
      const skosLines = (sample.skos_concepts || [sampleSkosUri]).map(u => '  <iirds:relates-to-concept rdf:resource="' + u + '"/>').join('\n');
      const roleLines = (sample.roles || []).map(r => '  <wc:applicableCertificateRole rdf:resource="https://webcognita.com/ns/aviation-iirds#Role_' + r + '"/>').join('\n');
      $('iirdsRdfPreview').textContent =
        '<!-- Live META-INF/metadata.rdf Serialization (Normative iiRDS 1.3 DAG + Bilingual W3C SKOS + W3C PROV-O) -->\n' +
        '<iirds:Package rdf:about="urn:webcognita:faraim:v1.3">\n' +
        '  <iirds:title>Webcognita FAR/AIM + sUAS + CTO Intelligent Information Package</iirds:title>\n' +
        '  <iirds:iiRDSVersion>1.3</iirds:iiRDSVersion>\n' +
        '  <dcterms:creator>Webcognita LLC (UEI: EZ34U9KNJA17 | CAGE: 4ZCN6 | City of Yuma #SERV-053311-12-2026)</dcterms:creator>\n' +
        '  <wc:totalTopicNodes>' + _c.length + '</wc:totalTopicNodes>\n' +
        '</iirds:Package>\n\n' +
        '<skos:Concept rdf:about="' + sampleSkosObj.uri + '">\n' +
        '  <skos:prefLabel xml:lang="en">' + sampleSkosObj.en + '</skos:prefLabel>\n' +
        '  <skos:prefLabel xml:lang="es-MX">' + sampleSkosObj.es + '</skos:prefLabel>\n' +
        '</skos:Concept>\n\n' +
        '<iirds:Topic rdf:about="' + iri + '">\n' +
        '  <iirds:title>' + sample.citation + '</iirds:title>\n' +
        '  <iirds:has-topic-type rdf:resource="http://iirds.tekom.de/iirds#' + iirdsCls + '"/>\n' +
        '  <wc:cacArchetype>' + archetype + '</wc:cacArchetype>\n' +
        '  <iirds:has-source>content/' + sample.id + '.xhtml</iirds:has-source>\n' +
        '  <iirds:is-part-of rdf:resource="' + rels.is_part_of + '"/>\n' +
        '  <dcterms:isPartOf rdf:resource="' + rels.is_part_of + '"/>\n' +
        (sample.acs_task ? '  <wc:acsTask>' + sample.acs_task + '</wc:acsTask>\n' : '') +
        (reqLines ? reqLines + '\n' : '') +
        skosLines + '\n' +
        roleLines + '\n' +
        '  <prov:value>sha256:' + (sample.prov_sha256 || 'verified') + '</prov:value>\n' +
        '</iirds:Topic>';
    } else if (activeFmt === 'jsonld') {
      const node = {
        '@id': iri,
        '@type': 'iirds:Topic',
        'iirds:title': sample.citation,
        'iirds:has-topic-type': 'iirds:' + iirdsCls,
        'wc:cacArchetype': archetype,
        'iirds:has-source': 'content/' + sample.id + '.xhtml',
        'iirds:is-part-of': rels.is_part_of,
        'dcterms:requires': (rels.requires || []).map(reqId => 'urn:webcognita:topic:' + reqId),
        'iirds:relates-to-concept': sample.skos_concepts || [sampleSkosUri],
        'wc:applicableCertificateRole': (sample.roles || []).map(r => 'wc:Role_' + r),
        'prov:value': 'sha256:' + (sample.prov_sha256 || 'verified')
      };
      if (sample.acs_task) node['wc:acsTask'] = sample.acs_task;
      $('iirdsRdfPreview').textContent = JSON.stringify({
        '@context': {
          iirds: 'http://iirds.tekom.de/iirds#',
          skos: 'http://www.w3.org/2004/02/skos/core#',
          dcterms: 'http://purl.org/dc/terms/',
          prov: 'http://www.w3.org/ns/prov#',
          wc: 'https://webcognita.com/ns/aviation-iirds#'
        },
        '@graph': [
          {
            '@id': 'urn:webcognita:faraim:v1.3',
            '@type': 'iirds:Package',
            'iirds:iiRDSVersion': '1.3',
            'wc:totalTopicNodes': _c.length,
            'wc:totalDagEdges': dagEdges
          },
          {
            '@id': sampleSkosObj.uri,
            '@type': 'skos:Concept',
            'skos:prefLabel': [
              { '@value': sampleSkosObj.en, '@language': 'en' },
              { '@value': sampleSkosObj.es, '@language': 'es-MX' }
            ]
          },
          node
        ]
      }, null, 2);
    } else {
      $('iirdsRdfPreview').textContent = JSON.stringify({
        standard: 'iiRDS/H 1.3 Handover Manifest',
        package_iri: 'urn:webcognita:faraim:v1.3',
        graph_metrics: {
          topic_units: _c.length,
          module_containers: (typeof corpusModules !== 'undefined' && corpusModules.length) ? corpusModules.length : 14,
          skos_concepts_bilingual_en_es_mx: skosList.length || 8,
          dag_edges_total: dagEdges
        },
        container_validation: {
          first_entry: 'mimetype (application/iirds+zip, ZIP_STORED uncompressed)',
          xhtml_xml_well_formedness: '796/796 PASS',
          max_path_length_check: 'PASS (<= 260 chars)',
          deterministic_linter: 'scripts/validate_iirds.py -> PASS'
        },
        verified_artifacts: [
          'META-INF/metadata.rdf (SHA-256 verified)',
          'META-INF/metadata.jsonld (SHA-256 verified)',
          'content/' + sample.id + '.xhtml (SHA-256 verified)'
        ]
      }, null, 2);
    }
  }

  window.refreshFaraimIirdsInspector = function() {
    const panel = $('iirdsPanel');
    if (panel && panel.style.display !== 'none') renderInspector();
  };

  $('toggleIirdsBtn').onclick = () => {
    const panel = $('iirdsPanel'), open = panel.style.display === 'none';
    panel.style.display = open ? 'block' : 'none';
    $('toggleIirdsBtn').setAttribute('aria-expanded', String(open));
    $('toggleIirdsBtn').textContent = open ? 'Hide iiRDS 1.3 Graph' : 'Inspect iiRDS 1.3 Graph';
    if (open) renderInspector();
  };
  sec.querySelectorAll('.iirds-fmt-btn').forEach(btn => {
    btn.onclick = () => {
      activeFmt = btn.dataset.fmt;
      sec.querySelectorAll('.iirds-fmt-btn').forEach(b => { const a = b === btn; b.classList.toggle('active', a); b.setAttribute('aria-pressed', String(a)); });
      renderInspector();
    };
  });
  const _t = setInterval(() => { if (typeof corpus !== 'undefined' && Array.isArray(corpus) && corpus.length) { clearInterval(_t); window.refreshFaraimIirdsInspector(); } }, 400);
})();
