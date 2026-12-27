import assert from 'node:assert/strict';

globalThis.document={documentElement:{lang:'ru'}};
globalThis.location={search:''};
const {semester}=await import('../static/js/semester.js');
const {random}=await import('../static/js/lab.js');
const {solve}=await import('../static/js/demo-graph.js');
const {trace}=await import('../static/js/demo-numerical.js');
const {model}=await import('../static/js/demo-neural.js');

const edges=['AB4','AC2','CB1','BD5','CE7','DE1','DF6','EF3'].map(([a,b,w])=>({a,b,w:+w}));
assert.match(solve(edges,0,'A').at(-1).info,/12$/);
for(const mode of [1,2]) assert.match(solve(edges,mode,'A').at(-1).info,/F 12$/);
assert.match(solve([...edges,{a:'E',b:'A',w:-20}],2,'A').at(-1).msg,/отрицательный/);
assert.match(solve([],0,'A').at(-1).msg,/лес/);
for (const mode of [0,1,2]){
  for(const [i,root] of [1.5213797068,.7390851332,Math.SQRT2].entries()){
    assert.ok(Math.abs(trace(i,mode).at(-1).x-root)<1e-8);
  }
}
const net=model(42,.5);
net.train(1000);
for(const x of [0,1])for(const y of [0,1])assert.equal(Number(net.predict(x,y)>.5),x^y);

for(const n of [12,18,23,30]){
  const rng=random(2026);
  const sums=[[0,0],[0,0]];
  for(let j=0;j<1000;j++){
    const seed=Math.floor(rng()*4294967296);
    const pair=[0,1].map(mode=>semester(n,seed,mode));
    assert.deepEqual(pair[0].people.map(p=>p.places[0]),pair[1].people.map(p=>p.places[0]));
    for(const [i,s] of pair.entries()){
      sums[i][0]+=s.repeats/1000;sums[i][1]+=s.sd/1000;
      if(j===0){
        assert.deepEqual(s,semester(n,seed,i));
        for(let week=0;week<16;week++) assert.equal(new Set(s.people.map(p=>p.places[week])).size,n);
      }
    }
  }
  assert.ok(Math.abs(sums[0][0]-Math.floor(n/3)/n)<.015);
  assert.ok(sums[0][0]>sums[1][0]&&sums[0][1]>sums[1][1]);
  console.log(n,JSON.stringify(sums));
}

const {retrieve}=await import('../static/js/demo-chat.js');
assert.equal(retrieve('Какой срок гарантии на датчик?')[0].title,'Гарантия');
assert.equal(retrieve('Есть ли скидка для студентов?')[0].rank,0);
assert.equal(retrieve('Кто выполняет монтаж?')[0].title,'Монтаж');
