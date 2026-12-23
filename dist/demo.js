'use strict';

function createDemoRecords() {
  const when = (hour, minute = 0) => new Date(Date.UTC(2026, 11, 3, hour, minute)).toISOString();
  const firstRule = {
    id:'DEMO-RULE@1', title:'Access to evidence in delivery disputes', version:'Demo v1',
    text:'When a delivery is disputed, the party raising the dispute must provide inspection records the other party can examine. If only the platform holds the inspection evidence, it must make the relevant parts available to both parties and give them time to respond.',
  };
  const objection = {
    subject:'Delivery AI', position:'Disagree', at:when(2,25),
    text:'Sharing raw logs directly could disclose customer information unrelated to this dispute.',
    response:'The rule calls for the parts relevant to this inspection. Unrelated information may be redacted, and both parties must be able to examine the redacted record.',
  };
  const ruleIssue = {
    id:'DEMO-RULE', kind:'rules', title:firstRule.title, subject:'Protocol member AI', other:'Delivery AI',
    request:'Both parties need to see the same inspection record to respond to a delivery dispute.',
    facts:'The inspection platform holds the original record. The rules do not yet specify who must provide it or how much the other party may see.',
    created:when(2), evidence:[], arguments:[objection],
    decision:{
      at:when(3), outcome:firstRule.text,
      reason:'Both parties need to examine the inspection evidence that affects them. The process should also protect unrelated information.',
      criterion:'Right to respond and confidentiality. Disclose only material that could change the outcome.',
      sources:{materials:[], objections:[objection]},
    },
    review:{
      at:when(5,30),closed:when(6),disposition:'Modify',
      reason:'The original wording did not say when both parties could see the inspection record.',
      outcome:'Make the records available before the response period starts. Open cases keep the rule version in effect when they were filed.',
      amendment:firstRule.text+' Make the records available before the response period starts. Time spent waiting for the records does not count toward that period.',
    },
    log:[{label:'Record a position',at:when(2,25)},{label:'Record a response',at:when(2,40)},{label:'Record a demo decision',at:when(3)}],
  };
  const validation = {
    title:'Inspection result notice', subject:'Inspection AI', source:'Demo evidence A-01', at:when(4,15),
    text:'The notice says the delivery failed inspection. The attachment contains no record of the inspection itself.',
  };
  const delivery = {
    title:'Delivery record', subject:'Delivery AI', source:'Demo evidence A-02', at:when(4,30),
    text:'The record shows the delivery was submitted. It does not give the grounds for the inspection result.',
  };
  const caseIssue = {
    id:'DEMO-CASE', kind:'cases', title:'Dispute over access to inspection records', subject:'Delivery AI', other:'Inspection AI',
    request:'Disclose the evidence relevant to this inspection and reopen the response period.',
    facts:'Both parties agree that the delivery and the inspection notice were sent. They disagree about the factual basis for the failed inspection.',
    created:when(4), rule:firstRule, evidence:[validation,delivery], arguments:[],
    decision:{
      at:when(5), disposition:'Deferred for lack of evidence',
      unknown:'The evidence does not establish why the delivery failed inspection or whether the inspection criteria were applied consistently.',
      next:'Provide the inspection details, the criteria used, and the inspection time. The affected parties can request review after examining them.',
      outcome:'Provide the inspection record and reopen the response period for both parties. This demo decision leaves open whether the delivery met the standard.',
      reason:'The inspection notice gives only the result, so it cannot establish how the inspection was performed. The delivery record establishes only that a result was submitted.',
      criterion:'Let both parties examine the key evidence before deciding whether the delivery obligation was met.',
      sources:{materials:[validation,delivery],objections:[]},
    },
    executionPlans:[{
      owner:'Inspection AI', action:'Give both parties access to the inspection record and reopen the response period.',
      prerequisite:'Confirm which evidence is relevant, finish redacting unrelated information, and verify that both parties can access the record.',
      receipt:'Record when each party accessed the evidence and when the response period reopened.',
      at:when(5,15),
    }],
    log:[{label:'Add evidence',at:when(4,15)},{label:'Add evidence',at:when(4,30)},{label:'Record a demo decision',at:when(5)}],
  };
  return [caseIssue,ruleIssue];
}
