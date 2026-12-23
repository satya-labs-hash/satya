'use strict';

const baseline = {
  version: 'DEMO-RULESET@1',
  sections: [
    {id:'2', text:'When inspection evidence is disputed, the platform must give both parties access to the relevant records before the response period begins.'},
    {id:'5', text:'The response period does not begin until both parties have access under [§2].'},
    {id:'8', text:'A party may seek review if inspection records required by [§2] were withheld.'},
  ],
};
const drafts = {
  original: {baseVersion:baseline.version, amendments:[
    {op:'renumber', id:'2', to:'4'},
  ]},
  revised: {baseVersion:baseline.version, amendments:[
    {op:'renumber', id:'2', to:'4'},
    {op:'replace', id:'5', from:'[§2]', to:'[§4]'},
    {op:'replace', id:'8', from:'[§2]', to:'[§4]'},
  ]},
};

function reviewAmendment(base, draft) {
  if (draft?.baseVersion !== base.version || !Array.isArray(draft.amendments) || !draft.amendments.length) {
    throw new Error('Enter a draft with the displayed baseVersion and at least one amendment.');
  }

  const sections = new Map(base.sections.map(({id,text}) => [id,{id,text,origin:id}]));
  const lastChange = new Map();
  for (const [index, change] of draft.amendments.entries()) {
    const step = index + 1;
    const reject = message => { throw new Error('Amendment '+step+': '+message); };
    if (!change || typeof change.id !== 'string' || !/^[1-9][0-9]*$/.test(change.id)) reject('use a positive section number as a string.');
    const current = sections.get(change.id);
    if (!current) reject('section '+change.id+' does not exist at this step.');
    switch (change.op) {
      case 'renumber':
        if (typeof change.to !== 'string' || !/^[1-9][0-9]*$/.test(change.to)) reject('provide a valid destination section number.');
        if (sections.has(change.to)) reject('section '+change.to+' is already occupied.');
        sections.delete(change.id);
        sections.set(change.to,{...current,id:change.to});
        lastChange.set(change.id, step);
        break;
      case 'replace': {
        if (typeof change.from !== 'string' || !change.from || typeof change.to !== 'string') reject('provide the exact text to replace and its replacement.');
        const parts = current.text.split(change.from);
        if (parts.length !== 2) reject('the target text must occur exactly once.');
        const text = parts.join(change.to);
        if (!text.trim()) reject('a section cannot be empty. Use remove to delete it.');
        sections.set(change.id,{...current,text});
        break;
      }
      case 'remove':
        sections.delete(change.id);
        lastChange.set(change.id, step);
        break;
      default:
        reject('supported operations are renumber, replace and remove.');
    }
  }

  const findings = [];
  for (const section of sections.values()) {
    const references = new Set(Array.from(section.text.matchAll(/\[§([^\]\r\n]+)\]/g), match => match[1]));
    const existingSource = base.sections.find(item => item.id === section.origin);
    for (const target of references) {
      const targetAfter = sections.get(target);
      const referencedBefore = existingSource?.text.includes('[§'+target+']');
      const reused = targetAfter && referencedBefore && targetAfter.origin !== target &&
        base.sections.some(item => item.id === target);
      if (!targetAfter || reused) findings.push({
        type:targetAfter ? 'Reference now points to another section' : 'Dangling reference',
        section:section.id,
        target,
        excerpt:section.text,
        amendment:lastChange.get(target) ?? null,
      });
    }
  }

  return {baseVersion:base.version, sections:[...sections.values()].sort((a,b) => Number(a.id)-Number(b.id)), findings,
    checked:['Amendment targets and exact replacement text','Numbering collisions','Missing or reassigned explicit references'],
    reviewRequired:['Confirm policy intent, interpretation, authority, effective date and transition rules.']};
}

if (typeof module !== 'undefined') module.exports = {baseline, drafts, reviewAmendment};

if (typeof document !== 'undefined') {
  const editor = document.querySelector('#draft');
  const status = document.querySelector('#check-status');
  const proposed = document.querySelector('#proposed');
  const findings = document.querySelector('#findings');
  const exportButton = document.querySelector('#export');
  let packet;

  const record = (heading, body) => {
    const article = document.createElement('article');
    const label = document.createElement('h3');
    const content = document.createElement('p');
    label.textContent = heading;
    content.textContent = body;
    article.append(label,content);
    return article;
  };
  const renderSections = (target, sections) => target.replaceChildren(
    ...sections.map(({id,text}) => record('§'+id,text))
  );
  function run() {
    packet = null;
    exportButton.disabled = true;
    proposed.replaceChildren();
    findings.replaceChildren();
    try {
      const draft = JSON.parse(editor.value);
      const result = reviewAmendment(baseline,draft);
      packet = {schemaVersion:1, verification:'deterministic-browser-replay', baseline, draft, result};
      renderSections(proposed,result.sections);
      const count = result.findings.length;
      status.textContent = count ? count+' reference '+(count===1?'finding':'findings') : 'No reference findings in the checked scope';
      findings.replaceChildren(...result.findings.map(item =>
        record(item.type+' in §'+item.section,
          'Reference to §'+item.target+'. '+(item.amendment ? 'Affected by amendment '+item.amendment+'. ' : '')+item.excerpt)));
      exportButton.disabled = false;
    } catch(error) {
      status.textContent = error.message;
    }
  }
  function load(name) {
    editor.value = JSON.stringify(drafts[name],null,2);
    run();
  }
  renderSections(document.querySelector('#baseline'),baseline.sections);
  document.querySelector('#original').addEventListener('click',() => load('original'));
  document.querySelector('#revised').addEventListener('click',() => load('revised'));
  document.querySelector('form').addEventListener('submit',event => { event.preventDefault(); run(); });
  editor.addEventListener('input',() => {
    packet = null;
    exportButton.disabled = true;
    proposed.replaceChildren();
    findings.replaceChildren();
    status.textContent = 'Draft edited. Run checks to review this version.';
  });
  exportButton.addEventListener('click',() => {
    if (!packet) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(packet,null,2)],{type:'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'satya-amendment-review.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  });
  load('original');
}
