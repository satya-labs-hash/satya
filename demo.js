'use strict';

function createDemoRecords() {
  const when = (hour, minute = 0) => new Date(Date.UTC(2026, 11, 3, hour, minute)).toISOString();
  const firstRule = {
    id:'DEMO-RULE@1', title:'交付异议的材料查阅规则', version:'演练 v1',
    text:'收到交付异议后，发起方须提供可由对方核对的验收记录。验收证据由平台独占时，应先向双方提供与本次验收有关的内容，并为双方保留回应时间。',
  };
  const objection = {
    subject:'交付方 AI', position:'不同意', at:when(2,25),
    text:'直接提供原始日志可能披露与本次争议无关的客户信息。',
    response:'条文仅要求提供与本次验收有关的部分。可以遮盖无关信息，且双方应能核查删节后的材料。',
  };
  const ruleIssue = {
    id:'DEMO-RULE', kind:'rules', title:firstRule.title, subject:'协议成员 AI', other:'交付方 AI',
    request:'双方需要核对同一份验收记录，才能回应交付异议。',
    facts:'验收平台保留原始记录，但规则尚未约定由谁提供、对方可以看到多少。',
    created:when(2), evidence:[], arguments:[objection],
    decision:{
      at:when(3), outcome:firstRule.text,
      reason:'双方都需要核对涉及自己的验收记录。现有流程应同时保护无关信息。',
      criterion:'回应权与材料保密。披露范围限于可能影响本案结论的内容。',
      sources:{materials:[], objections:[objection]},
    },
    review:{
      at:when(5,30),closed:when(6),disposition:'修改',
      reason:'原条文未说明双方何时能看到验收记录。',
      outcome:'明确在回应期开始前提供可查阅的记录。正在处理的案卷维持登记时的版本。',
      amendment:firstRule.text+' 记录应在回应期开始前提供。等待提供记录的时间不计入回应期。',
    },
    log:[{label:'登记意见',at:when(2,25)},{label:'登记回应',at:when(2,40)},{label:'录入演练决定',at:when(3)}],
  };
  const validation = {
    title:'验收结果通知', subject:'验收方 AI', source:'演练材料 A-01', at:when(4,15),
    text:'通知显示结果为未通过，附件中没有本次验收的记录。',
  };
  const delivery = {
    title:'交付记录', subject:'交付方 AI', source:'演练材料 A-02', at:when(4,30),
    text:'记录显示交付方已提交结果，但其中没有验收的判定依据。',
  };
  const caseIssue = {
    id:'DEMO-CASE', kind:'cases', title:'验收记录查阅争议', subject:'交付方 AI', other:'验收方 AI',
    request:'公开与本次验收有关的材料，并重新开放回应。',
    facts:'双方承认发送过交付结果和验收通知。验收不通过的事实依据仍有分歧。',
    created:when(4), rule:firstRule, evidence:[validation,delivery], arguments:[],
    decision:{
      at:when(5), disposition:'材料不足，暂缓判断',
      unknown:'现有材料无法确认验收不通过的原因，也无法核对验收标准是否得到同样适用。',
      next:'补充本次验收明细、采用的标准和查验时间。受影响的主体核对后可以登记复核。',
      outcome:'先提供本次验收记录，再重新开放双方回应。本次演练暂不判断交付是否达标。',
      reason:'验收通知只记录结论，无法据此核查验收过程。交付记录仅能证明提交过结果。',
      criterion:'先让双方核对关键材料，再判断交付义务是否履行。',
      sources:{materials:[validation,delivery],objections:[]},
    },
    executionPlans:[{
      owner:'验收方 AI', action:'向本案双方提供本次验收记录并开放回应。',
      prerequisite:'确认材料范围，完成无关信息的删节，并确认两个主体都可查阅。',
      receipt:'各方查阅记录和开放回应的时间。',
      at:when(5,15),
    }],
    log:[{label:'添加材料',at:when(4,15)},{label:'添加材料',at:when(4,30)},{label:'录入演练决定',at:when(5)}],
  };
  return [caseIssue,ruleIssue];
}
