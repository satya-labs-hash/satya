'use strict';

const main = document.querySelector('main');
const dialog = document.querySelector('dialog');
const demoMode = new URLSearchParams(location.search).get('mode')==='demo';
const storageKey = demoMode ? 'satya-adjudication-demo-v1' : 'satya-adjudication-preview-v1';
document.querySelector('.mode').textContent = demoMode ? '演练工作区' : '设计预览';
if (demoMode) {
  document.querySelector('footer span:last-child').textContent = '演练内容为虚构材料，修改仅保存到此浏览器的演练工作区。';
}
const labels = { overview:'工作台', rules:'规则库', cases:'争议', decisions:'决定与复核', ecosystem:'协议接入' };
const categories = { rules:'规则事项', cases:'争议事项' };
const tabs = { overview:'概览', materials:'材料', positions:'意见与回应', decision:'决定', review:'复核', execution:'执行', activity:'记录' };
const seedRule = {
  id:'rule-01', title:'成员提交与回应规则', version:'0.1', scope:'Satya 预览协议成员',
  text:'决定涉及两个或更多主体时，应在作出决定前向受影响主体提供可阅材料和陈述机会。决定应回应足以改变结论的异议。缺少回应机会、关键材料或授权记录时，事项保持待处理。',
};
const demoRecords = createDemoRecords();
let records = demoMode ? structuredClone(demoRecords) : [];
try {
  const saved = JSON.parse(localStorage.getItem(storageKey));
  if (Array.isArray(saved)) {
    records = saved.map(record=>{
      const original = demoMode ? records.find(seed=>seed.id===record.id) : null;
      if (!original?.decision || !record.decision) return record;
      return {...record,review:record.review??original.review,executionPlans:record.executionPlans??original.executionPlans,decision:{...original.decision,...record.decision}};
    });
  }
} catch {}
let activeTab = '概览';
let toastTimer;
let processPaused = false;
const listFilters = new Map();

const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[char]);
const stamp = () => new Date().toISOString();
const date = value => new Intl.DateTimeFormat('zh-CN', { dateStyle:'medium', timeStyle:'short' }).format(new Date(value));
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
    inform('无法保存。本次输入仍在表单中，可复制保留。');
    return false;
  }
}

function pendingObjections(item) {
  return item.arguments.some(entry=>entry.position==='不同意' && !entry.response);
}

function status(item) {
  if (pendingObjections(item)) return ['待回应','warn'];
  if (item.review?.outcome) return ['复核已记录','good'];
  if (item.review) return ['复核已登记','warn'];
  if (item.decision?.disposition==='材料不足，暂缓判断') return ['待补证','warn'];
  if (item.decision?.disposition==='超出协议受理范围') return ['超出范围','gray'];
  if (item.decision) return ['演练决定','gray'];
  return ['收集材料',''];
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
    {name:'待回应', tab:'positions', matches:item=>pendingObjections(item)},
    {name:'待复核', tab:'review', matches:item=>item.review && !item.review.outcome},
    {name:'待补证', tab:'decision', matches:item=>!item.review?.outcome && item.decision?.disposition==='材料不足，暂缓判断'},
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
  return panel('待处理事项',sections.join(''));
}

function overview() {
  const queue = recordQueue();
  const recent = [...records].sort((left,right)=>{
    const lastActivity = item=>item.log.at(-1)?.at || item.created;
    return lastActivity(right).localeCompare(lastActivity(left));
  });
  const routes = [
    ['规则与修订','查规则为何形成、如何回应异议，以及版本变更。','查看规则库','#rules','rule'],
    ['争议案卷','看双方怎么说，查材料和回应。','查看争议案卷','#cases','case'],
    ['决定与复核','看为什么这样决定，复核后有没有改变。','查看决定记录','#decisions','decision'],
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
      <h1><span>AI 法律与</span><span>裁决工作台</span></h1>
      <p class="lede">登记规则问题、记录异议与回应，再用指定版本的条文处理争议。演练决定可回查材料、登记复核和导出。</p>
      <div class="actions">${button('new-case','登记争议',true)}${button('new-rule','登记规则问题')}</div>
    </div>
    <section class="case-preview" aria-labelledby="sample-heading">
      <div class="sample-header"><span>${demoMode?'裁决演练':'裁决演练起点'}</span><span class="code">${esc(sample.id)}</span></div>
      <div class="sample-inner">
        <div class="sample-title"><h2 id="sample-heading">${esc(sample.title)}</h2>${badge(sampleStatus,sampleTone)}</div>
        <p>${esc(summary)}</p>
        <div class="sample-rule"><span>${reviewedSample?'原决定引用':'适用规则'}</span> <a href="${guidePrefix}#rules/${esc(sample.rule.id)}">${esc(sample.rule.title)} <span class="code">${esc(sample.rule.version)}</span></a></div>
      </div>
      <div class="sample-footer">${link(sampleUrl+(reviewedSample?'/review':'/decision'),reviewedSample?'查看复核结果':'查看演练决定')}${link(sampleUrl+'/materials','查看双方材料')}</div>
    </section>
  </section>`;
  const stages = [
    '确定适用规则','核对双方材料','说明决定理由','复核与更正','记录执行结果',
  ].map((label,index)=>'<li><span aria-hidden="true">'+String(index+1).padStart(2,'0')+'</span>'+label+'</li>').join('');
  const process = '<section class="process-strip'+(processPaused?' paused':'')+'" aria-labelledby="process-heading">'+
    '<div class="process-header"><h2 id="process-heading">一项争议如何处理</h2>'+
    '<button class="motion-toggle" data-motion-toggle aria-controls="dispute-steps">'+
    (processPaused?'开始滚动':'暂停滚动')+'</button></div>'+
    '<div class="process-window" id="dispute-steps"><div class="process-track"><ol>'+stages+'</ol>'+
    '<ol aria-hidden="true">'+stages+'</ol></div></div></section>';
  return hero+'<section class="product-modules" aria-labelledby="products-heading"><h2 id="products-heading">产品模块</h2><div class="module-grid">'+routes+'</div></section>'+
    process+
    '<div class="grid workspace-grid"><div class="stack">'+queue+
    panel('最近事项',rows(recent.slice(0,6),'新登记的规则问题、争议与更新会显示在这里。'))+'</div>'+
    '<aside class="stack home-aside" aria-label="协议与文档">'+
    panel('协议与文档','<div class="resource-list"><a href="#ecosystem">协议接入</a>'+
      '<a href="product-requirements.html">产品说明</a></div>')+
    '</aside></div>';

}

function listing(page) {
  const rules = page === 'rules';
  const decisions = page === 'decisions';
  const description = rules ? '查阅规则内容、适用范围与形成记录。' : decisions ?
    '查看决定依据、协议效力和复核进度。' : '查看双方案件材料、仍有分歧的事实以及下一步。';
  const filters = ['全部阶段',...(decisions?[]:['收集材料']),'待回应','演练决定','待补证','超出范围','复核已登记','复核已记录'];
  const saved = listFilters.get(page);
  return head(labels[page], description, decisions ? '' : button(rules?'new-rule':'new-case', rules?'登记规则问题':'登记争议',true)) +
    '<div class="toolbar list-toolbar"><label>搜索'+(rules?'规则与记录':'事项')+
    '<input type="search" id="search" value="'+esc(saved?.query)+'" placeholder="'+(rules?'标题、版本、正文或编号':'标题、主体或编号')+'"></label>'+
    '<label>'+ (rules?'形成记录阶段':'处理阶段') +'<select id="filter">' +
    filters.map(label=>'<option'+(label===saved?.stage?' selected':'')+'>'+label+'</option>').join('') + '</select></label>'+
    '<button class="secondary" id="clear-filters" type="button">清除筛选</button></div>'+
    '<p class="results-summary muted" id="results-summary" role="status"></p>'+
    '<div class="stack">'+(rules ? panel('规则条文','<div id="rule-results"></div>') : '')+
    panel(rules?'规则形成记录':decisions?'决定记录':'争议案卷','<div id="results"></div>')+'</div>';
}

function filterList() {
  const { page } = route();
  const result = document.querySelector('#results');
  if (!result) return;
  const query = document.querySelector('#search').value;
  const q = query.trim().toLowerCase();
  const v = document.querySelector('#filter').value;
  listFilters.set(page,{query,stage:v});
  const limited = Boolean(q || v!=='全部阶段');
  document.querySelector('#clear-filters').disabled = !query && !limited;
  const items = records.filter(r =>
    (page==='decisions' ? r.decision : r.kind===page) &&
    [r.title,r.subject,r.other,r.id].some(x=>String(x??'').toLowerCase().includes(q)) &&
    (v==='全部阶段' || status(r)[0]===v)
  );
  const noRecords = page==='cases' ? '登记争议后，双方提交的材料和处理进度会显示在这里。' :
    page==='decisions' ? '事项形成演练决定后，会在这里显示。' : '登记规则问题后，可以在这里查看条文形成的经过。';
  result.innerHTML = rows(items,limited ? '没有符合条件的记录。可以清除筛选或更换阶段。' : noRecords,page==='decisions'?'decision':'');
  const ruleResult = document.querySelector('#rule-results');
  const summary = document.querySelector('#results-summary');
  if (!ruleResult) {
    summary.textContent = '共找到 '+items.length+' 条记录';
    return;
  }
  const rules = availableRules().filter(rule=>
    [rule.id,rule.title,rule.version,rule.text].some(value=>value.toLowerCase().includes(q)));
  ruleResult.innerHTML = rules.length ? rules.map(rule=>{
    const excerpt = rule.text.length>74 ? rule.text.slice(0,74)+'…' : rule.text;
    return '<a class="row rule-row" href="#rules/'+esc(rule.id)+'"><div><strong>'+esc(rule.title)+
      '</strong><p>'+esc(excerpt)+'</p></div><div class="row-meta"><span class="code">'+esc(rule.version)+'</span>'+
      badge(rule.withdrawn?'已撤销':'演练文本','gray')+'</div></a>';
  }).join('') : empty('没有符合条件的条文。');
  summary.textContent = '找到 '+rules.length+' 条规则文本，'+items.length+' 条形成记录';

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
  const source = history ? link('#rules/'+history.id,'查看形成记录') : '';
  const revise = button('revise-rule','登记修订问题');
  const compare = rule.previous ? link('#rules/'+rule.id+'/compare','对照上一版') : '';
  const primary = rule.withdrawn ? '' : button('case-from-rule','用此版本登记争议',true);
  const actions = revise+compare+source+button('export-rule','导出条文');
  const revisions = records.filter(entry=>entry.kind==='rules' && entry.revises?.id===rule.id);
  const prior = rule.previous ? '<p class="muted">上一版 '+ruleVersionLink(rule.previous)+'</p>' : '';
  const later = availableRules().filter(entry=>entry.previous?.id===rule.id);
  const forward = later.length ? '<div class="related-versions"><h3>由此修订的版本</h3>'+
    later.map(entry=>'<div>'+ruleVersionLink(entry)+' '+link('#rules/'+entry.id+'/compare','对照版本')+'</div>').join('')+'</div>' : '';
  const body = '<div class="panel-body stack">'+prior+'<div class="rule-reading">'+esc(rule.text)+'</div>'+forward+'</div>';
  return '<nav class="breadcrumbs" aria-label="当前位置"><a href="#rules">规则库</a><span aria-hidden="true">/</span>'+
    '<span class="code" aria-current="page">'+esc(rule.id)+'</span></nav>'+
    head(esc(rule.title),esc(rule.version),primary)+
    '<div class="actions rule-actions" role="group" aria-label="条文操作">'+actions+'</div>'+
    '<div class="grid"><div class="stack">'+panel('规则正文',body)+
    (revisions.length ? panel('关联修订事项',rows(revisions,'')) : '')+'</div>' +
    panel('适用信息','<div class="panel-body">'+definition([
      ['适用对象',esc(rule.scope || '预览协议成员')],['版本',esc(rule.version)],['效力',badge(rule.withdrawn?'演练中已撤销':'演练文本','gray')],['授权依据','预览工作区']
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
  const back = link('#rules/'+current.id,'返回条文');
  if (!previous) return head('暂时无法对照','当前条文缺少可读取的上一版正文。',back);
  const reason = current.id.endsWith('@2') ? history?.review?.outcome : history?.decision?.reason;
  const [before,after] = changedText(previous.text,current.text);
  const content = (rule,label,body) => panel(label,
    '<div class="panel-body stack"><div class="version-identity"><h3>'+esc(rule.title)+'</h3>'+
    '<span class="code">'+esc(rule.id)+' · '+esc(rule.version)+'</span></div>'+
    '<div class="rule-reading">'+body+'</div>'+
    '<a class="inline-link" href="#rules/'+esc(rule.id)+'">打开 '+esc(rule.version)+'</a></div>');
  return head('对照规则版本','从 '+esc(previous.version)+' 对照到 '+esc(current.version),back)+
    (reason?'<section class="comparison-reason"><h2>记录的修订理由</h2><p>'+esc(reason)+
    '</p>'+link('#rules/'+history.id+(current.id.endsWith('@2')?'/review':'/decision'),'回查理由来源')+'</section>':'')+
    '<p class="muted comparison-caption">'+(previous.text===current.text?'两版正文相同。':'高亮显示两版正文出现变化的范围。')+'</p>'+
    '<div class="rule-compare">'+content(previous,'上一版条文',before)+content(current,'本次条文',after)+'</div>';
}

function availableRules() {
  const versions = [seedRule];
  for (const item of records.filter(r=>r.kind==='rules' && r.decision)) {
    const first = {id:item.id+'@1',title:item.title,version:'演练 v1',text:item.decision.outcome,
      withdrawn:item.review?.disposition==='撤销'};
    if (item.revises) {
      const {id,title,version}=item.revises;
      first.previous={id,title,version};
    }
    versions.push(first);
    if (item.review?.amendment) {
      const previous={id:first.id,title:first.title,version:first.version};
      versions.push({id:item.id+'@2',title:item.title,version:'演练 v2',text:item.review.amendment,previous});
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
    definition([['提交主体',esc(material.subject)],['出处',esc(material.source)],['记录时间',date(material.at)]])+
    '<p>'+esc(material.text)+'</p></article>';
}

function decisionSources(item) {
  const {decision} = item;
  if (!decision.sources) return note('这项早期演练决定没有附带材料清单。');
  const {materials, objections} = decision.sources;
  const citedMaterials = materials.map(material=>{
    const index = item.evidence.findIndex(entry=>['title','subject','source','at','text'].every(key=>entry[key]===material[key]));
    const jump = index<0 ? '' : '<a class="inline-link citation-link" href="'+detailUrl(item,'materials/material-'+(index+1))+'">查看案卷中的「'+esc(material.title)+'」</a>';
    return '<div>'+materialRecord(material)+jump+'</div>';
  }).join('');
  const citedObjections = objections.map(entry=>{
    const index = item.arguments.findIndex(argument=>['subject','at','text'].every(key=>argument[key]===entry[key]));
    const jump = index<0 ? '' : '<a class="inline-link citation-link" href="'+detailUrl(item,'positions/opinion-'+(index+1))+'">在案卷中查看 '+esc(entry.subject)+' 的异议</a>';
    return '<div class="position-thread">'+article(entry.subject+' 的异议',entry.text)+article('决定时记录的回应',entry.response)+jump+'</div>';
  }).join('');
  return '<details class="record" id="citations"'+(route().target==='citations'?' open':'')+'><summary>采用的材料（'+materials.length+'）和已回应的异议（'+objections.length+'）</summary>'+
    '<div class="stack sources">'+
    (citedMaterials || '<p class="muted">形成决定时未选用补充材料。</p>')+citedObjections+
    '</div></details>';
}

function decisionMaterialFields(item) {
  if (!item.evidence.length) return '<p class="muted">当前没有可引用的补充材料。</p>';
  return '<fieldset class="material-options"><legend>本次采用的材料</legend>'+
    item.evidence.map((material,index)=>'<label class="check"><input type="checkbox" name="materials" value="'+index+
      '"><span>'+esc(material.title)+'<small>'+esc(material.source)+'</small></span></label>').join('')+'</fieldset>';
}

function executionUnavailable(item) {
  return item.decision?.disposition==='超出协议受理范围' || item.review?.disposition==='撤销';
}

function executionDetails(item) {
  if (!item.decision) return note('等待形成决定。可以先查看材料与意见。');
  const plans = item.executionPlans || [];
  const current = plans.at(-1);
  const lastReview = item.review?.closed;
  const superseded = current && lastReview && current.at <= lastReview && item.review.disposition!=='维持';
  const notAdmitted = item.decision.disposition==='超出协议受理范围';
  const revoked = item.review?.disposition==='撤销';
  let condition = '此决定处于演练状态，未获得协议执行授权。';
  if (notAdmitted) condition = '超出协议受理范围，当前记录不进入执行。';
  else if (revoked) condition = '原决定已在演练复核中撤销，原有落实安排仅供回查。';
  else if (item.review && !lastReview) condition = '复核尚未完成，执行前需要确认最终结果。';
  else if (item.review?.disposition==='修改') condition = '复核已修改原决定。请按复核结果核对新的落实条件。';
  else if (item.decision.disposition==='材料不足，暂缓判断') condition = '当前决定标记为待补证，落实安排可以记录为草稿。';

  return note(condition) +
    (current ? '<section class="record stack"><h3>'+ (superseded || revoked?'原落实安排':'最近一次落实安排') +'</h3>'+
      definition([
        ['处理主体',esc(current.owner)],['拟落实事项',esc(current.action)],
        ['执行前条件',esc(current.prerequisite)],['所需完成凭证',esc(current.receipt)],
        ['记录时间',date(current.at)],['状态',badge(superseded || revoked?'历史记录':'演练草稿','gray')],
      ])+'</section>' : '<p class="muted">还没有落实安排。</p>') +
    (plans.length>1 ? '<details class="record"><summary>查看过去的安排（'+(plans.length-1)+'）</summary>'+
      '<div class="stack sources">'+plans.slice(0,-1).reverse().map(p=>article(p.owner+' · '+p.action,
        '执行前条件：'+p.prerequisite+'\n所需完成凭证：'+p.receipt,date(p.at))).join('')+'</div></details>' : '');
}

function detailUrl(item, tab = '') {
  return '#'+item.kind+'/'+item.id+(tab?'/'+tab:'');
}

function nextAction(item) {
  const go = (tab, text, primary = false) => activeTab===tabs[tab] ? '' : link(detailUrl(item,tab),text,primary);
  if (pendingObjections(item)) return ['有异议待回应','先查看对方的主张，再补充回应。',go('positions','查看异议',true)];
  if (item.review?.outcome) {
    const result = {
      维持: ['复核维持原决定','可查阅复核理由和原决定。'],
      修改: ['复核修改了原决定','可对照原决定和复核后记录。'],
      撤销: ['复核撤销了原决定','原决定和落实安排留作历史记录。'],
    }[item.review.disposition] || ['复核已完成','原决定与复核结果均可回查。'];
    return [...result,activeTab===tabs.decision?'':go('review','查看复核结果')];
  }
  if (item.review) return ['复核理由已登记','案件仍保留原决定及其引用记录。',go('review','进入复核',true)];
  if (item.decision?.disposition==='材料不足，暂缓判断') {
    return ['当前待补证','添加决定页没有确认的事实或所需材料。',go('materials','补充材料',true)];
  }
  if (item.decision) return ['已有演练决定','可对事实、程序或规则适用提出复核。',go('review','查看复核入口')];
  return ['当前在收集材料','补齐材料并记录受影响主体的意见。',go('materials','查看材料',true)];
}

function reviewDetails(item) {
  if (!item.decision) return note('形成演练决定后，可以对事实、规则或程序提出复核。');
  if (!item.review) {
    return '<div class="review-intro">'+note('复核会保留原决定与引用材料，另行记录复核理由、结论和变更。')+
      '<div class="actions">'+button('review','登记复核理由',true)+link(detailUrl(item,'decision'),'查看原决定')+'</div></div>';
  }
  return article('复核理由',item.review.reason,date(item.review.at))+
    (item.review.outcome ? article('演练复核结论',item.review.outcome,[item.review.disposition,date(item.review.closed)].filter(Boolean).join(' · '))+
      (item.review.amendment ? '<div class="actions">'+link('#rules/'+item.id+'@2','查看修订条文')+'</div>' : '') :
      (pendingObjections(item) ? note('请先回应未处理的异议，再记录复核结论。') :
        '<div class="actions">'+button('review-outcome','记录演练复核结论',true)+'</div>'))+
    '<a class="inline-link" href="'+detailUrl(item,'decision')+'">回查原决定</a>';
}

function decisionDetails(item, ruleLink) {
  const decision = item.decision;
  if (!decision) return pendingObjections(item) ?
    note('有反对意见尚未回应。登记回应后可以录入演练决定。') :
    note('当前可录入演练决定。正式决定需要由裁决模型在获得协议授权后作出。');
  const title = item.review?.outcome ? '复核前的原决定' : item.kind==='rules'?'拟采用的规则正文':'演练决定';
  const flags = decision.disposition ? badge(esc(decision.disposition),
    decision.disposition==='材料不足，暂缓判断'?'warn':'gray') : '';
  const reviewNotice = item.review?.outcome ? '<div class="decision-review-banner">'+
    badge('复核'+esc(item.review.disposition || '已记录'),'gray')+
    '<a class="inline-link" href="'+detailUrl(item,'review')+'">查看复核理由与结论</a></div>' : '';
  return reviewNotice+'<section class="decision-lead"><div class="decision-heading"><h3>'+title+'</h3>'+flags+'</div><p>'+
    esc(decision.outcome)+'</p><span class="code">'+date(decision.at)+'</span></section>'+
    article('理由与依据',decision.reason)+
    (decision.unknown ? article('尚未确认',decision.unknown) : '')+
    (decision.next ? article('后续事项',decision.next) : '')+
    (item.kind==='cases' ? '<p class="reference-line">适用规则 '+ruleLink+'</p>' : '')+
    decisionSources(item)+
    (decision.criterion ? article('价值取舍',decision.criterion) : '')+
    '<p class="muted decision-footnote">这是演练决定，当前未生效、未执行。</p>'+
    '<div class="actions">'+(item.review?.outcome?'':link(detailUrl(item,'review'),item.review?'查看复核记录':'前往复核'))+
    link(detailUrl(item,'execution'),'查看执行安排')+button('export-decision','导出决定记录')+
    (item.kind==='rules' ? link('#rules/'+item.id+'@1','查看演练 v1') : '')+'</div>';
}

function detail(item) {
  const rule = item.rule || seedRule;
  const ruleLink = ruleVersionLink(rule);
  const [label,tone] = status(item);
  const [nextTitle,nextText,nextLink] = nextAction(item);
  const timeline = [['登记事项',item.created], ...item.log.map(x=>[x.label,x.at])];
  const reviewStages = [['登记复核理由',item.review?.at],['记录演练复核结论',item.review?.closed]];
  for (const [label,at] of reviewStages) {
    if (at && !timeline.some(([event,time])=>event===label && time===at)) timeline.push([label,at]);
  }
  timeline.sort(([,before],[,after])=>before.localeCompare(after));
  const summaries = {
    '概览': () => article(item.kind==='rules'?'为什么需要规则':'希望怎样处理',item.request) +
      article(item.kind==='rules'?'当前规则的缺口':'事实主张',item.facts) +
      (item.kind==='cases' ? article('登记时记录的规则正文',rule.text,rule.version) : '') +
      (item.revises ? '<div class="record stack"><h3>所修订的条文</h3><div>'+ruleVersionLink(item.revises)+
        '</div><p>'+esc(item.revises.text)+'</p></div>' : ''),
    '材料': () => item.evidence.length ? item.evidence.map((record,index)=>materialRecord(record,'material-'+(index+1))).join('') : empty('还没有补充材料。'),
    '意见与回应': () => item.arguments.length ? item.arguments.map((e,i)=>
      '<section class="position-thread" id="opinion-'+(i+1)+'" tabindex="-1">'+article(e.subject+' · '+(e.position || '意见'),e.text,date(e.at)) +
      (e.response ? article('已登记回应',e.response) : button('reply-'+i,'登记回应'))+'</section>'
    ).join('') : empty('还没有登记意见。'),
    '决定': () => decisionDetails(item,ruleLink),
    '复核': () => reviewDetails(item),
    '执行': () => executionDetails(item),
    '记录': () => '<ol class="timeline">'+timeline.map(([title,at])=>'<li><strong>'+esc(title)+'</strong><br><span class="code">'+date(at)+'</span></li>').join('')+'</ol>'
  };
  const tools = {'材料':button('evidence','添加材料',true),'意见与回应':button('argument','登记意见',true),
    '决定':item.decision || pendingObjections(item)?'':button('decision','录入演练决定',true),
    '执行':item.decision && !executionUnavailable(item) ? button('execution-plan','登记落实安排',true) : ''};
  const counts = {materials:item.evidence.length,positions:item.arguments.length};
  const {tab,target} = route();
  const fromCitation = item.decision?.sources && target && (tab==='materials' || tab==='positions');
  const citationReturn = fromCitation ? '<a class="inline-link citation-link" href="'+detailUrl(item,'decision/citations')+'">返回决定的引证</a>' : '';
  const kind = item.kind==='rules'?'规则库':'争议';
  const ruleFacts = item.kind==='cases' ? [['规则依据',ruleLink]] : [
    ...(item.revises ? [['所修订的条文',ruleVersionLink(item.revises)]] : []),
    ['本事项条文',item.decision
      ? '<a href="#rules/'+item.id+'@1">演练 v1</a>'+
        (item.review?.amendment?' · <a href="#rules/'+item.id+'@2">演练 v2</a>':'')
      : '规则形成中'],
  ];
  return '<div class="case-banner"><nav class="breadcrumbs" aria-label="当前位置"><a href="#overview">工作台</a>'+
    '<span aria-hidden="true">/</span><a href="#'+item.kind+'">'+kind+'</a><span aria-hidden="true">/</span>'+
    '<span class="code" aria-current="page">'+esc(item.id)+'</span></nav><div class="case-title"><h1>'+esc(item.title)+'</h1>'+
    badge(label,tone)+'</div><div class="case-meta">'+esc(item.subject)+'<span>与</span>'+esc(item.other)+
    '</div></div>'+
    '<div class="grid case-grid"><section class="next-action"><h2>'+nextTitle+'</h2><p>'+nextText+'</p>'+nextLink+'</section>'+
    '<section class="panel case-content"><nav class="tabs" aria-label="事项内容">' +
    Object.entries(tabs).map(([key,tabLabel])=>'<a href="'+detailUrl(item,key==='overview'?'':key)+'"'+
    (tabLabel===activeTab?' aria-current="location"':'')+'>'+tabLabel+
    (counts[key] ? '<span class="tab-count" aria-hidden="true">'+counts[key]+'</span>' : '')+'</a>').join('') +
    '</nav><div class="panel-body stack"><div class="case-section-heading"><h2 tabindex="-1">'+activeTab+'</h2>'+
    (tools[activeTab] || '')+'</div>'+citationReturn+summaries[activeTab]()+'</div></section><aside class="case-sidebar">'+
    panel('依据与效力','<div class="panel-body stack">'+definition([
      ...ruleFacts,['授权依据','预览工作区'],
      ['决定效力',badge(item.decision?'未生效':'尚无决定','gray')],['执行状态',badge(item.decision?'未执行':'尚无安排','gray')]
    ])+'</div>')+'</aside></div>';
}

function ecosystem() {
  const entry = [
    ['AI 主体','在一项争议中查条文、提交事实、保留意见和复核。','rule',
      button('new-case','登记争议',true)+link('#rules','查阅规则')],
    ['协议采用方','梳理适用角色和规则缺口，核对决定能够改变哪些义务。','case',
      button('new-rule','登记规则问题',true)+link('#rules/rule-01','查看预览规则')],
    ['了解 Satya','查看规则、裁决与复核在演练中怎样衔接。','decision',
      link('product-requirements.html','查看产品说明',true)+link((demoMode?'':'?mode=demo')+'#cases/DEMO-CASE/decision','查看演练决定')],
  ];
  const cards = entry.map(([title,body,icon,actions])=>'<article class="role-card">'+
    '<div class="role-card-head"><span class="module-mark '+icon+'" aria-hidden="true"></span><h2>'+title+'</h2></div>'+
    '<p class="muted">'+body+'</p><div class="actions">'+actions+'</div></article>').join('');
  const questions = [
    ['哪些主体可以参与？','确认哪些 AI 以自己的身份参与，谁能提交材料、回应或请求复核。'],
    ['裁决模型在哪些事项上有权限？','确认采用的条文版本、授权依据与受理范围。'],
    ['谁负责落实决定？','确认决定能改变哪些权限或义务，以及用什么回执验证已执行。'],
  ];
  const readiness = questions.map(([q,a])=>'<details><summary>'+q+'</summary><p>'+a+'</p></details>').join('');
  return '<section class="protocol-intro"><h1>协议接入</h1>'+
    '<p class="lede muted">按使用角色进入争议演练、规则修订或产品验证。</p></section>'+
    '<section class="cards role-grid" aria-label="按角色使用 Satya">'+cards+'</section>'+
    '<div class="grid"><section class="panel"><div class="panel-head"><h2>采用协议前要确认的事项</h2></div>'+
    '<div class="readiness-list">'+readiness+'</div></section>'+
    '<aside class="next-action"><h2>当前预览范围</h2><p>可在浏览器体验规则和争议流程。成员登记、系统接入和协议生效尚未开放。</p>'+
    link((demoMode?'':'?mode=demo')+'#cases/DEMO-CASE/decision','体验完整流程',true)+'</aside></div>';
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
    '<aside class="demo-banner" aria-label="演练工作区"><p><strong>演练工作区</strong><span>规则、主体与材料均为虚构。</span></p>'+
    '<div class="actions">'+(id==='DEMO-RULE@1' && tab==='overview'?'':link('#rules/DEMO-RULE@1','查看演练规则'))+
    (id==='DEMO-CASE' && tab==='decision'?'':link('#cases/DEMO-CASE/decision','查看演练决定'))+
    link('workbench.html#overview','返回自己的工作台')+'</div></aside>' : '';
  if (version) {
    const history=records.find(r=>r.id===id.split('@')[0]);
    main.innerHTML=tab==='compare' ? compareRuleVersions(version,history) : ruleDetails(version,history);
  }
  else if (item) main.innerHTML=detail(item);
  else if (id) main.innerHTML=head('找不到事项','请回到列表确认编号。',link('#'+page,'返回列表'));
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
  const choices = '<label>处理方式<select name="disposition" required>'+
    '<option value="">请选择</option><option>对请求作出判断</option>'+
    '<option>材料不足，暂缓判断</option><option>超出协议受理范围</option></select></label>';
  const unknown = '<label>尚未确认的事实（选填）<textarea name="unknown" maxlength="4000"></textarea></label>';
  return [
    ...(isCase ? [choices] : []),
    field('outcome',isCase?'结论':'拟采用的规则正文',true),
    field('reason','事实、规则和异议怎样影响结论',true),
    field('criterion','权利冲突和判断时采用的取舍依据',true),
    ...(isCase ? [unknown,field('next','后续事项或需要的材料',true)] : []),
    decisionMaterialFields(item),
  ];
}

function field(name,label, multiline=false) {
  return '<label>'+label+(multiline ? '<textarea name="'+name+'" maxlength="4000" required></textarea>' :
    '<input name="'+name+'" maxlength="160" required>')+'</label>';
}

function form(title, description, fields, submit, onSubmit, options = {}) {
  const previousStep = typeof options.back==='function' ? '<button class="secondary" type="button" data-form-back>上一步</button>' : '';
  dialog.classList.toggle('intake-dialog',Boolean(options.progress));
  dialog.innerHTML='<div class="panel-head"><h2 id="dialog-title">'+title+'</h2><button class="secondary" data-action="close">关闭</button></div>'+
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
    if (mandatory.some(field=>!values[field.name])) { showError('请填写每个必填字段。'); return; }
    const previous=JSON.stringify(records);
    const next=onSubmit(values, data, showError);
    if (next===false) return;
    if (!persist()) { records=JSON.parse(previous); showError('保存失败，请复制保留表单内容后重试。'); return; }
    dialog.close();
    render();
    if (next) location.hash=next;
    else (main.querySelector('.case-section-heading h2') || main).focus({preventScroll:true});
    inform('已保存到此浏览器。');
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
  const ruleField = '<label>适用规则版本<select name="ruleId" required>' +
    rules.map(r=>'<option value="'+esc(r.id)+'">'+esc(r.title)+' · '+esc(r.version)+'</option>').join('') + '</select></label>';
  const heading = original?'登记修订问题':ruleIssue?'登记规则问题':'登记争议';
  const labels = ['事项与主体','请求与依据','核对并保存'];
  const draft = {ruleId:selectedRule};
  const requestLabel = ruleIssue?'需要共同解决的问题':'希望怎样处理';
  const factsLabel = original?'现行条文哪一处需要修改':ruleIssue?'现有规则卡在哪里':'双方对什么事实有分歧';
  let step = 0;
  function view() {
    const chosen = rules.find(rule=>rule.id===draft.ruleId);
    const progress='<ol class="intake-progress" aria-label="登记进度">'+labels.map((label,index)=>
      '<li'+(index===step?' aria-current="step"':'')+'>'+label+'</li>').join('')+'</ol>';
    const sections = [
      [field('title','事项标题'),field('subject','发起 AI 主体'),field('other','受影响或回应主体')],
      [field('request',requestLabel,true),field('facts',factsLabel,true),
        ...(ruleIssue ? [] : [ruleField]),
        ...(original ? ['<details class="record"><summary>查看所修订的条文</summary><p>'+esc(original.text)+'</p></details>'] : [])],
      ['<div class="record intake-review">'+definition([
        ['事项标题',esc(draft.title)],['发起主体',esc(draft.subject)],['相关主体',esc(draft.other)],
        [requestLabel,esc(draft.request)],[factsLabel,esc(draft.facts)],
        ...((original || !ruleIssue) && (original || chosen) ?
          [[original?'修订来源':'适用规则',esc((original||chosen).title)+' · '+esc((original||chosen).version)]] : []),
      ])+'</div>'],
    ];
    const help = [
      '请使用非敏感信息。登记后还可以补充材料和意见。',
      ruleIssue?'说明需要解决什么、现有规则哪里不足。':'说明请求和争议事实。保存时会固定这次登记所选的规则版本。',
      '确认无误后保存。需要修改，可返回上一步。',
    ];
    form(heading,help[step],sections[step],step===2?'保存登记':'继续',values=>{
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
  dialog.innerHTML='<div class="panel-head"><h2 id="dialog-title">'+(rule?'导出条文':'导出决定记录')+
    '</h2><button class="secondary" data-action="close">关闭</button></div>'+
    '<div class="dialog-body stack"><p class="muted">文件仅保存到你的设备。决定记录包含所引用的材料和复核理由，分享前可先核对下方内容。</p>'+
    '<label>JSON 内容<textarea class="export-text" readonly spellcheck="false"></textarea></label>'+
    '<div class="actions"><a class="btn primary" download="satya-'+esc(id)+'.json" href="'+exportUrl+'">下载 JSON</a></div></div>';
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
  const revisionField = '<label>修订规则全文（仅在修改规则时填写）<textarea name="amendment" maxlength="4000"></textarea></label>';
  const definitions={
    'execution-plan':['登记落实安排',[field('owner','处理主体'),field('action','拟落实事项',true),
      field('prerequisite','执行前要满足什么条件',true),field('receipt','怎样确认事项已经完成',true)]],
    evidence:['添加材料',[field('title','材料名称'),field('subject','提交主体'),field('source','出处或记录编号'),field('text','材料说明',true)]],
    argument:['登记意见',[field('subject','陈述主体'),'<label>态度<select name="position" required><option value="">请选择</option><option>同意</option><option>不同意</option><option>补充说明</option></select></label>',field('text','理由',true)]],
    decision:['录入演练决定',decisionFields(item)],
    review:['登记复核理由',[field('reason','哪项事实、规则或程序需要重新检查',true)]],
    'review-outcome':['记录演练复核结论',['<label>处理结果<select name="disposition" required><option value="">请选择</option><option>维持</option><option>修改</option><option>撤销</option></select></label>',
      field('outcome','复核结论与理由',true), ...(item.kind==='rules'?[revisionField]:[])]]
  };
  const reply=action.startsWith('reply-') ? item.arguments[Number(action.slice(6))] : null;
  const config=reply ? ['登记回应',[field('response','回应内容',true)]] : definitions[action];
  if (!config) return;
  const [title,fields]=config;
  form(title,'记录将保存在当前浏览器。',fields,'保存',(value,data,showError)=>{
    const at=stamp();
    if (action==='evidence') item.evidence.push({...value,at});
    else if (action==='execution-plan') {
      item.executionPlans ??= [];
      item.executionPlans.push({...value,at});
    }
    else if (action==='argument') item.arguments.push({...value,at});
    else if (action==='decision') {
      const materials = data.getAll('materials').map(index=>item.evidence[Number(index)]).filter(Boolean);
      const objections = item.arguments.filter(entry=>entry.position==='不同意' && entry.response);
      item.decision={...value,at,sources:{materials,objections}};
    }
    else if (action==='review') item.review={...value,at};
    else if (action==='review-outcome') {
      if (item.kind==='rules' && value.disposition==='修改' && !value.amendment) {
        showError('请填写修订后的规则全文。');
        return false;
      }
      if (value.disposition!=='修改') delete value.amendment;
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
    control.textContent = processPaused ? '开始滚动' : '暂停滚动';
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
