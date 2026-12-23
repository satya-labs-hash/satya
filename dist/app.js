'use strict';

const main = document.querySelector('main');
const dialog = document.querySelector('dialog');
const demoMode = new URLSearchParams(location.search).get('mode')==='demo';
const storageKey = demoMode ? 'satya-adjudication-demo-v1' : 'satya-adjudication-preview-v1';
document.querySelector('.mode').textContent = demoMode ? 'Demo workspace' : 'Design preview';
if (demoMode) {
  document.querySelector('footer span:last-child').textContent = 'Demo records are fictional. Changes are saved in the demo workspace in this browser.';
}
const labels = { overview:'Workspace', rules:'Rulebook', cases:'Disputes', decisions:'Decisions & reviews', ecosystem:'Protocol adoption' };
const categories = { rules:'Rule issue', cases:'Dispute' };
const tabs = { overview:'Overview', materials:'Evidence', positions:'Positions & responses', decision:'Decision', review:'Review', execution:'Execution', activity:'Activity' };
const seedRule = {
  id:'rule-01', title:'Member submissions and responses', version:'0.1', scope:'Satya preview protocol members',
  text:'Before making a decision involving two or more parties, give the affected parties access to the evidence and an opportunity to respond. Address objections that could change the outcome. Keep the matter pending if parties have not had a chance to respond, key evidence is missing, or authority has not been established.',
};
const demoRecords = createDemoRecords();
let records = demoMode ? structuredClone(demoRecords) : [];
try {
  const saved = JSON.parse(localStorage.getItem(storageKey));
  if (Array.isArray(saved)) records = saved.map(localizeSavedRecord);
} catch {}

function localizeSavedRecord(record) {
  // Translate only application-generated fields. Free text entered by users stays as written.
  const names = new Map([
    ['同意', 'Agree'], ['不同意', 'Disagree'], ['补充说明', 'Clarification'],
    ['对请求作出判断', 'Decide the request'], ['材料不足，暂缓判断', 'Deferred for lack of evidence'],
    ['超出协议受理范围', 'Outside the protocol’s scope'],
    ['维持', 'Uphold'], ['修改', 'Modify'], ['撤销', 'Revoke'],
    ['添加材料', 'Add evidence'], ['登记意见', 'Record a position'], ['登记回应', 'Record a response'],
    ['录入演练决定', 'Record a demo decision'], ['登记落实安排', 'Record an execution plan'],
    ['登记复核理由', 'Record review grounds'], ['记录演练复核结论', 'Record the demo review outcome'],
  ]);
  const label = value => names.get(value) ?? value;
  const ruleDemo = demoRecords.find(item => item.id === 'DEMO-RULE');
  const caseDemo = demoRecords.find(item => item.id === 'DEMO-CASE');
  const ruleSnapshots = [
    seedRule,
    caseDemo.rule,
    {...caseDemo.rule, id:'DEMO-RULE@2', version:'Demo v2', text:ruleDemo.review.amendment},
  ];
  const localizeRule = rule => {
    const translated = ruleSnapshots.find(snapshot => snapshot.id === rule?.id);
    return translated ? {...rule, ...translated} : rule;
  };
  const seed = demoMode ? demoRecords.find(item => item.id === record.id) : undefined;
  const localizeEvidence = entry => seed?.evidence.find(sample => sample.at === entry.at) ?? entry;
  const localizePosition = entry => seed?.arguments.find(sample => sample.at === entry.at) ??
    {...entry, position:label(entry.position)};
  const decision = record.decision
    ? seed?.decision.at === record.decision.at
      ? seed.decision
      : {...record.decision, disposition:label(record.decision.disposition), sources:record.decision.sources && {
        materials:record.decision.sources.materials.map(localizeEvidence),
        objections:record.decision.sources.objections.map(localizePosition),
      }}
    : undefined;
  const review = seed?.review && (!record.review || seed.review.at === record.review.at)
    ? seed.review
    : record.review && {...record.review, disposition:label(record.review.disposition)};
  const item = seed ? {...record, title:seed.title, subject:seed.subject, other:seed.other,
    request:seed.request, facts:seed.facts} : record;

  return {
    ...item,
    rule:localizeRule(record.rule),
    revises:localizeRule(record.revises),
    evidence:record.evidence.map(localizeEvidence),
    arguments:record.arguments.map(localizePosition),
    log:record.log.map(entry => ({...entry, label:label(entry.label)})),
    decision,
    review,
    executionPlans:record.executionPlans?.map(entry =>
      seed?.executionPlans?.find(sample => sample.at === entry.at) ?? entry) ?? seed?.executionPlans,
  };
}
let activeTab = 'Overview';
let toastTimer;
let processPaused = false;
const listFilters = new Map();

const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[char]);
const stamp = () => new Date().toISOString();
const date = value => new Intl.DateTimeFormat('en', { dateStyle:'medium', timeStyle:'short' }).format(new Date(value));
const empty = text => '<p class="empty">' + text + '</p>';
const panel = (title, body, action = '') => '<section class="panel"><div class="panel-head"><h2>' + title + '</h2>' + action + '</div>' + body + '</section>';
const button = (action, text, primary = false) =>
  '<button class="' + (primary ? 'primary' : 'secondary') + '" data-action="' + action + '">' + text + '</button>';
const link = (href, text, primary = false) =>
  '<a class="btn ' + (primary ? 'primary' : 'secondary') + '" href="' + href + '">' + text + '</a>';
const badge = (text, style = '') => '<span class="pill ' + style + '">' + text + '</span>';
const head = (title, description, action = '') =>
  '<div class="heading"><div><h1>' + title + '</h1><p class="lede muted">' + description + '</p></div><div class="actions">' + action + '</div></div>';

function route() {
  const [page = 'overview', id = '', tab = 'overview', target = ''] = location.hash.slice(1).split('/');
  return { page: Object.hasOwn(labels,page) ? page : 'overview', id, tab: Object.hasOwn(tabs,tab) || (page==='rules' && tab==='compare') ? tab : 'overview', target };
}

function inform(message) {
  const toast = document.querySelector('#toast');
  toast.textContent = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.textContent = '', 4000);
}

function persist() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(records));
    return true;
  } catch {
    inform('Could not save. Your entries are still in the form and can be copied.');
    return false;
  }
}

function pendingObjections(item) {
  return item.arguments.some(entry=>entry.position==='Disagree' && !entry.response);
}

function status(item) {
  if (pendingObjections(item)) return ['Awaiting response','warn'];
  if (item.review?.outcome) return ['Review recorded','good'];
  if (item.review) return ['Review requested','warn'];
  if (item.decision?.disposition==='Deferred for lack of evidence') return ['Awaiting evidence','warn'];
  if (item.decision?.disposition==='Outside the protocol’s scope') return ['Outside scope','gray'];
  if (item.decision) return ['Demo decision','gray'];
  return ['Collecting evidence',''];
}

function rows(items, fallback, targetTab = '', queueLabel = '') {
  return items.length ? items.map(item => {
    const [label, tone] = status(item);
    return '<a class="row" href="#' + item.kind + '/' + item.id + (targetTab?'/'+targetTab:'') + '"><div><strong>' + esc(item.title) +
      '</strong><p>' + categories[item.kind] + ' · ' + esc(item.subject) + ' · ' + date(item.created) +
      '</p></div>' + (queueLabel ? badge(queueLabel,'warn') : badge(label,tone)) + '</a>';
  }).join('') : empty(fallback);
}

function recordQueue() {
  const groups = [
    {name:'Awaiting response', tab:'positions', matches:item=>pendingObjections(item)},
    {name:'Awaiting review', tab:'review', matches:item=>item.review && !item.review.outcome},
    {name:'Awaiting evidence', tab:'decision', matches:item=>!item.review?.outcome && item.decision?.disposition==='Deferred for lack of evidence'},
  ];
  const assigned = new Set();
  const sections = groups.map(group=>{
    const list = records.filter(item=>!assigned.has(item.id) && group.matches(item));
    list.forEach(item=>assigned.add(item.id));
    if (!list.length) return '';
    return '<section class="queue-section"><h3>'+group.name+' <span>'+list.length+'</span></h3>'+
      rows(list,'',group.tab,group.name)+'</section>';
  }).filter(Boolean);
  if (!sections.length) return '';
  return panel('Pending items',sections.join(''));
}

function overview() {
  const queue = recordQueue();
  const recent = [...records].sort((left,right)=>{
    const lastActivity = item=>item.log.at(-1)?.at || item.created;
    return lastActivity(right).localeCompare(lastActivity(left));
  });
  const routes = [
    ['Rules and revisions','See why rules were made, how objections were answered, and what changed between versions.','View the rulebook','#rules','rule'],
    ['Dispute files','Read what both parties claim, the evidence they submitted, and their responses.','View dispute files','#cases','case'],
    ['Decisions & reviews','See the reasons for a decision and whether review changed it.','View decision records','#decisions','decision'],
  ].map(([name,description,action,url,icon])=>
    '<a class="module-link module-'+icon+'" href="'+url+'"><span class="module-art" aria-hidden="true"></span>'+
    '<div class="module-copy"><h3>'+name+'</h3><p>'+description+'</p><span class="module-action">'+action+'</span></div></a>').join('');
  const guidePrefix = demoMode ? '' : '?mode=demo';
  const originalSample = demoRecords[0];
  const sample = demoMode ? records.find(record=>record.id===originalSample.id) || originalSample : originalSample;
  const [sampleStatus,sampleTone] = status(sample);
  const reviewedSample = Boolean(sample.review?.outcome);
  const summary = sample.review?.outcome || sample.decision?.outcome || sample.request;
  const sampleUrl = guidePrefix+'#cases/'+sample.id;
  const hero = `<section class="home-intro">
    <div class="home-copy">
      <h1><span>AI law and</span><span>adjudication workspace</span></h1>
      <p class="lede">File a rule issue, record objections and responses, and use a specific rule version to handle a dispute. Trace demo decisions back to the evidence, record a review, or export the record.</p>
      <div class="actions">${button('new-case','File a dispute',true)}${button('new-rule','File a rule issue')}</div>
    </div>
    <section class="case-preview" aria-labelledby="sample-heading">
      <div class="sample-header"><span>${demoMode?'Adjudication demo':'Start the adjudication demo'}</span><span class="code">${esc(sample.id)}</span></div>
      <div class="sample-inner">
        <div class="sample-title"><h2 id="sample-heading">${esc(sample.title)}</h2>${badge(sampleStatus,sampleTone)}</div>
        <p>${esc(summary)}</p>
        <div class="sample-rule"><span>${reviewedSample?'Cited in the original decision':'Applicable rule'}</span> <a href="${guidePrefix}#rules/${esc(sample.rule.id)}">${esc(sample.rule.title)} <span class="code">${esc(sample.rule.version)}</span></a></div>
      </div>
      <div class="sample-footer">${link(sampleUrl+(reviewedSample?'/review':'/decision'),reviewedSample?'View the review outcome':'View the demo decision')}${link(sampleUrl+'/materials','View evidence from both parties')}</div>
    </section>
  </section>`;
  const stages = [
    'Identify the applicable rule','Check evidence from both parties','Explain the decision','Review and correct','Record what was carried out',
  ].map((label,index)=>'<li><span aria-hidden="true">'+String(index+1).padStart(2,'0')+'</span>'+label+'</li>').join('');
  const process = '<section class="process-strip'+(processPaused?' paused':'')+'" aria-labelledby="process-heading">'+
    '<div class="process-header"><h2 id="process-heading">How a dispute is handled</h2>'+
    '<button class="motion-toggle" data-motion-toggle aria-controls="dispute-steps">'+
    (processPaused?'Resume scrolling':'Pause scrolling')+'</button></div>'+
    '<div class="process-window" id="dispute-steps"><div class="process-track"><ol>'+stages+'</ol>'+
    '<ol aria-hidden="true">'+stages+'</ol></div></div></section>';
  return hero+'<section class="product-modules" aria-labelledby="products-heading"><h2 id="products-heading">Product features</h2><div class="module-grid">'+routes+'</div></section>'+
    process+
    '<div class="grid workspace-grid"><div class="stack">'+queue+
    panel('Recent items',rows(recent.slice(0,6),'New rule issues, disputes, and updates appear here.'))+'</div>'+
    '<aside class="stack home-aside" aria-label="Protocol and documentation">'+
    panel('Protocol and documentation','<div class="resource-list"><a href="#ecosystem">Protocol adoption</a>'+
      '<a href="product-requirements.html">Product guide</a></div>')+
    '</aside></div>';

}

function listing(page) {
  const rules = page === 'rules';
  const decisions = page === 'decisions';
  const description = rules ? 'Browse rule text, scope, and rulemaking records.' : decisions ?
    'See the reasons for decisions, their effect under the protocol, and review status.' : 'Check evidence from both parties, disputed facts, and what happens next.';
  const filters = ['All stages',...(decisions?[]:['Collecting evidence']),'Awaiting response','Demo decision','Awaiting evidence','Outside scope','Review requested','Review recorded'];
  const saved = listFilters.get(page);
  return head(labels[page], description, decisions ? '' : button(rules?'new-rule':'new-case', rules?'File a rule issue':'File a dispute',true)) +
    '<div class="toolbar list-toolbar"><label>Search '+(rules?'rules and records':'issues')+
    '<input type="search" id="search" value="'+esc(saved?.query)+'" placeholder="'+(rules?'Title, version, wording, or ID':'Title, party, or ID')+'"></label>'+
    '<label>'+ (rules?'Rulemaking stage':'Case stage') +'<select id="filter">' +
    filters.map(label=>'<option'+(label===saved?.stage?' selected':'')+'>'+label+'</option>').join('') + '</select></label>'+
    '<button class="secondary" id="clear-filters" type="button">Clear filters</button></div>'+
    '<p class="results-summary muted" id="results-summary" role="status"></p>'+
    '<div class="stack">'+(rules ? panel('Rule text','<div id="rule-results"></div>') : '')+
    panel(rules?'Rulemaking records':decisions?'Decision records':'Dispute files','<div id="results"></div>')+'</div>';
}

function filterList() {
  const { page } = route();
  const result = document.querySelector('#results');
  if (!result) return;
  const query = document.querySelector('#search').value;
  const q = query.trim().toLowerCase();
  const v = document.querySelector('#filter').value;
  listFilters.set(page,{query,stage:v});
  const limited = Boolean(q || v!=='All stages');
  document.querySelector('#clear-filters').disabled = !query && !limited;
  const items = records.filter(r =>
    (page==='decisions' ? r.decision : r.kind===page) &&
    [r.title,r.subject,r.other,r.id].some(x=>String(x??'').toLowerCase().includes(q)) &&
    (v==='All stages' || status(r)[0]===v)
  );
  const noRecords = page==='cases' ? 'File a dispute to record evidence from both parties and track progress here.' :
    page==='decisions' ? 'Demo decisions appear here once recorded.' : 'File a rule issue to see the rulemaking record here.';
  result.innerHTML = rows(items,limited ? 'No matching records. Clear the filters or choose a different stage.' : noRecords,page==='decisions'?'decision':'');
  const ruleResult = document.querySelector('#rule-results');
  const summary = document.querySelector('#results-summary');
  if (!ruleResult) {
    summary.textContent = items.length === 1 ? 'Found 1 record' : 'Found '+items.length+' records';
    return;
  }
  const rules = availableRules().filter(rule=>
    [rule.id,rule.title,rule.version,rule.text].some(value=>value.toLowerCase().includes(q)));
  ruleResult.innerHTML = rules.length ? rules.map(rule=>{
    const excerpt = rule.text.length>74 ? rule.text.slice(0,74)+'…' : rule.text;
    return '<a class="row rule-row" href="#rules/'+esc(rule.id)+'"><div><strong>'+esc(rule.title)+
      '</strong><p>'+esc(excerpt)+'</p></div><div class="row-meta"><span class="code">'+esc(rule.version)+'</span>'+
      badge(rule.withdrawn?'Revoked':'Demo text','gray')+'</div></a>';
  }).join('') : empty('No rules match your search.');
  summary.textContent = 'Found '+rules.length+' rule texts and '+items.length+' rulemaking records';

}

function definition(fields) {
  return '<dl class="definition">' + fields.map(([key,value]) => '<dt>'+key+'</dt><dd>'+value+'</dd>').join('') + '</dl>';
}

function note(text) { return '<p class="callout">'+text+'</p>'; }

function article(title, text, sub = '') {
  return '<article class="record"><h3>'+esc(title)+'</h3>' + (sub ? '<div class="code">'+esc(sub)+'</div>' : '') +
    '<p>'+esc(text)+'</p></article>';
}

function ruleDetails(rule, history) {
  const source = history ? link('#rules/'+history.id,'View the rulemaking record') : '';
  const revise = button('revise-rule','File a revision issue');
  const compare = rule.previous ? link('#rules/'+rule.id+'/compare','Compare with the previous version') : '';
  const primary = rule.withdrawn ? '' : button('case-from-rule','File a dispute under this version',true);
  const actions = revise+compare+source+button('export-rule','Export rule');
  const revisions = records.filter(entry=>entry.kind==='rules' && entry.revises?.id===rule.id);
  const prior = rule.previous ? '<p class="muted">Previous version '+ruleVersionLink(rule.previous)+'</p>' : '';
  const later = availableRules().filter(entry=>entry.previous?.id===rule.id);
  const forward = later.length ? '<div class="related-versions"><h3>Revisions based on this version</h3>'+
    later.map(entry=>'<div>'+ruleVersionLink(entry)+' '+link('#rules/'+entry.id+'/compare','Compare versions')+'</div>').join('')+'</div>' : '';
  const body = '<div class="panel-body stack">'+prior+'<div class="rule-reading">'+esc(rule.text)+'</div>'+forward+'</div>';
  return '<nav class="breadcrumbs" aria-label="Current location"><a href="#rules">Rulebook</a><span aria-hidden="true">/</span>'+
    '<span class="code" aria-current="page">'+esc(rule.id)+'</span></nav>'+
    head(esc(rule.title),esc(rule.version),primary)+
    '<div class="actions rule-actions" role="group" aria-label="Rule actions">'+actions+'</div>'+
    '<div class="grid"><div class="stack">'+panel('Rule text',body)+
    (revisions.length ? panel('Related revision issues',rows(revisions,'')) : '')+'</div>' +
    panel('Scope and status','<div class="panel-body">'+definition([
      ['Applies to',esc(rule.scope || 'Preview protocol members')],['Version',esc(rule.version)],['Effect',badge(rule.withdrawn?'Revoked in the demo':'Demo text','gray')],['Authority','Preview workspace']
    ])+'</div>')+'</div>';
}

function changedText(before, after) {
  const first = Array.from(before);
  const second = Array.from(after);
  const commonLimit = Math.min(first.length,second.length);
  let start = 0;
  let end = 0;
  while (start<commonLimit && first[start]===second[start]) start++;
  while (start+end<commonLimit && first.at(-1-end)===second.at(-1-end)) end++;
  const mark = (parts,tone) => {
    const limit=parts.length-end;
    const change=parts.slice(start,limit).join('');
    return esc(parts.slice(0,start).join(''))+
      (change ? '<mark class="rule-change '+tone+'">'+esc(change)+'</mark>' : '')+
      esc(parts.slice(limit).join(''));
  };
  return [mark(first,'before'),mark(second,'after')];
}

function compareRuleVersions(current, history) {
  const previous = availableRules().find(rule=>rule.id===current.previous?.id);
  const back = link('#rules/'+current.id,'Back to rule');
  if (!previous) return head('Comparison unavailable','The previous version of this rule is unavailable.',back);
  const reason = current.id.endsWith('@2') ? history?.review?.outcome : history?.decision?.reason;
  const [before,after] = changedText(previous.text,current.text);
  const content = (rule,label,body) => panel(label,
    '<div class="panel-body stack"><div class="version-identity"><h3>'+esc(rule.title)+'</h3>'+
    '<span class="code">'+esc(rule.id)+' · '+esc(rule.version)+'</span></div>'+
    '<div class="rule-reading">'+body+'</div>'+
    '<a class="inline-link" href="#rules/'+esc(rule.id)+'">Open '+esc(rule.version)+'</a></div>');
  return head('Compare rule versions','Compare '+esc(previous.version)+' with '+esc(current.version),back)+
    (reason?'<section class="comparison-reason"><h2>Recorded reason for revision</h2><p>'+esc(reason)+
    '</p>'+link('#rules/'+history.id+(current.id.endsWith('@2')?'/review':'/decision'),'Open the source of the revision reason')+'</section>':'')+
    '<p class="muted comparison-caption">'+(previous.text===current.text?'The two versions have identical text.':'Changes are highlighted in both versions.')+'</p>'+
    '<div class="rule-compare">'+content(previous,'Previous wording',before)+content(current,'Current wording',after)+'</div>';
}

function availableRules() {
  const versions = [seedRule];
  for (const item of records.filter(r=>r.kind==='rules' && r.decision)) {
    const first = {id:item.id+'@1',title:item.title,version:'Demo v1',text:item.decision.outcome,
      withdrawn:item.review?.disposition==='Revoke'};
    if (item.revises) {
      const {id,title,version}=item.revises;
      first.previous={id,title,version};
    }
    versions.push(first);
    if (item.review?.amendment) {
      const previous={id:first.id,title:first.title,version:first.version};
      versions.push({id:item.id+'@2',title:item.title,version:'Demo v2',text:item.review.amendment,previous});
    }
  }
  return versions;
}

function ruleVersionLink(rule) {
  const id=rule.id==='rule-01' || rule.id.includes('@') ? rule.id : rule.id+'@1';
  return '<a href="#rules/'+esc(id)+'">'+esc(rule.title)+'</a> · '+esc(rule.version);
}

function materialRecord(material, id = '') {
  return '<article class="record material-record"'+(id?' id="'+id+'" tabindex="-1"':'')+'><h3>'+esc(material.title)+'</h3>'+
    definition([['Submitted by',esc(material.subject)],['Source',esc(material.source)],['Recorded at',date(material.at)]])+
    '<p>'+esc(material.text)+'</p></article>';
}

function decisionSources(item) {
  const {decision} = item;
  if (!decision.sources) return note('This earlier demo decision has no evidence list.');
  const {materials, objections} = decision.sources;
  const citedMaterials = materials.map(material=>{
    const index = item.evidence.findIndex(entry=>['title','subject','source','at','text'].every(key=>entry[key]===material[key]));
    const jump = index<0 ? '' : '<a class="inline-link citation-link" href="'+detailUrl(item,'materials/material-'+(index+1))+'">View in the case file: '+esc(material.title)+'</a>';
    return '<div>'+materialRecord(material)+jump+'</div>';
  }).join('');
  const citedObjections = objections.map(entry=>{
    const index = item.arguments.findIndex(argument=>['subject','at','text'].every(key=>argument[key]===entry[key]));
    const jump = index<0 ? '' : '<a class="inline-link citation-link" href="'+detailUrl(item,'positions/opinion-'+(index+1))+'">View the case objection from '+esc(entry.subject)+'</a>';
    return '<div class="position-thread">'+article('Objection from '+entry.subject,entry.text)+article('Response recorded at the time of decision',entry.response)+jump+'</div>';
  }).join('');
  return '<details class="record" id="citations"'+(route().target==='citations'?' open':'')+'><summary>Cited evidence ('+materials.length+') and answered objections ('+objections.length+')</summary>'+
    '<div class="stack sources">'+
    (citedMaterials || '<p class="muted">No additional evidence was selected for this decision.</p>')+citedObjections+
    '</div></details>';
}

function decisionMaterialFields(item) {
  if (!item.evidence.length) return '<p class="muted">No additional evidence is available to cite.</p>';
  return '<fieldset class="material-options"><legend>Evidence relied on</legend>'+
    item.evidence.map((material,index)=>'<label class="check"><input type="checkbox" name="materials" value="'+index+
      '"><span>'+esc(material.title)+'<small>'+esc(material.source)+'</small></span></label>').join('')+'</fieldset>';
}

function executionUnavailable(item) {
  return item.decision?.disposition==='Outside the protocol’s scope' || item.review?.disposition==='Revoke';
}

function executionDetails(item) {
  if (!item.decision) return note('A decision has not been recorded. You can review the evidence and positions in the meantime.');
  const plans = item.executionPlans || [];
  const current = plans.at(-1);
  const lastReview = item.review?.closed;
  const superseded = current && lastReview && current.at <= lastReview && item.review.disposition!=='Uphold';
  const notAdmitted = item.decision.disposition==='Outside the protocol’s scope';
  const revoked = item.review?.disposition==='Revoke';
  let condition = 'This demo decision has no authorization for execution under the protocol.';
  if (notAdmitted) condition = 'This issue is outside the protocol’s scope, so it does not proceed to execution.';
  else if (revoked) condition = 'The original decision was revoked in demo review. Earlier execution plans are retained for reference.';
  else if (item.review && !lastReview) condition = 'The review is still open. Confirm the final result before execution.';
  else if (item.review?.disposition==='Modify') condition = 'The review modified the original decision. Check the execution conditions against the new outcome.';
  else if (item.decision.disposition==='Deferred for lack of evidence') condition = 'This decision is awaiting evidence. You can record an execution plan as a draft.';

  return note(condition) +
    (current ? '<section class="record stack"><h3>'+ (superseded || revoked?'Original execution plan':'Latest execution plan') +'</h3>'+
      definition([
        ['Responsible party',esc(current.owner)],['Proposed action',esc(current.action)],
        ['Execution prerequisites',esc(current.prerequisite)],['Proof of completion required',esc(current.receipt)],
        ['Recorded at',date(current.at)],['Status',badge(superseded || revoked?'Historical record':'Demo draft','gray')],
      ])+'</section>' : '<p class="muted">No execution plan has been recorded.</p>') +
    (plans.length>1 ? '<details class="record"><summary>View earlier plans ('+(plans.length-1)+')</summary>'+
      '<div class="stack sources">'+plans.slice(0,-1).reverse().map(p=>article(p.owner+' · '+p.action,
        'Execution prerequisites: '+p.prerequisite+'\nProof of completion required: '+p.receipt,date(p.at))).join('')+'</div></details>' : '');
}

function detailUrl(item, tab = '') {
  return '#'+item.kind+'/'+item.id+(tab?'/'+tab:'');
}

function nextAction(item) {
  const go = (tab, text, primary = false) => activeTab===tabs[tab] ? '' : link(detailUrl(item,tab),text,primary);
  if (pendingObjections(item)) return ['An objection needs a response','Review the other party’s position and record a response.',go('positions','View the objection',true)];
  if (item.review?.outcome) {
    const result = {
      Uphold: ['Review upheld the original decision','You can read the review reasons and the original decision.'],
      Modify: ['Review modified the original decision','Compare the original decision with the reviewed record.'],
      Revoke: ['Review revoked the original decision','The original decision and execution plan remain in the history.'],
    }[item.review.disposition] || ['Review complete','The original decision and the review outcome are both available.'];
    return [...result,activeTab===tabs.decision?'':go('review','View the review outcome')];
  }
  if (item.review) return ['Review grounds recorded','The case retains the original decision and its citations.',go('review','Open review',true)];
  if (item.decision?.disposition==='Deferred for lack of evidence') {
    return ['Awaiting additional evidence','Add evidence or facts that the decision identifies as missing.',go('materials','Add supporting evidence',true)];
  }
  if (item.decision) return ['Demo decision recorded','You can request review of the facts, procedure, or rule application.',go('review','View review options')];
  return ['Evidence is being collected','Add the missing evidence and record the positions of affected parties.',go('materials','View evidence',true)];
}

function reviewDetails(item) {
  if (!item.decision) return note('After a demo decision is recorded, you can request review of the facts, rule, or procedure.');
  if (!item.review) {
    return '<div class="review-intro">'+note('The review preserves the original decision and its citations. Review reasons, outcomes, and changes are recorded separately.')+
      '<div class="actions">'+button('review','Record review grounds',true)+link(detailUrl(item,'decision'),'View the original decision')+'</div></div>';
  }
  return article('Review grounds',item.review.reason,date(item.review.at))+
    (item.review.outcome ? article('Demo review outcome',item.review.outcome,[item.review.disposition,date(item.review.closed)].filter(Boolean).join(' · '))+
      (item.review.amendment ? '<div class="actions">'+link('#rules/'+item.id+'@2','View the revised rule')+'</div>' : '') :
      (pendingObjections(item) ? note('Answer open objections before recording the review outcome.') :
        '<div class="actions">'+button('review-outcome','Record the demo review outcome',true)+'</div>'))+
    '<a class="inline-link" href="'+detailUrl(item,'decision')+'">Return to the original decision</a>';
}

function decisionDetails(item, ruleLink) {
  const decision = item.decision;
  if (!decision) return pendingObjections(item) ?
    note('An objection remains unanswered. Record a response before entering a demo decision.') :
    note('You can record a demo decision now. An official decision requires an adjudication model authorized by the protocol.');
  const title = item.review?.outcome ? 'Original decision before review' : item.kind==='rules'?'Proposed rule text':'Demo decision';
  const flags = decision.disposition ? badge(esc(decision.disposition),
    decision.disposition==='Deferred for lack of evidence'?'warn':'gray') : '';
  const reviewNotice = item.review?.outcome ? '<div class="decision-review-banner">'+
    badge(({Uphold:'Upheld on review', Modify:'Modified on review', Revoke:'Revoked on review'})[item.review.disposition] || 'Review recorded','gray')+
    '<a class="inline-link" href="'+detailUrl(item,'review')+'">View review grounds and outcome</a></div>' : '';
  return reviewNotice+'<section class="decision-lead"><div class="decision-heading"><h3>'+title+'</h3>'+flags+'</div><p>'+
    esc(decision.outcome)+'</p><span class="code">'+date(decision.at)+'</span></section>'+
    article('Reasons and basis',decision.reason)+
    (decision.unknown ? article('Facts still in question',decision.unknown) : '')+
    (decision.next ? article('Next steps',decision.next) : '')+
    (item.kind==='cases' ? '<p class="reference-line">Applicable rule '+ruleLink+'</p>' : '')+
    decisionSources(item)+
    (decision.criterion ? article('Value trade-offs',decision.criterion) : '')+
    '<p class="muted decision-footnote">This demo decision is not in effect and has not been carried out.</p>'+
    '<div class="actions">'+(item.review?.outcome?'':link(detailUrl(item,'review'),item.review?'View the review record':'Go to review'))+
    link(detailUrl(item,'execution'),'View the execution plan')+button('export-decision','Export the decision record')+
    (item.kind==='rules' ? link('#rules/'+item.id+'@1','View Demo v1') : '')+'</div>';
}

function detail(item) {
  const rule = item.rule || seedRule;
  const ruleLink = ruleVersionLink(rule);
  const [label,tone] = status(item);
  const [nextTitle,nextText,nextLink] = nextAction(item);
  const timeline = [['Issue filed',item.created], ...item.log.map(x=>[x.label,x.at])];
  const reviewStages = [['Record review grounds',item.review?.at],['Record the demo review outcome',item.review?.closed]];
  for (const [label,at] of reviewStages) {
    if (at && !timeline.some(([event,time])=>event===label && time===at)) timeline.push([label,at]);
  }
  timeline.sort(([,before],[,after])=>before.localeCompare(after));
  const summaries = {
    'Overview': () => article(item.kind==='rules'?'Why a rule is needed':'Requested outcome',item.request) +
      article(item.kind==='rules'?'Gap in the current rule':'Factual claims',item.facts) +
      (item.kind==='cases' ? article('Rule text at filing',rule.text,rule.version) : '') +
      (item.revises ? '<div class="record stack"><h3>Rule being revised</h3><div>'+ruleVersionLink(item.revises)+
        '</div><p>'+esc(item.revises.text)+'</p></div>' : ''),
    'Evidence': () => item.evidence.length ? item.evidence.map((record,index)=>materialRecord(record,'material-'+(index+1))).join('') : empty('No additional evidence has been recorded.'),
    'Positions & responses': () => item.arguments.length ? item.arguments.map((e,i)=>
      '<section class="position-thread" id="opinion-'+(i+1)+'" tabindex="-1">'+article(e.subject+' · '+(e.position || 'Position'),e.text,date(e.at)) +
      (e.response ? article('Response recorded',e.response) : button('reply-'+i,'Record a response'))+'</section>'
    ).join('') : empty('No positions have been recorded.'),
    'Decision': () => decisionDetails(item,ruleLink),
    'Review': () => reviewDetails(item),
    'Execution': () => executionDetails(item),
    'Activity': () => '<ol class="timeline">'+timeline.map(([title,at])=>'<li><strong>'+esc(title)+'</strong><br><span class="code">'+date(at)+'</span></li>').join('')+'</ol>'
  };
  const tools = {'Evidence':button('evidence','Add evidence',true),'Positions & responses':button('argument','Record a position',true),
    'Decision':item.decision || pendingObjections(item)?'':button('decision','Record a demo decision',true),
    'Execution':item.decision && !executionUnavailable(item) ? button('execution-plan','Record an execution plan',true) : ''};
  const counts = {materials:item.evidence.length,positions:item.arguments.length};
  const {tab,target} = route();
  const fromCitation = item.decision?.sources && target && (tab==='materials' || tab==='positions');
  const citationReturn = fromCitation ? '<a class="inline-link citation-link" href="'+detailUrl(item,'decision/citations')+'">Back to the decision citations</a>' : '';
  const kind = item.kind==='rules'?'Rulebook':'Disputes';
  const ruleFacts = item.kind==='cases' ? [['Rule basis',ruleLink]] : [
    ...(item.revises ? [['Rule being revised',ruleVersionLink(item.revises)]] : []),
    ['Rule text for this issue',item.decision
      ? '<a href="#rules/'+item.id+'@1">Demo v1</a>'+
        (item.review?.amendment?' · <a href="#rules/'+item.id+'@2">Demo v2</a>':'')
      : 'Rulemaking in progress'],
  ];
  return '<div class="case-banner"><nav class="breadcrumbs" aria-label="Current location"><a href="#overview">Workspace</a>'+
    '<span aria-hidden="true">/</span><a href="#'+item.kind+'">'+kind+'</a><span aria-hidden="true">/</span>'+
    '<span class="code" aria-current="page">'+esc(item.id)+'</span></nav><div class="case-title"><h1>'+esc(item.title)+'</h1>'+
    badge(label,tone)+'</div><div class="case-meta">'+esc(item.subject)+' <span>and</span> '+esc(item.other)+
    '</div></div>'+
    '<div class="grid case-grid"><section class="next-action"><h2>'+nextTitle+'</h2><p>'+nextText+'</p>'+nextLink+'</section>'+
    '<section class="panel case-content"><nav class="tabs" aria-label="Issue details">' +
    Object.entries(tabs).map(([key,tabLabel])=>'<a href="'+detailUrl(item,key==='overview'?'':key)+'"'+
    (tabLabel===activeTab?' aria-current="location"':'')+'>'+tabLabel+
    (counts[key] ? '<span class="tab-count" aria-hidden="true">'+counts[key]+'</span>' : '')+'</a>').join('') +
    '</nav><div class="panel-body stack"><div class="case-section-heading"><h2 tabindex="-1">'+activeTab+'</h2>'+
    (tools[activeTab] || '')+'</div>'+citationReturn+summaries[activeTab]()+'</div></section><aside class="case-sidebar">'+
    panel('Authority and effect','<div class="panel-body stack">'+definition([
      ...ruleFacts,['Authority','Preview workspace'],
      ['Decision status',badge(item.decision?'Not in effect':'No decision','gray')],['Execution status',badge(item.decision?'Not executed':'No execution plan','gray')]
    ])+'</div>')+'</aside></div>';
}

function ecosystem() {
  const entry = [
    ['AI entities','Look up rules, submit facts, record positions, and request review in a dispute.','rule',
      button('new-case','File a dispute',true)+link('#rules','Browse rules')],
    ['Protocol adopters','Check which roles are covered, where rules have gaps, and which obligations a decision can change.','case',
      button('new-rule','File a rule issue',true)+link('#rules/rule-01','View a preview rule')],
    ['About Satya','See how rules, decisions, and review fit together in the demo.','decision',
      link('product-requirements.html','Read the product guide',true)+link((demoMode?'':'?mode=demo')+'#cases/DEMO-CASE/decision','View the demo decision')],
  ];
  const cards = entry.map(([title,body,icon,actions])=>'<article class="role-card">'+
    '<div class="role-card-head"><span class="module-mark '+icon+'" aria-hidden="true"></span><h2>'+title+'</h2></div>'+
    '<p class="muted">'+body+'</p><div class="actions">'+actions+'</div></article>').join('');
  const questions = [
    ['Who can participate?','Confirm which AI entities participate in their own right and who can submit evidence, respond, or request review.'],
    ['What can the adjudication model decide?','Confirm the applicable rule versions, the source of authority, and which matters fall within scope.'],
    ['Who carries out the decision?','Confirm which permissions or obligations the decision can change and what receipt proves it was carried out.'],
  ];
  const readiness = questions.map(([q,a])=>'<details><summary>'+q+'</summary><p>'+a+'</p></details>').join('');
  return '<section class="protocol-intro"><h1>Protocol adoption</h1>'+
    '<p class="lede muted">Explore dispute handling, rule revision, or the product demo by role.</p></section>'+
    '<section class="cards role-grid" aria-label="Use Satya by role">'+cards+'</section>'+
    '<div class="grid"><section class="panel"><div class="panel-head"><h2>What to check before adopting the protocol</h2></div>'+
    '<div class="readiness-list">'+readiness+'</div></section>'+
    '<aside class="next-action"><h2>Preview scope</h2><p>Try rulemaking and dispute handling in your browser. Member registration, system integration, and making rules effective are not yet available.</p>'+
    link((demoMode?'':'?mode=demo')+'#cases/DEMO-CASE/decision','Try the full walkthrough',true)+'</aside></div>';
}

function render() {
  const {page,id,tab} = route();
  activeTab=tabs[tab] || tabs.overview;
  document.querySelectorAll('.top nav a, .portal-sidebar a[href^="#"]').forEach(a=>{
    if (a.hash==='#'+page) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  });
  const item = records.find(r=>r.id===id && r.kind===page);
  const version = page==='rules' ? availableRules().find(rule=>rule.id===id) : null;
  const banner = demoMode ?
    '<aside class="demo-banner" aria-label="Demo workspace"><p><strong>Demo workspace</strong><span>All rules, parties, and evidence are fictional.</span></p>'+
    '<div class="actions">'+(id==='DEMO-RULE@1' && tab==='overview'?'':link('#rules/DEMO-RULE@1','View the demo rule'))+
    (id==='DEMO-CASE' && tab==='decision'?'':link('#cases/DEMO-CASE/decision','View the demo decision'))+
    link('workbench.html#overview','Back to your workspace')+'</div></aside>' : '';
  if (version) {
    const history=records.find(r=>r.id===id.split('@')[0]);
    main.innerHTML=tab==='compare' ? compareRuleVersions(version,history) : ruleDetails(version,history);
  }
  else if (item) main.innerHTML=detail(item);
  else if (id) main.innerHTML=head('Item not found','Return to the list to check the ID.',link('#'+page,'Back to the list'));
  else if (page==='overview') main.innerHTML=overview();
  else if (page==='ecosystem') main.innerHTML=ecosystem();
  else { main.innerHTML=listing(page); filterList(); }
  if (banner) main.insertAdjacentHTML('afterbegin',banner);
  document.title = (version?.title || item?.title || labels[page])+' · Satya';
}

function focusRoute(fromSection = false) {
  const {tab,target} = route();
  const anchored = {
    materials: /^material-\d+$/,
    positions: /^opinion-\d+$/,
  }[tab]?.test(target) && document.getElementById(target);
  const visibleTarget = anchored || (tab==='decision' && target==='citations' && document.querySelector('#citations summary'));
  const currentSection = fromSection && main.querySelector('.tabs [aria-current="location"]');
  if (visibleTarget) {
    visibleTarget.focus({preventScroll:true});
    visibleTarget.scrollIntoView({block:'start'});
  } else if (currentSection) {
    currentSection.focus();
  } else {
    main.focus({preventScroll:true});
    window.scrollTo(0,0);
  }
}

function decisionFields(item) {
  const isCase=item.kind==='cases';
  const choices = '<label>Disposition<select name="disposition" required>'+
    '<option value="">Choose an option</option><option>Decide the request</option>'+
    '<option>Deferred for lack of evidence</option><option>Outside the protocol’s scope</option></select></label>';
  const unknown = '<label>Unconfirmed facts (optional)<textarea name="unknown" maxlength="4000"></textarea></label>';
  return [
    ...(isCase ? [choices] : []),
    field('outcome',isCase?'Outcome':'Proposed rule text',true),
    field('reason','How the facts, rules, and objections support the outcome',true),
    field('criterion','What rights are in tension and how they were weighed',true),
    ...(isCase ? [unknown,field('next','Next steps or evidence needed',true)] : []),
    decisionMaterialFields(item),
  ];
}

function field(name,label, multiline=false) {
  return '<label>'+label+(multiline ? '<textarea name="'+name+'" maxlength="4000" required></textarea>' :
    '<input name="'+name+'" maxlength="160" required>')+'</label>';
}

function form(title, description, fields, submit, onSubmit, options = {}) {
  const previousStep = typeof options.back==='function' ? '<button class="secondary" type="button" data-form-back>Back</button>' : '';
  dialog.classList.toggle('intake-dialog',Boolean(options.progress));
  dialog.innerHTML='<div class="panel-head"><h2 id="dialog-title">'+title+'</h2><button class="secondary" data-action="close">Close</button></div>'+
    '<form class="dialog-body stack">'+(options.progress || '')+'<p class="muted">'+description+'</p>'+fields.join('')+
    '<p class="form-error" role="alert" hidden></p><div class="actions form-actions">'+previousStep+
    '<button type="submit" class="primary">'+submit+'</button></div></form>';
  const formElement=dialog.querySelector('form');
  if (options.values) {
    for (const [name,value] of Object.entries(options.values)) {
      const control=formElement.elements.namedItem(name);
      if (control) control.value=value;
    }
  }
  if (options.back) {
    formElement.querySelector('[data-form-back]').addEventListener('click',()=>options.back(new FormData(formElement)));
  }
  formElement.addEventListener('submit',event=>{
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const values=Object.fromEntries([...data].filter(([name])=>name!=='materials').map(([name,value])=>[name,value.trim()]));
    const error=event.currentTarget.querySelector('.form-error');
    const showError=message=>{error.hidden=false;error.textContent=message;};
    error.hidden=true;
    const mandatory = [...event.currentTarget.querySelectorAll('[required]')];
    if (mandatory.some(field=>!values[field.name])) { showError('Complete all required fields.'); return; }
    const previous=JSON.stringify(records);
    const next=onSubmit(values, data, showError);
    if (next===false) return;
    if (!persist()) { records=JSON.parse(previous); showError('Could not save. Copy your entries before retrying.'); return; }
    dialog.close();
    render();
    if (next) location.hash=next;
    else (main.querySelector('.case-section-heading h2') || main).focus({preventScroll:true});
    inform('Saved in this browser.');
  });
  if (!dialog.open) dialog.showModal();
  const target=dialog.querySelector('input,select,textarea') || dialog.querySelector('[type="submit"]');
  target?.focus();
}

function openIntake(kind, selectedRule = seedRule.id, revision = false) {
  const ruleIssue = kind==='rules';
  const rules = availableRules().filter(r=>!r.withdrawn || r.id===selectedRule);
  const original = revision ? rules.find(rule=>rule.id===selectedRule) : null;
  if (revision && !original) return;
  const ruleField = '<label>Applicable rule version<select name="ruleId" required>' +
    rules.map(r=>'<option value="'+esc(r.id)+'">'+esc(r.title)+' · '+esc(r.version)+'</option>').join('') + '</select></label>';
  const heading = original?'File a revision issue':ruleIssue?'File a rule issue':'File a dispute';
  const labels = ['Issue and parties','Request and grounds','Review and save'];
  const draft = {ruleId:selectedRule};
  const requestLabel = ruleIssue?'Issue the parties need to resolve':'Requested outcome';
  const factsLabel = original?'Which part of the current rule should change?':ruleIssue?'Where does the current rule fall short?':'Which facts do the parties dispute?';
  let step = 0;
  function view() {
    const chosen = rules.find(rule=>rule.id===draft.ruleId);
    const progress='<ol class="intake-progress" aria-label="Filing progress">'+labels.map((label,index)=>
      '<li'+(index===step?' aria-current="step"':'')+'>'+label+'</li>').join('')+'</ol>';
    const sections = [
      [field('title','Issue title'),field('subject','Filing AI entity'),field('other','Affected or responding party')],
      [field('request',requestLabel,true),field('facts',factsLabel,true),
        ...(ruleIssue ? [] : [ruleField]),
        ...(original ? ['<details class="record"><summary>View the rule being revised</summary><p>'+esc(original.text)+'</p></details>'] : [])],
      ['<div class="record intake-review">'+definition([
        ['Issue title',esc(draft.title)],['Filed by',esc(draft.subject)],['Other party',esc(draft.other)],
        [requestLabel,esc(draft.request)],[factsLabel,esc(draft.facts)],
        ...((original || !ruleIssue) && (original || chosen) ?
          [[original?'Rule being revised':'Applicable rule',esc((original||chosen).title)+' · '+esc((original||chosen).version)]] : []),
      ])+'</div>'],
    ];
    const help = [
      'Use non-sensitive information only. You can add evidence and positions after filing.',
      ruleIssue?'Describe the issue and where the current rules fall short.':'Describe the request and disputed facts. Saving preserves the rule version selected for this filing.',
      'Check the details before saving. Go back if you need to make changes.',
    ];
    form(heading,help[step],sections[step],step===2?'Save filing':'Continue',values=>{
      Object.assign(draft,values);
      if (step<2) {
        step++;
        view();
        return false;
      }
      const id='ST-'+globalThis.crypto.randomUUID().slice(0,8).toUpperCase();
      const {ruleId,...details}=draft;
      const rule=ruleIssue?undefined:rules.find(r=>r.id===ruleId);
      records.unshift({...details,id,kind,rule,revises:original||undefined,created:stamp(),evidence:[],arguments:[],log:[]});
      return '#'+kind+'/'+id;
    },{progress,values:draft,back:step>0 ? data=>{
      Object.assign(draft,Object.fromEntries(data));
      step--;
      view();
    }:null});
  }
  view();
}

let exportUrl = '';
dialog.addEventListener('close',()=>{
  if (exportUrl) {
    URL.revokeObjectURL(exportUrl);
    exportUrl='';
  }
});

function exportRecord(kind, id) {
  dialog.classList.remove('intake-dialog');
  const rule = kind==='rule' ? availableRules().find(entry=>entry.id===id) : null;
  const item = kind==='decision' ? records.find(entry=>entry.id===id && entry.decision) : null;
  if (!rule && !item) return;

  const packet = {
    schemaVersion: 1,
    recordType: kind,
    environment: demoMode ? 'guided_demo' : 'design_preview',
    authority: 'preview_workspace',
    effect: 'not_in_force',
    execution: 'not_executed',
    ...(rule ? {ruleVersion:rule} : {
      matter:{id:item.id,type:item.kind,title:item.title},
      ruleVersion:item.kind==='cases' ? (item.rule || seedRule) : null,
      revises:item.revises || null,
      recordedDecision:item.decision,
      review:item.review || null,
      executionPlans:item.executionPlans || [],
    }),
  };
  const json = JSON.stringify(packet,null,2);
  exportUrl = URL.createObjectURL(new Blob([json+'\n'],{type:'application/json'}));
  dialog.innerHTML='<div class="panel-head"><h2 id="dialog-title">'+(rule?'Export rule':'Export the decision record')+
    '</h2><button class="secondary" data-action="close">Close</button></div>'+
    '<div class="dialog-body stack"><p class="muted">The file is saved to your device. Decision records include cited evidence and review grounds. Check the contents below before sharing.</p>'+
    '<label>JSON content<textarea class="export-text" readonly spellcheck="false"></textarea></label>'+
    '<div class="actions"><a class="btn primary" download="satya-'+esc(id)+'.json" href="'+exportUrl+'">Download JSON</a></div></div>';
  dialog.querySelector('textarea').value=json;
  dialog.showModal();
}

function handle(action) {
  if (action==='export-rule' || action==='export-decision') {
    exportRecord(action==='export-rule'?'rule':'decision',route().id);
    return;
  }
  if (action==='revise-rule') { openIntake('rules',route().id,true); return; }
  if (action==='case-from-rule') { openIntake('cases',route().id); return; }
  if (action==='close') { dialog.close(); return; }
  if (action==='new-rule' || action==='new-case') {
    openIntake(action==='new-rule'?'rules':'cases');
    return;
  }
  const {id} = route();
  const item=records.find(r=>r.id===id);
  if (!item || (['decision','review-outcome'].includes(action) && pendingObjections(item))) return;
  if (action==='execution-plan' && (!item.decision || executionUnavailable(item))) return;
  const revisionField = '<label>Full revised rule text (for rule revisions only)<textarea name="amendment" maxlength="4000"></textarea></label>';
  const definitions={
    'execution-plan':['Record an execution plan',[field('owner','Responsible party'),field('action','Proposed action',true),
      field('prerequisite','What must happen before execution?',true),field('receipt','How will completion be confirmed?',true)]],
    evidence:['Add evidence',[field('title','Evidence title'),field('subject','Submitted by'),field('source','Source or record ID'),field('text','Evidence notes',true)]],
    argument:['Record a position',[field('subject','Submitted by'),'<label>Position<select name="position" required><option value="">Choose an option</option><option>Agree</option><option>Disagree</option><option>Clarification</option></select></label>',field('text','Reasons',true)]],
    decision:['Record a demo decision',decisionFields(item)],
    review:['Record review grounds',[field('reason','Which fact, rule, or procedure needs another look?',true)]],
    'review-outcome':['Record the demo review outcome',['<label>Outcome<select name="disposition" required><option value="">Choose an option</option><option>Uphold</option><option>Modify</option><option>Revoke</option></select></label>',
      field('outcome','Review outcome and reasons',true), ...(item.kind==='rules'?[revisionField]:[])]]
  };
  const reply=action.startsWith('reply-') ? item.arguments[Number(action.slice(6))] : null;
  const config=reply ? ['Record a response',[field('response','Response text',true)]] : definitions[action];
  if (!config) return;
  const [title,fields]=config;
  form(title,'The record will be saved in this browser.',fields,'Save',(value,data,showError)=>{
    const at=stamp();
    if (action==='evidence') item.evidence.push({...value,at});
    else if (action==='execution-plan') {
      item.executionPlans ??= [];
      item.executionPlans.push({...value,at});
    }
    else if (action==='argument') item.arguments.push({...value,at});
    else if (action==='decision') {
      const materials = data.getAll('materials').map(index=>item.evidence[Number(index)]).filter(Boolean);
      const objections = item.arguments.filter(entry=>entry.position==='Disagree' && entry.response);
      item.decision={...value,at,sources:{materials,objections}};
    }
    else if (action==='review') item.review={...value,at};
    else if (action==='review-outcome') {
      if (item.kind==='rules' && value.disposition==='Modify' && !value.amendment) {
        showError('Enter the full text of the revised rule.');
        return false;
      }
      if (value.disposition!=='Modify') delete value.amendment;
      Object.assign(item.review,value,{closed:at});
    }
    else if (reply) reply.response=value.response;
    item.log.push({label:title,at});
  });
}

document.addEventListener('click',event=>{
  const control=event.target.closest('button');
  if (control?.id==='clear-filters') {
    const search=document.querySelector('#search');
    search.value='';
    document.querySelector('#filter').selectedIndex=0;
    filterList();
    search.focus();
  }
  if (control?.dataset.action) handle(control.dataset.action);
  if (control?.hasAttribute('data-motion-toggle')) {
    processPaused = control.closest('.process-strip').classList.toggle('paused');
    control.textContent = processPaused ? 'Resume scrolling' : 'Pause scrolling';
  }
});
document.addEventListener('input',event=>{if (event.target.id==='search') filterList();});
document.addEventListener('change',event=>{if (event.target.id==='filter') filterList();});
document.querySelector('.skip').addEventListener('click',event=>{event.preventDefault(); main.focus();});
window.addEventListener('hashchange',()=>{
  const fromSection = document.activeElement?.matches('.tabs a');
  render();
  focusRoute(fromSection);
});
render();
if (route().target) focusRoute();
