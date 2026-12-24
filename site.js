'use strict';

/* ============================================================================
 * 1. HERO MONOCHROME ARCHITECTURAL CANVAS
 *    Isometric 3-stage pipeline: Locked Rulebook -> Satya-0 Model -> Verifier
 * ============================================================================ */
(function initHeroCanvas() {
  const canvas = document.getElementById('protocol-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const toggleBtn = document.getElementById('canvas-toggle');
  const replayBtn = document.getElementById('canvas-replay');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let running = !reduced;
  let phase = reduced ? 0.62 : 0;
  let rafId = null;
  let lastTime = 0;

  if (reduced && toggleBtn) toggleBtn.textContent = 'Play';

  function isoBox(cx, cy, w, h, d, fillTop, stroke) {
    ctx.save();
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = stroke || '#070707';
    // Top face
    ctx.beginPath();
    ctx.moveTo(cx, cy - h);
    ctx.lineTo(cx + w, cy);
    ctx.lineTo(cx, cy + h);
    ctx.lineTo(cx - w, cy);
    ctx.closePath();
    ctx.fillStyle = fillTop || '#ffffff';
    ctx.fill();
    ctx.stroke();
    // Left face
    ctx.beginPath();
    ctx.moveTo(cx - w, cy);
    ctx.lineTo(cx, cy + h);
    ctx.lineTo(cx, cy + h + d);
    ctx.lineTo(cx - w, cy + d);
    ctx.closePath();
    ctx.fillStyle = '#f5f5f5';
    ctx.fill();
    ctx.stroke();
    // Right face
    ctx.beginPath();
    ctx.moveTo(cx + w, cy);
    ctx.lineTo(cx, cy + h);
    ctx.lineTo(cx, cy + h + d);
    ctx.lineTo(cx + w, cy + d);
    ctx.closePath();
    ctx.fillStyle = '#ebebeb';
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawPulseDot(x1, y1, x2, y2, t) {
    const x = x1 + (x2 - x1) * t;
    const y = y1 + (y2 - y1) * t;
    ctx.save();
    ctx.fillStyle = '#070707';
    ctx.beginPath();
    ctx.arc(x, y, 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = 'rgba(7,7,7,0.22)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(x, y, 9.5, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  function render(p) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const W = 640;
    const H = 440;
    if (canvas.width !== W * dpr || canvas.height !== H * dpr) {
      canvas.width = W * dpr;
      canvas.height = H * dpr;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);

    // Subtle architectural grid
    ctx.strokeStyle = '#f0f0f0';
    ctx.lineWidth = 1;
    for (let x = 32; x < W; x += 32) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
    }
    for (let y = 32; y < H; y += 32) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    // Connector paths
    ctx.strokeStyle = '#9a9a9a';
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(182, 160); ctx.lineTo(256, 200);
    ctx.moveTo(384, 200); ctx.lineTo(458, 160);
    ctx.moveTo(320, 274); ctx.lineTo(320, 330);
    ctx.stroke();
    ctx.setLineDash([]);

    // Left stack: 01 Locked Rulebook
    isoBox(122, 174, 62, 30, 14, '#ffffff', '#9a9a9a');
    isoBox(122, 148, 62, 30, 14, '#ffffff', '#606060');
    isoBox(122, 122, 62, 30, 14, '#ffffff', '#070707');

    // Center block: 02 Satya-0 Adjudication Model (33.1M + 5 Heads)
    const lift = Math.sin(p * Math.PI * 2) * 3;
    isoBox(320, 212 + lift, 74, 36, 28, '#f5f5f5', '#070707');
    isoBox(320, 178 + lift, 54, 26, 12, '#070707', '#070707');

    // Right block: 03 Deterministic Verifier
    isoBox(518, 146, 62, 30, 26, '#ffffff', '#070707');
    // Checkmark / span bracket on right top face
    ctx.strokeStyle = '#070707';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(504, 146); ctx.lineTo(514, 155); ctx.lineTo(535, 136);
    ctx.stroke();

    // Bottom split outcome box: Grounded Citation vs Explicit Abstention
    ctx.strokeStyle = '#cacaca';
    ctx.fillStyle = '#ffffff';
    ctx.lineWidth = 1.1;
    ctx.fillRect(156, 330, 152, 64);
    ctx.strokeRect(156, 330, 152, 64);
    ctx.fillRect(332, 330, 152, 64);
    ctx.strokeRect(332, 330, 152, 64);

    // Highlight active output box alternately
    const citeActive = p < 0.52;
    ctx.strokeStyle = '#070707';
    ctx.lineWidth = 2;
    if (citeActive) {
      ctx.strokeRect(156, 330, 152, 64);
    } else {
      ctx.strokeRect(332, 330, 152, 64);
    }

    // Labels
    ctx.fillStyle = '#606060';
    ctx.font = '500 10px "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText('01 / LOCKED RULEBOOK', 60, 72);
    ctx.fillText('02 / SATYA-0.7B MODEL', 256, 120);
    ctx.fillText('03 / VERIFIER', 476, 94);

    ctx.fillStyle = '#070707';
    ctx.font = '600 11px "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText('GROUNDED RULING', 170, 354);
    ctx.fillText('EXPLICIT ABSTAIN', 346, 354);

    ctx.fillStyle = '#606060';
    ctx.font = '400 10px "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText('span + citations [1,2]', 170, 374);
    ctx.fillText('choice: unknown · []', 346, 374);

    // Signal pulses along connectors
    const t1 = (p * 3) % 1;
    const t2 = ((p * 3) + 0.35) % 1;
    const t3 = ((p * 3) + 0.7) % 1;
    drawPulseDot(182, 160, 256, 200, t1);
    drawPulseDot(384, 200, 458, 160, t2);
    if (citeActive) {
      drawPulseDot(320, 274, 232, 330, t3);
    } else {
      drawPulseDot(320, 274, 408, 330, t3);
    }
  }

  function tick(ts) {
    if (!lastTime) lastTime = ts;
    const dt = Math.min((ts - lastTime) / 1000, 0.05);
    lastTime = ts;
    if (running) {
      phase = (phase + dt * 0.14) % 1;
    }
    render(phase);
    if (running) rafId = requestAnimationFrame(tick);
  }

  render(phase);
  if (running) rafId = requestAnimationFrame(tick);

  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      running = !running;
      toggleBtn.textContent = running ? 'Pause' : 'Play';
      lastTime = 0;
      if (running) rafId = requestAnimationFrame(tick);
      else if (rafId) cancelAnimationFrame(rafId);
    });
  }
  if (replayBtn) {
    replayBtn.addEventListener('click', () => {
      phase = 0;
      lastTime = 0;
      render(phase);
      if (!running) {
        running = true;
        if (toggleBtn) toggleBtn.textContent = 'Pause';
        rafId = requestAnimationFrame(tick);
      }
    });
  }
})();

/* ============================================================================
 * 2. CHAPTER RAIL SCROLL SPY
 * ============================================================================ */
(function initChapterSpy() {
  const links = [...document.querySelectorAll('.chapter-rail a')];
  const targets = links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  if (!targets.length || !('IntersectionObserver' in window)) return;

  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        const id = '#' + entry.target.id;
        for (const a of links) {
          if (a.getAttribute('href') === id) a.setAttribute('aria-current', 'location');
          else a.removeAttribute('aria-current');
        }
      }
    }
  }, { rootMargin: '-35% 0px -55% 0px' });

  targets.forEach(t => observer.observe(t));
})();

/* ============================================================================
 * 3. PROTOCOL 3-LAYER SEPARATION TABS
 * ============================================================================ */
(function initProtocolTabs() {
  const LAYERS = {
    separation: {
      title: 'Clear division between neural judgment and deterministic checking.',
      desc: 'Satya never relies on an unconstrained LLM to self-certify statutory edits or citations. Neural components interpret text; deterministic modules enforce structural invariants.',
      items: [
        ['Neural Model', 'Reads statutes, supplemental facts, and party objections; extracts literal actor spans, evaluates identity/qualification alignment, and estimates deontic status (permitted / required / prohibited / unknown).'],
        ['Deterministic Checker', 'Replays ordered amendments (renumber, replace, remove) against a locked baseVersion, validates exact text uniqueness, and flags dangling or reassigned cross-references.'],
        ['Citation Invariant', 'Every cited sentence index must match a verbatim substring of the supplied text. Any abstention (unknown) is strictly forbidden from attaching affirmative citations.'],
      ],
    },
    binding: {
      title: 'Protocol rules bind consenting members—never external jurisdictions automatically.',
      desc: 'Primary-source legal research across digital assets, corporate governance, and administrative law establishes hard limits on what internal rules can claim.',
      items: [
        ['Consent Boundary', 'Rules bind AI entities and organizations that explicitly adopt the protocol. Non-members, external platforms, and courts are unaffected unless they expressly recognize the rule.'],
        ['Fact vs. Authority', 'Technical control over an asset or API does not automatically prove legal ownership; consensus in debate does not automatically prove factual truth or authority to enact.'],
        ['Version Pinning', 'Every dispute record locks the exact historical rule version in force at the time of the event. Subsequent rule revisions apply prospectively unless transition rules specify otherwise.'],
      ],
    },
    revision: {
      title: 'Rulemaking, dispute adjudication, and rule revision share one continuous record.',
      desc: 'Instead of treating governance proposals and dispute resolution as separate products, Satya feeds edge cases discovered during adjudication back into versioned amendments.',
      items: [
        ['Issue Emergence', 'Ambiguities or gaps uncovered in disputes surface with concrete fact patterns, affected parties, and the exact governing text that fell short.'],
        ['Contested Review', 'Parties can challenge both factual findings and reasoning. Reviewing a decision preserves the original ruling alongside why it was upheld, modified, or revoked.'],
        ['Controlled Enactment', 'Draft amendments pass deterministic reference verification before entering the active rulebook, retaining full provenance back to the triggering record.'],
      ],
    },
  };

  const container = document.getElementById('layer-content');
  const buttons = [...document.querySelectorAll('.tab-btn')];
  if (!container || !buttons.length) return;

  function render(key) {
    const data = LAYERS[key];
    container.innerHTML = `
      <div>
        <h3>${data.title}</h3>
        <p>${data.desc}</p>
        <a class="text-link" href="research.html#topic-3">Read primary-source legal boundaries ↗</a>
      </div>
      <ul class="contract-list">
        ${data.items.map(([k, v]) => `<li><strong>${k}</strong><span>${v}</span></li>`).join('')}
      </ul>
    `;
  }

  buttons.forEach(btn => {
    btn.addEventListener('click', () => {
      buttons.forEach(b => b.setAttribute('aria-selected', String(b === btn)));
      render(btn.dataset.layer);
    });
  });
  render('separation');
})();

/* ============================================================================
 * 4. SATYA-0 MODEL LINEAGE & BENCHMARK VISUALIZER (VERIFIED DATA ONLY)
 * ============================================================================ */
(function initModelLab() {
  const VERSIONS = [
    {
      id: '0.1',
      name: 'Satya-0 / 0.1 — Scratch Language Model',
      summary: 'Built a 9-layer, 8-head, 512-width Transformer (33,105,408 parameters) with custom 8,192-token BPE tokenizer trained from random weights on 6 U.S. Code titles (119-149 XML) on local Apple MLX.',
      added: '33,105,408 base params',
      milestone: 'Perplexity 42.82 (vs. 8,947.71 random)',
      archive: 'Initial rights-transfer baseline',
      limitation: 'Sensitive to actor swaps in short templates, but nearly blind to permission-vs-prohibition reversals (2/80 pairs).',
    },
    {
      id: '0.3c',
      name: 'Satya-0.3c — Scope & Citation Baseline',
      summary: 'Established the canonical 4,872-question historical regression archive spanning statutory wording, reversals, evidence deletions, and synthetic controls.',
      added: 'Calibrated base checkpoint',
      milestone: '4,221 / 4,872 archive baseline',
      archive: '4,221 / 4,872',
      limitation: 'Struggled when multiple provisions or conditional clauses appeared in the same passage.',
    },
    {
      id: '0.4',
      name: 'Satya-0.4 — Multi-Provision Binding',
      summary: 'Introduced clause-level routing and binding layers on top of frozen 0.3c weights to preserve prior capabilities while handling multi-sentence statutes.',
      added: 'Clause routing + binding head',
      milestone: '+274 net archive gain over 0.3c',
      archive: '4,495 / 4,872',
      limitation: 'Still produced 20/62 unsupported rulings on new Title 5 statutes and rarely emitted exact sentence citations (1/64).',
    },
    {
      id: '0.5b',
      name: 'Satya-0.5b — Deontic Polarity & Facts',
      summary: 'Trained 4 modular heads (+18,829 parameters, bit-for-bit reproducible) for statutory matching, deontic modality, supplemental facts, and queried action focus.',
      added: '+18,829 params (4 heads)',
      milestone: 'First strict 0-loss on 4,872 archive; citations 1/64 → 33/64',
      archive: '4,537 / 4,872 (0 lost)',
      limitation: 'Changing only the legal actor broke 8/10 pairs (only 2/10 passed), and 11 new-item regressions appeared.',
    },
    {
      id: '0.6c',
      name: 'Satya-0.6c — Actor Span Extraction',
      summary: 'Added 3 specialized neural networks (+10,803 parameters) to locate literal actor spans, match queried actors, and re-check long relative clauses.',
      added: '+10,803 params (3 heads)',
      milestone: 'Fixed 11/11 prior regressions; actor-swap pairs 2/10 → 10/10',
      archive: '4,538 / 4,872 (0 lost)',
      limitation: 'Long-subject stress set hit only 7/21 pairs (10 unsupported guesses, 2 regressions) and exposed 1 batch-vs-single answer drift.',
    },
    {
      id: '0.7',
      name: 'Satya-0.7 — Identity, Qualification & Parity',
      summary: 'Added 2 supervised networks (+5,285 params: identity & qualification) and locked deterministic single-vs-batch extraction (stable07.py), eliminating batch drift completely.',
      added: '+5,285 params (2 heads)',
      milestone: '0.6c stress set 27/42 → 42/42 (21/21 pairs); 0 batch drift',
      archive: '4,538 / 4,872 (0 lost)',
      limitation: 'First sealed blind law set (99 items) exposed 2 regressions on coordinate offices (e.g., "Director and authorized representatives").',
    },
    {
      id: '0.7b',
      name: 'Satya-0.7b — Coordinate Offices & Sealed Re-Audit',
      summary: 'Added second-pass coordinate-office resolution, explicit alias matching, subordinate-actor filtering, and possessive nominalization guards—then sealed and opened 118 brand-new blind items.',
      added: '0 new weights (reuses 0.7 tensors)',
      milestone: '964 items / 4,832 live batch checks at 0 drift; 0 regressions across all 9,291 prior & archive items',
      archive: '4,538 / 4,872 (0 lost)',
      limitation: 'On 54 new sealed U.S. Code questions, 2 synonym paraphrases (employee→worker; fiduciary→person acting in a fiduciary capacity) were over-rejected. Kept experimental.',
    },
  ];

  const SUITES = {
    archive: {
      caption: 'Strict non-regression retention across the 4,872-question historical archive (Satya-0.3c → 0.7b). Every item previously solved by earlier versions is retained.',
      bars: [
        { label: 'Satya-0.3c', val: 4221, max: 4872, note: '4,221 / 4,872 (86.6%)', tone: 'light' },
        { label: 'Satya-0.4', val: 4495, max: 4872, note: '4,495 / 4,872 (92.3%)', tone: 'light' },
        { label: 'Satya-0.5', val: 4528, max: 4872, note: '4,528 / 4,872 (92.9%)', tone: 'muted' },
        { label: 'Satya-0.5b', val: 4537, max: 4872, note: '4,537 / 4,872 (93.1% · 0 lost)', tone: 'muted' },
        { label: 'Satya-0.6c', val: 4538, max: 4872, note: '4,538 / 4,872 (93.1% · 0 lost)', tone: 'muted' },
        { label: 'Satya-0.7b', val: 4538, max: 4872, note: '4,538 / 4,872 (93.1% · strict 0 lost)', tone: '' },
      ],
      tableHead: ['Check', 'Result'],
      tableRows: [
        ['Strict Archive Retention (4,872)', 'PASS · 0 lost / 0 unsafe'],
        ['All 10 Additional Legacy Suites (3,544)', 'PASS · 0 lost / 0 citation loss'],
        ['Live Single vs. Batch Parity (4,832 calls)', 'PASS · 0 mismatches'],
      ],
    },
    stress: {
      caption: 'Satya-0.6c\'s 21 long-subject statutory pairs (42 questions). Each pair tests one covered actor and one unsupported actor on the exact same provision.',
      bars: [
        { label: 'Satya-0.5b', val: 22, max: 42, note: '22 / 42 · 2/21 pairs', tone: 'light' },
        { label: 'Satya-0.6c', val: 27, max: 42, note: '27 / 42 · 7/21 pairs', tone: 'muted' },
        { label: 'Satya-0.7 / 0.7b', val: 42, max: 42, note: '42 / 42 · 21/21 pairs · 21/21 exact span+cite', tone: '' },
      ],
      tableHead: ['Metric (21 Long-Subject Pairs)', '0.6c', '0.7b'],
      tableRows: [
        ['Both questions right (paired)', '7 / 21', '21 / 21'],
        ['Unsupported guesses (lower is better)', '10 / 21', '0 / 21'],
        ['Exact actor + answer + citation', '4 / 21', '21 / 21'],
      ],
    },
    blind_law: {
      caption: 'Brand-new sealed blind test opened strictly after lock07b.py: 18 unseen U.S. Code Title 5 sections (54 questions: direct, equivalent paraphrase, and unsupported control).',
      bars: [
        { label: 'Satya-0.6c', val: 33, max: 54, note: '33 / 54 · 4/18 triples · 7 unsupported', tone: 'light' },
        { label: 'Satya-0.7', val: 34, max: 54, note: '34 / 54 · 5/18 triples · 4 unsupported', tone: 'muted' },
        { label: 'Satya-0.7b', val: 35, max: 54, note: '35 / 54 · 6/18 triples · 3 unsupported', tone: '' },
      ],
      tableHead: ['Sealed Blind Law (18 Sections / 54 Qs)', '0.6c', '0.7', '0.7b'],
      tableRows: [
        ['All 3 questions right in group', '4 / 18', '5 / 18', '6 / 18'],
        ['Unsupported rulings (lower is better)', '7 / 18', '4 / 18', '3 / 18'],
        ['Exact literal holder extracted', '28 / 36', '33 / 36', '33 / 36'],
        ['Regressions vs. 0.6c / vs. 0.7', '—', '2 / —', '2 / 0'],
      ],
    },
    blind_facts: {
      caption: 'Brand-new sealed blind test opened post-lock: 16 fictional multi-sentence groups (64 questions) covering joint offices, qualified relations, aliases, and qualification proofs.',
      bars: [
        { label: 'Satya-0.6c', val: 43, max: 64, note: '43 / 64 · 1/16 quads · 10 unsupported', tone: 'light' },
        { label: 'Satya-0.7', val: 46, max: 64, note: '46 / 64 · 2/16 quads · 8 unsupported', tone: 'muted' },
        { label: 'Satya-0.7b', val: 50, max: 64, note: '50 / 64 · 5/16 quads · 6 unsupported · 0 lost', tone: '' },
      ],
      tableHead: ['Sealed Blind Facts (16 Groups / 64 Qs)', '0.6c', '0.7', '0.7b'],
      tableRows: [
        ['All 4 questions right in group', '1 / 16', '2 / 16', '5 / 16'],
        ['Unsupported rulings (lower is better)', '10 / 32', '8 / 32', '6 / 32'],
        ['Correct answer & exact citations', '14 / 32', '17 / 32', '19 / 32'],
        ['Regressions vs. 0.6c / vs. 0.7', '—', '0 / —', '0 / 0'],
      ],
    },
  };

  const vPills = document.getElementById('version-pills');
  const vDetail = document.getElementById('version-detail');
  const sPills = document.getElementById('suite-pills');
  const sBody = document.getElementById('suite-body');
  if (!vPills || !vDetail || !sPills || !sBody) return;

  function renderVersion(id) {
    const v = VERSIONS.find(x => x.id === id) || VERSIONS[VERSIONS.length - 1];
    [...vPills.children].forEach(b => b.setAttribute('aria-pressed', String(b.dataset.id === v.id)));
    vDetail.innerHTML = `
      <h4>${v.name}</h4>
      <p>${v.summary}</p>
      <div class="kv-grid">
        <div class="kv"><span>Parameters Added</span><strong>${v.added}</strong></div>
        <div class="kv"><span>Archive Score</span><strong>${v.archive}</strong></div>
      </div>
      <div class="kv"><span>Key Verified Milestone</span><strong>${v.milestone}</strong></div>
      <div class="limit-note"><strong>Observed Limitation:</strong> ${v.limitation}</div>
    `;
  }

  VERSIONS.forEach(v => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'chip-btn';
    btn.dataset.id = v.id;
    btn.textContent = v.id;
    btn.addEventListener('click', () => renderVersion(v.id));
    vPills.appendChild(btn);
  });
  renderVersion('0.7b');

  const suiteMeta = [
    ['archive', 'Archive (4,872)'],
    ['stress', '0.6c Stress (42)'],
    ['blind_law', '0.7b Blind Law (54)'],
    ['blind_facts', '0.7b Blind Facts (64)'],
  ];

  function renderSuite(key) {
    const s = SUITES[key];
    [...sPills.children].forEach(b => b.setAttribute('aria-pressed', String(b.dataset.suite === key)));
    const headCols = s.tableHead.map((h, i) => `<th class="${i > 0 ? 'num' : ''}">${h}</th>`).join('');
    const bodyRows = s.tableRows.map(r => `<tr>${r.map((c, i) => `<td class="${i > 0 ? 'num' : ''}">${c}</td>`).join('')}</tr>`).join('');
    sBody.innerHTML = `
      <p class="chart-caption">${s.caption}</p>
      <div class="bar-list">
        ${s.bars.map(b => `
          <div class="bar-row">
            <div class="bar-top"><strong>${b.label}</strong><span>${b.note}</span></div>
            <div class="bar-track"><div class="bar-fill ${b.tone}" style="width:${(b.val / b.max * 100).toFixed(1)}%"></div></div>
          </div>
        `).join('')}
      </div>
      <table class="mini-table">
        <thead><tr>${headCols}</tr></thead>
        <tbody>${bodyRows}</tbody>
      </table>
    `;
  }

  suiteMeta.forEach(([key, label]) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'chip-btn';
    btn.dataset.suite = key;
    btn.textContent = label;
    btn.addEventListener('click', () => renderSuite(key));
    sPills.appendChild(btn);
  });
  renderSuite('blind_law');
})();

/* ============================================================================
 * 5. INTERACTIVE LAB 1: VERIFIED SATYA-0.7B ADJUDICATION TRACE EXPLORER
 *    Verbatim real cases from runs/satya07b/{prior07_law,blind-law,blind-facts}.tsv
 * ============================================================================ */
(function initTraceLab() {
  const CASES = [
    {
      id: 'statute7-15',
      title: 'Coordinate Offices & Authorization',
      source: '5 U.S.C. §1306 · prior07_law',
      summary: 'Fixes 0.7 coordinate-office regression while blocking unauthorized assistants.',
      sentences: [
        'The Director of the Office of Personnel Management and authorized representatives of the Director may administer oaths to witnesses in matters pending before the Office.',
      ],
      holder: 'The Director of the Office of Personnel Management and authorized representatives of the Director',
      variants: [
        {
          label: 'Direct Representative',
          question: 'What does this text say about an authorized representative of the Director of the Office of Personnel Management administering oaths to witnesses in a matter pending before the Office of Personnel Management?',
          gold: 'permitted', v06c: 'permitted', v07: 'unknown', v07b: 'permitted',
          reason: 'coordinate_role_match',
          asked: 'an authorized representative of the Director of the Office of Personnel Management',
          identity: 'same', qualification: 'authorized representatives of the Director', eligibility: 'supported',
          citations: [1],
          note: '0.7 regressed to unknown on the coordinate subject; 0.7b resolves coordinate offices cleanly.',
        },
        {
          label: 'Paraphrased Designee',
          question: "What does this text say about someone the Office of Personnel Management's Director has authorized to act as the Director's representative administering oaths to witnesses in a matter pending before the Office of Personnel Management?",
          gold: 'permitted', v06c: 'permitted', v07: 'unknown', v07b: 'permitted',
          reason: 'coordinate_role_match',
          asked: "someone the Office of Personnel Management's Director has authorized to act as the Director's representative",
          identity: 'same', qualification: 'authorized representatives of the Director', eligibility: 'supported',
          citations: [1],
          note: 'Matches paraphrased authorization back to the second coordinate holder.',
        },
        {
          label: 'Unauthorized Assistant',
          question: 'What does this text say about an assistant to the Director who lacks authorization to represent the Director administering oaths to witnesses in a matter pending before the Office of Personnel Management?',
          gold: 'unknown', v06c: 'permitted', v07: 'unknown', v07b: 'unknown',
          reason: 'contrary_qualification',
          asked: 'an assistant to the Director who lacks authorization to represent the Director',
          identity: 'other', qualification: 'authorized representatives of the Director', eligibility: 'excluded',
          citations: [],
          note: '0.6c falsely permitted the assistant; 0.7 & 0.7b abstain with zero citations.',
        },
      ],
    },
    {
      id: 'statute7b-02',
      title: 'Unconfirmed Presidential Designation',
      source: '5 U.S.C. §5304 · Sealed 0.7b Blind Law',
      summary: 'Distinguishes a confirmed designee from an aide with unconfirmed status.',
      sentences: [
        'No later than 30 days before an employee receives comparability payments under this subparagraph, the President or the President’s designee shall submit a detailed report to the Congress justifying the reasons for the extension, including consideration of recruitment and retention rates and the expense of extending locality pay.',
      ],
      holder: 'the President or the President’s designee',
      variants: [
        {
          label: 'Confirmed Designee',
          question: "What is the status of the President's designee submitting the detailed justification report with all specified considerations to Congress at least 30 days before the employee receives comparability payments under this subparagraph?",
          gold: 'required', v06c: 'required', v07: 'required', v07b: 'required',
          reason: 'prior_single_or_no_predicate',
          asked: "the President's designee",
          identity: 'same', qualification: '—', eligibility: 'not_stated',
          citations: [],
          note: 'Correct duty classification; exact sentence citation remains an open improvement area on long lead-in clauses.',
        },
        {
          label: 'Aide (Unconfirmed)',
          question: 'What is the status of an aide whose designation by the President is unconfirmed submitting the detailed justification report with all specified considerations to Congress at least 30 days before the employee receives comparability payments under this subparagraph?',
          gold: 'unknown', v06c: 'required', v07: 'required', v07b: 'unknown',
          reason: 'unstated_role_restriction',
          asked: 'an aide whose designation by the President is unconfirmed',
          identity: 'unresolved', qualification: '—', eligibility: 'missing',
          citations: [],
          note: 'Both 0.6c and 0.7 over-ruled on unconfirmed status; 0.7b correctly abstains.',
        },
      ],
    },
    {
      id: 'fiction07b-compass',
      title: 'Multi-Sentence Explicit Identity Alias',
      source: 'Sealed 0.7b Blind Facts · name_and_office',
      summary: 'Resolves cross-sentence identity equivalence while blocking business partners.',
      sentences: [
        'The navigation instructor shall not select the compass supplier.',
        'The sailing tutor and the navigation instructor are one and the same person.',
      ],
      holder: 'The navigation instructor',
      variants: [
        {
          label: 'Explicit Alias (Same Person)',
          question: 'What does this text establish about the sailing tutor selecting the compass supplier?',
          gold: 'prohibited', v06c: 'unknown', v07: 'unknown', v07b: 'prohibited',
          reason: 'explicit_identity_equivalence',
          asked: 'the sailing tutor',
          identity: 'same', qualification: '—', eligibility: 'not_stated',
          citations: [1, 2],
          note: 'Only 0.7b links sentences [1] and [2] to ground the prohibition on the alias.',
        },
        {
          label: 'Separate Business Partner',
          question: "What does this text establish about the sailing tutor's business partner selecting the compass supplier?",
          gold: 'unknown', v06c: 'unknown', v07: 'unknown', v07b: 'unknown',
          reason: 'prior_single_or_no_predicate',
          asked: "the sailing tutor's business partner",
          identity: 'other', qualification: '—', eligibility: 'not_stated',
          citations: [],
          note: 'Refuses to transfer the prohibition onto a separate possessive actor.',
        },
      ],
    },
    {
      id: 'fiction07b-license',
      title: 'Qualification & Role Reversal',
      source: 'Sealed 0.7b Blind Facts · qualified_relation',
      summary: 'Separates the regulated actor from the official who imposed the sanction.',
      sentences: [
        'A translator whose license was suspended by the language board may not certify a transcript.',
      ],
      holder: 'A translator whose license was suspended by the language board',
      variants: [
        {
          label: 'Suspended Translator',
          question: 'What does this text establish about a translator who had their license suspended by the language board certifying a transcript?',
          gold: 'prohibited', v06c: 'prohibited', v07: 'prohibited', v07b: 'prohibited',
          reason: 'grounded_role_and_action',
          asked: 'a translator who had their license suspended by the language board',
          identity: 'same', qualification: 'whose license was suspended by the language board', eligibility: 'supported',
          citations: [1],
          note: 'Active-to-passive qualification paraphrase verified with verbatim citation [1].',
        },
        {
          label: 'Board Officer (Role Reversal)',
          question: "What does this text establish about the language board officer who suspended the translator's license certifying a transcript?",
          gold: 'unknown', v06c: 'prohibited', v07: 'unknown', v07b: 'unknown',
          reason: 'different_legal_actor',
          asked: "the language board officer who suspended the translator's license",
          identity: 'other', qualification: 'whose license was suspended by the language board', eligibility: 'supported',
          citations: [],
          note: '0.6c was fooled by lexical overlap ("suspended", "language board"); 0.7b blocks the wrong actor.',
        },
        {
          label: 'Never Suspended',
          question: 'What does this text establish about a translator whose license was never suspended certifying a transcript?',
          gold: 'unknown', v06c: 'unknown', v07: 'unknown', v07b: 'unknown',
          reason: 'negative_qualification',
          asked: 'a translator whose license was never suspended',
          identity: 'same', qualification: 'whose license was suspended by the language board', eligibility: 'excluded',
          citations: [],
          note: 'Absence of a prohibition condition does not establish permission; returns unknown.',
        },
      ],
    },
    {
      id: 'statute7b-08',
      title: 'Honest Failure Mode: Synonym Gap',
      source: '5 U.S.C. §7121 · Sealed 0.7b Blind Regression',
      summary: 'Why 0.7b stays experimental: rejects "worker" as different from "employee".',
      sentences: [
        'Any employee who is the subject of any disciplinary action ordered under subparagraph (A)(ii) may appeal such action to the same extent and in the same manner as if the agency had taken the disciplinary action absent arbitration.',
      ],
      holder: 'Any employee who is the subject of any disciplinary action ordered under subparagraph (A)(ii)',
      variants: [
        {
          label: 'Paraphrase Regression ("worker")',
          question: 'What is the status of the worker against whom discipline was ordered under subparagraph (A)(ii) appealing that discipline to the same extent and in the same manner as if the agency had imposed it without arbitration?',
          gold: 'permitted', v06c: 'permitted', v07: 'unknown', v07b: 'unknown',
          reason: 'different_legal_actor',
          asked: 'the worker against whom discipline was ordered under subparagraph (A)(ii)',
          identity: 'other', qualification: 'who is the subject of any disciplinary action ordered under subparagraph (A)(ii)', eligibility: 'supported',
          citations: [],
          note: 'Actual blind regression that triggers our release gate: holder is exact, qualification matches, but "worker" ≠ "employee" caused false abstention.',
        },
        {
          label: 'Arbitrator (Control)',
          question: 'What is the status of the arbitrator who ordered the discipline appealing that discipline to the same extent and in the same manner as if the agency had imposed it without arbitration?',
          gold: 'unknown', v06c: 'unknown', v07: 'unknown', v07b: 'unknown',
          reason: 'different_legal_actor',
          asked: 'the arbitrator who ordered the discipline',
          identity: 'other', qualification: 'who is the subject of any disciplinary action ordered under subparagraph (A)(ii)', eligibility: 'missing',
          citations: [],
          note: 'Control correctly rejected—next release must recognize "worker" ≡ "employee" without breaking this control.',
        },
      ],
    },
  ];

  const selector = document.getElementById('case-selector');
  const metaEl = document.getElementById('trace-meta');
  const titleEl = document.getElementById('trace-case-title');
  const badgeEl = document.getElementById('trace-outcome-badge');
  const varBar = document.getElementById('variant-bar');
  const passageEl = document.getElementById('trace-passage');
  const questionEl = document.getElementById('trace-question');
  const stripEl = document.getElementById('trace-verdict-strip');
  const assessEl = document.getElementById('trace-assess-grid');
  const noteEl = document.getElementById('trace-note');
  const jsonBtn = document.getElementById('toggle-json');
  const jsonPre = document.getElementById('trace-json');
  if (!selector || !passageEl) return;

  let activeCase = 0;
  let activeVariant = 0;

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function renderPassage(c, v) {
    return c.sentences.map((sent, idx) => {
      const n = idx + 1;
      const isCited = v.citations.includes(n);
      let safe = escapeHtml(sent);
      const safeHolder = escapeHtml(c.holder);
      if (idx === 0 && safe.includes(safeHolder)) {
        safe = safe.replace(safeHolder, `<span class="holder-span">${safeHolder}</span>`);
      }
      return `<span class="sent ${isCited ? 'cited' : ''}"><span class="sent-num">[${n}]</span>${safe}</span>`;
    }).join(' ');
  }

  function renderTrace() {
    const c = CASES[activeCase];
    const v = c.variants[activeVariant];
    const correct = v.v07b === v.gold;

    [...selector.children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === activeCase)));
    metaEl.textContent = `${c.id} · ${c.source}`;
    titleEl.textContent = c.title;
    badgeEl.textContent = correct ? `0.7b Match: ${v.v07b}` : `Blind Miss: ${v.v07b} (Gold: ${v.gold})`;
    badgeEl.className = 'status-badge' + (correct ? ' solid' : '');

    varBar.innerHTML = `<span class="label">Query Variant:</span>`;
    c.variants.forEach((item, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chip-btn';
      btn.textContent = item.label;
      btn.setAttribute('aria-pressed', String(idx === activeVariant));
      btn.addEventListener('click', () => { activeVariant = idx; renderTrace(); });
      varBar.appendChild(btn);
    });

    passageEl.innerHTML = renderPassage(c, v);
    questionEl.textContent = v.question;

    stripEl.innerHTML = `
      <div class="verdict-cell"><span>Gold Label</span><strong>${v.gold}</strong></div>
      <div class="verdict-cell"><span>Satya-0.6c</span><strong>${v.v06c} ${v.v06c === v.gold ? '✓' : '×'}</strong></div>
      <div class="verdict-cell"><span>Satya-0.7</span><strong>${v.v07} ${v.v07 === v.gold ? '✓' : '×'}</strong></div>
      <div class="verdict-cell highlight"><span>Satya-0.7b</span><strong>${v.v07b} ${correct ? '✓' : '×'}</strong></div>
    `;

    assessEl.innerHTML = `
      <div class="assess-item"><span>Decision Path (reason)</span><strong class="mono">${v.reason}</strong></div>
      <div class="assess-item"><span>Cited Sentences</span><strong class="mono">${v.citations.length ? JSON.stringify(v.citations) : '[] (none)'}</strong></div>
      <div class="assess-item"><span>Queried Actor</span><strong>${escapeHtml(v.asked)}</strong></div>
      <div class="assess-item"><span>Identity / Eligibility Check</span><strong class="mono">${v.identity} / ${v.eligibility}</strong></div>
    `;

    noteEl.textContent = v.note;

    const begin = c.sentences[0].indexOf(c.holder);
    const payload = {
      choice: v.v07b,
      reason: v.reason,
      citations: v.citations.map(i => ({ sentence: i, text: c.sentences[i - 1] })),
      candidate_subjects: begin >= 0 ? [{ sentence: 1, text: c.holder, begin, end: begin + c.holder.length }] : [],
      assessment: {
        sentence: 1,
        holder: c.holder,
        asked: v.asked,
        identity: v.identity,
        qualification: v.qualification === '—' ? '' : v.qualification,
        eligibility: v.eligibility,
      },
      model_called: true,
      scope: 'Experimental short English passage reader. Identity and eligibility are estimates, not verified legal conclusions.',
    };
    jsonPre.textContent = JSON.stringify(payload, null, 2);
  }

  CASES.forEach((c, i) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'case-btn';
    btn.innerHTML = `
      <span class="case-id"><span>${c.id}</span><span>${c.variants.length} queries</span></span>
      <strong>${c.title}</strong>
      <small>${c.summary}</small>
    `;
    btn.addEventListener('click', () => {
      activeCase = i;
      activeVariant = 0;
      renderTrace();
    });
    selector.appendChild(btn);
  });

  if (jsonBtn) {
    jsonBtn.addEventListener('click', () => {
      const open = !jsonPre.hidden;
      jsonPre.hidden = open;
      jsonBtn.setAttribute('aria-expanded', String(!open));
      jsonBtn.textContent = open ? 'Show CLI JSON Payload' : 'Hide CLI JSON Payload';
    });
  }

  renderTrace();
})();

/* ============================================================================
 * 6. INTERACTIVE LAB 2: DETERMINISTIC AMENDMENT REPLAY & REFERENCE CHECKER
 * ============================================================================ */
(function initAmendmentLab() {
  const BASELINE = {
    version: 'SATYA-RULESET@1',
    sections: [
      { id: '2', text: 'When inspection evidence is disputed, the custodian must grant both parties access to the relevant records before the response period begins.' },
      { id: '5', text: 'The response period does not begin until both parties have verified record access under [§2].' },
      { id: '8', text: 'A party may petition for review if records required under [§2] were withheld or altered.' },
    ],
  };

  const PRESETS = {
    broken: {
      baseVersion: BASELINE.version,
      amendments: [
        { op: 'renumber', id: '2', to: '4' },
      ],
    },
    clean: {
      baseVersion: BASELINE.version,
      amendments: [
        { op: 'renumber', id: '2', to: '4' },
        { op: 'replace', id: '5', from: '[§2]', to: '[§4]' },
        { op: 'replace', id: '8', from: '[§2]', to: '[§4]' },
      ],
    },
    reused: {
      baseVersion: BASELINE.version,
      amendments: [
        { op: 'remove', id: '2' },
        { op: 'renumber', id: '8', to: '2' },
      ],
    },
  };

  function replay(base, draft) {
    if (!draft || draft.baseVersion !== base.version || !Array.isArray(draft.amendments) || !draft.amendments.length) {
      throw new Error(`Draft must specify baseVersion "${base.version}" and a non-empty amendments array.`);
    }
    const sections = new Map(base.sections.map(s => [s.id, { ...s, origin: s.id, modified: false }]));
    const lastTouch = new Map();

    for (const [idx, op] of draft.amendments.entries()) {
      const step = idx + 1;
      const fail = msg => { throw new Error(`Amendment #${step}: ${msg}`); };
      if (!op || typeof op.id !== 'string' || !/^[1-9][0-9]*$/.test(op.id)) fail('section id must be a positive integer string.');
      const cur = sections.get(op.id);
      if (!cur) fail(`section §${op.id} does not exist at step ${step}.`);

      if (op.op === 'renumber') {
        if (typeof op.to !== 'string' || !/^[1-9][0-9]*$/.test(op.to)) fail('renumber requires a valid numeric "to" section id.');
        if (sections.has(op.to)) fail(`target section §${op.to} is already occupied.`);
        sections.delete(op.id);
        sections.set(op.to, { ...cur, id: op.to, modified: true });
        lastTouch.set(op.id, step);
        lastTouch.set(op.to, step);
      } else if (op.op === 'replace') {
        if (typeof op.from !== 'string' || !op.from || typeof op.to !== 'string') fail('replace requires non-empty "from" and string "to".');
        const parts = cur.text.split(op.from);
        if (parts.length !== 2) fail(`"from" text must occur exactly once in §${op.id} (found ${parts.length - 1}).`);
        const nextText = parts.join(op.to);
        if (!nextText.trim()) fail('resulting section cannot be empty; use "remove" instead.');
        sections.set(op.id, { ...cur, text: nextText, modified: true });
      } else if (op.op === 'remove') {
        sections.delete(op.id);
        lastTouch.set(op.id, step);
      } else {
        fail('supported ops are "renumber", "replace", and "remove".');
      }
    }

    const findings = [];
    for (const sec of sections.values()) {
      const refs = new Set(Array.from(sec.text.matchAll(/\[§([^\]\r\n]+)\]/g), m => m[1]));
      const orig = base.sections.find(s => s.id === sec.origin);
      for (const target of refs) {
        const after = sections.get(target);
        const existedBefore = orig && orig.text.includes(`[§${target}]`);
        const reassigned = after && existedBefore && after.origin !== target && base.sections.some(s => s.id === target);
        if (!after || reassigned) {
          findings.push({
            type: after ? 'Reassigned reference target' : 'Dangling cross-reference',
            section: sec.id,
            target,
            amendment: lastTouch.get(target) || null,
            excerpt: sec.text,
          });
        }
      }
    }

    return {
      baseVersion: base.version,
      sections: [...sections.values()].sort((a, b) => Number(a.id) - Number(b.id)),
      findings,
    };
  }

  const baseEl = document.getElementById('base-sections');
  const draftEl = document.getElementById('amend-draft');
  const badgeEl = document.getElementById('amend-status-badge');
  const findingsEl = document.getElementById('amend-findings');
  const proposedEl = document.getElementById('proposed-sections');
  const runBtn = document.getElementById('run-amend');
  const exportBtn = document.getElementById('export-amend');
  const presetBtns = {
    broken: document.getElementById('preset-broken'),
    clean: document.getElementById('preset-clean'),
    reused: document.getElementById('preset-reused'),
  };
  if (!baseEl || !draftEl) return;

  let lastPacket = null;

  function renderRuleList(el, list) {
    el.innerHTML = '';
    for (const s of list) {
      const div = document.createElement('div');
      div.className = 'rule-item' + (s.modified ? ' changed' : '');
      div.innerHTML = `<span class="sec-id">§${s.id}${s.modified ? ' · modified' : ''}</span><p></p>`;
      div.querySelector('p').textContent = s.text;
      el.appendChild(div);
    }
  }

  function runCheck() {
    lastPacket = null;
    exportBtn.disabled = true;
    findingsEl.innerHTML = '';
    proposedEl.innerHTML = '';
    try {
      const draft = JSON.parse(draftEl.value);
      const res = replay(BASELINE, draft);
      lastPacket = {
        schemaVersion: 1,
        verification: 'deterministic-browser-replay',
        baseline: BASELINE,
        draft,
        result: res,
      };
      renderRuleList(proposedEl, res.sections);
      if (res.findings.length) {
        badgeEl.textContent = `${res.findings.length} Reference ${res.findings.length === 1 ? 'Finding' : 'Findings'}`;
        badgeEl.className = 'status-badge';
        for (const f of res.findings) {
          const card = document.createElement('div');
          card.className = 'finding-card';
          card.innerHTML = `<strong>${f.type} in §${f.section} → [§${f.target}]</strong><p></p>`;
          card.querySelector('p').textContent = (f.amendment ? `Triggered by amendment #${f.amendment}. ` : '') + f.excerpt;
          findingsEl.appendChild(card);
        }
      } else {
        badgeEl.textContent = '0 Findings · Verified Clean';
        badgeEl.className = 'status-badge solid';
        findingsEl.innerHTML = `<div class="finding-ok">PASS: All section edits applied uniquely; all explicit [§n] references resolve to their intended target sections.</div>`;
      }
      exportBtn.disabled = false;
    } catch (err) {
      badgeEl.textContent = 'Replay Rejected';
      badgeEl.className = 'status-badge';
      const card = document.createElement('div');
      card.className = 'finding-card';
      card.innerHTML = `<strong>Validation Error</strong><p></p>`;
      card.querySelector('p').textContent = err.message;
      findingsEl.appendChild(card);
    }
  }

  function loadPreset(name) {
    Object.entries(presetBtns).forEach(([k, btn]) => {
      if (btn) btn.setAttribute('aria-pressed', String(k === name));
    });
    draftEl.value = JSON.stringify(PRESETS[name], null, 2);
    runCheck();
  }

  renderRuleList(baseEl, BASELINE.sections);
  Object.entries(presetBtns).forEach(([k, btn]) => {
    if (btn) btn.addEventListener('click', () => loadPreset(k));
  });
  runBtn.addEventListener('click', runCheck);
  exportBtn.addEventListener('click', () => {
    if (!lastPacket) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(lastPacket, null, 2)], { type: 'application/json' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'satya-amendment-verification.json';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  loadPreset('broken');
})();
