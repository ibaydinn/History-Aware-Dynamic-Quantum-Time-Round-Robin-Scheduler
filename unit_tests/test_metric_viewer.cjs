const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {improvement, parseReport, discoverMetrics, metricValue} = require('../tools/metric_viewer.js');
const report = (name='RR', wait=4, hash='same') => ({scheduler:{name,configuration:{quantum:2}},task_input_hash:hash,
  overall:{cycle_count:2,context_switch_count:3,average_turnaround_time:8,average_response_time:2,
    average_waiting_time:wait,deadline_miss_count:1,average_deadline_miss_time:2}});
test('signed improvement and zero or undefined baselines',()=>{
  assert.equal(improvement(10,8),20);assert.equal(improvement(10,12),-20);
  assert.equal(improvement(10,0),100);assert.equal(improvement(0,0),0);
  assert.equal(improvement(0,1),null);assert.equal(improvement(null,2),null);
  assert.equal(improvement(2,null),null);
});
test('report metadata, old report fallback, and invalid inputs',()=>{
  assert.equal(parseReport(report(),'a.json').label,'RR');
  const old = report();delete old.scheduler;delete old.task_input_hash;
  assert.equal(parseReport(old,'old.json').label,'old');assert.equal(parseReport(old,'old.json').hash,null);
  assert.throws(()=>parseReport({task_cycles:[]},'raw.json'),/metrics report/);
  for (const value of [-1,undefined,Infinity,'2']) {
    const bad=report();bad.overall.average_waiting_time=value;assert.throws(()=>parseReport(bad,'bad.json'));
  }
});
class Element {
  constructor(tag='div'){this.tag=tag;this.tagName=tag;this.children=[];this.attrs={};this.listeners={};this.style={};this.value='';this.files=[];this.textContent='';}
  appendChild(n){this.children.push(n);return n;}
  replaceChildren(){this.children=[];}
  setAttribute(k,v){this.attrs[k]=String(v);}
  getAttribute(k){return this.attrs[k];}
  querySelectorAll(){return this.children.flatMap(n=>[n,...n.querySelectorAll()]);}
  cloneNode(){const n=new Element(this.tag);n.attrs={...this.attrs};n.textContent=this.textContent;for(const c of this.children)n.appendChild(c.cloneNode());return n;}
  remove(){}
  addEventListener(k,v){this.listeners[k]=v;}
  click(){return this.listeners.click?.();}
}
test('multiple files, baseline selection, stable colors, mismatch, removal and clear',async()=>{
  const ids=['aggregation','aggregation-label','export-background','export-svg','export-png','export-layout','export-status','select-all','select-none','load','clear','files','direct','relative','baseline-label','baseline','explanation','notice','runs','empty','charts','values','error'];
  const els=Object.fromEntries(ids.map(id=>[id,new Element()]));
  const downloads=[], blobs=new Map();let serial=0;
  const document={body:new Element(),getElementById:id=>els[id],createElement:tag=>{
    const n=new Element(tag);
    if(tag==='a')n.click=()=>downloads.push({name:n.attrs.download,blob:blobs.get(n.attrs.href)});
    if(tag==='canvas'){n.getContext=()=>({drawImage(){}});n.toBlob=cb=>cb(new Blob(['png'],{type:'image/png'}));}
    return n;
  },createElementNS:(_,tag)=>new Element(tag)};
  const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
  const serialize=n=>`<${n.tag} ${Object.entries(n.attrs).map(([k,v])=>`${k}="${escape(v)}"`).join(' ')}>${escape(n.textContent)}${n.children.map(serialize).join('')}</${n.tag}>`;
  vm.runInNewContext(fs.readFileSync(require.resolve('../tools/metric_viewer.js'),'utf8'),{document,Intl,console,Blob,
    URL:{createObjectURL:b=>{const id='blob:'+serial++;blobs.set(id,b);return id;},revokeObjectURL(){}},
    XMLSerializer:class{serializeToString(n){return serialize(n);}},
    Image:class{set src(value){this.onload();}},setTimeout:fn=>fn()});
  const load=async(data)=>{els.files.files=data.map(([name,json])=>({name,text:async()=>JSON.stringify(json)}));await els.files.listeners.change();};
  await load([['a.json',report('A',4)],['b.json',report('B',2)]]);
  assert.equal(els.charts.children.length,7);assert.equal(els.runs.children.length,2);
  const colors=els.runs.children.map(r=>r.children[0].style.background);
  assert.notEqual(colors[0],colors[1]);
  els.relative.click();
  const flatten=n=>[n,...n.children.flatMap(flatten)];
  assert(flatten(els.charts).some(n=>n.textContent==='+50%'));
  els.baseline.value='1';els.baseline.listeners.change();
  assert(flatten(els.charts).some(n=>n.textContent==='-100%'));
  assert.deepEqual(els.runs.children.map(r=>r.children[0].style.background),colors);
  await load([['bad.json',{}],['different.json',report('C',3,'different')]]);
  assert.match(els.error.textContent,/bad.json/);assert.match(els.notice.textContent,/hashes differ/);
  assert.equal(els.charts.children.length,0);
  els.runs.children[2].children[2].click();assert.equal(els.charts.children.length,7);
  els.direct.click();assert.equal(els.charts.children.length,7);
  assert.equal(els['export-svg'].disabled,false);
  await els['export-svg'].click();
  let svg=await downloads.at(-1).blob.text();
  assert.equal(downloads.at(-1).name,'results-direct-selected.svg');
  assert(svg.includes('Average waiting time'));assert(svg.includes('A'));
  assert(!svg.includes('#ffffff'));
  els['export-background'].value='white';await els['export-svg'].click();
  assert((await downloads.at(-1).blob.text()).includes('fill="#ffffff"'));
  assert(!svg.includes('var('));assert(svg.includes('fill="#20242b"'));
  els['select-none'].click();assert.equal(els['export-svg'].disabled,true);
  const checkbox=els.charts.children[4].children[0].children[0].children[0];
  checkbox.checked=true;checkbox.listeners.change();
  await els['export-svg'].click();svg=await downloads.at(-1).blob.text();
  assert.equal(downloads.at(-1).name,'results-direct-average_waiting_time.svg');
  assert(!svg.includes('Average turnaround time'));assert(svg.includes('Average waiting time'));
  els['select-all'].click();els['export-layout'].value='separate';
  let before=downloads.length;await els['export-svg'].click();assert.equal(downloads.length-before,7);
  els.relative.click();els['export-layout'].value='combined';await els['export-svg'].click();
  svg=await downloads.at(-1).blob.text();assert(svg.includes('Baseline: B'));assert(svg.includes('-100%'));
  await els['export-png'].click();assert.equal(downloads.at(-1).blob.type,'image/png');
  assert.equal(downloads.at(-1).name,'results-relative-selected.png');
  assert.equal(els.error.textContent,'');
  els.direct.click();
  const extended = report('New');
  extended.overall.mean_tardiness_all_cycles = 1.25;
  extended.overall.future_metric = 42;
  extended.overall.statistics = {waiting_time: {mean: 4}};
  await load([['new.json', extended]]);
  assert.equal(els.charts.children.length, 9);
  assert(flatten(els.charts).some(n => n.textContent === 'Mean tardiness all cycles'));
  assert(flatten(els.charts).some(n => n.textContent === 'N/A'));
  els['export-layout'].value = 'combined';
  await els['export-svg'].click();
  svg = await downloads.at(-1).blob.text();
  assert(svg.includes('Future metric')); assert(svg.includes('42'));
  els.relative.click();
  assert(flatten(els.charts).some(n => n.textContent === 'N/A'));
  els.clear.click();
  els.direct.click();
  const scene = {...report(), scope:'scene', aggregation:'equal_weight_tests', test_count:2,
    weighted_overall:{cycle_count:4,context_switch_count:1.5,average_waiting_time:17.25}};
  await load([['scene.json',scene]]);
  els['aggregation'].value='weighted';els['aggregation'].listeners.change();
  assert(flatten(els.charts).some(n=>n.textContent==='17.25'));
  els['aggregation'].value='average';els['aggregation'].listeners.change();
  assert(!flatten(els.charts).some(n=>n.textContent==='17.25'));
  els.clear.click();assert.equal(els.runs.children.length,0);assert.equal(els.empty.hidden,false);
});

test('scene comparison uses scene hash, not a single test hash',()=>{
  const r=report();r.scope='scene';r.scene_input_hash='scene-hash';r.test_count=20;
  const parsed=parseReport(r,'scene.json');
  assert.equal(parsed.hash,'scene-hash');assert.equal(parsed.scope,'scene');assert.equal(parsed.testCount,20);
});

test('averaged scene counts can be fractional; individual test counts cannot',()=>{
 const r=report();r.scope='scene';r.aggregation='equal_weight_tests';r.test_count=2;
 r.overall.cycle_count=2.5;r.overall.context_switch_count=1.5;r.overall.deadline_miss_count=.5;
 assert.equal(parseReport(r,'scene.json').overall.context_switch_count,undefined);
 assert.equal(parseReport(report(),'legacy.json').overall.context_switches_per_cycle,1.5);
 delete r.scope;assert.throws(()=>parseReport(r,'test.json'));
});

test('discovers union of scalar metrics without requiring the old field list', () => {
  const first = parseReport({overall: {new_metric: 2, optional: null, statistics: {new_metric: {mean: 2}}}}, 'one.json');
  const second = parseReport({overall: {another_metric: 3}}, 'two.json');
  assert.deepEqual(discoverMetrics([first, second]).map(m => m[0]), ['new_metric', 'optional', 'another_metric']);
  assert.equal(metricValue(second, 'new_metric'), null);
  assert.equal(improvement(metricValue(first, 'new_metric'), metricValue(second, 'new_metric')), null);
  assert.throws(() => parseReport({overall: []}, 'bad.json'));
  assert.throws(() => parseReport({overall: {statistics: {}}}, 'bad.json'));
});
