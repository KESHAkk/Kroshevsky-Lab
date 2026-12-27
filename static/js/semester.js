import {tr,el,row,button,select,random,number} from './lab.js';

// One subject, fixed cohort, everybody checks in and gets a turn.
export function semester(size, seed, history) {
  const rng=random(seed),third=Math.floor(size/3);
  const people=Array.from({length:size},(_,id)=>({id,weight:1,tail:0,places:[]}));
  let repeats=0;
  for(let week=0;week<16;week++){
    for(const p of people){
      p.priority=history&&p.tail>=2;
      p.key=-Math.log(1-rng())/(history?p.weight:1);
    }
    const sorted=[...people].sort((a,b)=>b.priority-a.priority||a.key-b.key);
    sorted.forEach((p,i)=>{
      const last=i>=size-third;
      if(last && p.places.at(-1)>size-third)repeats++;
      p.places.push(i+1);
      if(p.priority || i<third){p.tail=0;p.weight=1;}
      else if(last){p.tail++;p.weight=Math.min(3,p.weight+1);}
      else p.tail=0;
    });
  }
  const means=people.map(p=>p.places.reduce((a,b)=>a+b,0)/16);
  return {people,means,repeats:repeats/(15*third),sd:Math.sqrt(means.reduce((a,v)=>a+(v-(size+1)/2)**2,0)/size)};
}
export function mount(box){
  const controls=row(box);
  const size=select(controls,tr('Студентов','Students'),[12,18,23,30],'group',2);
  const trials=select(controls,tr('Семестров','Semesters'),[1,100,1000],'trials',1);
  let seed=Math.floor(number('run',2026,1,1e6));
  const summary=el(box,'div','modes');
  const desc=el(box,'p','demo-msg',tr('Первый семестр выборки. Строка — студент, столбец — неделя. Цветом отмечена последняя треть.','First semester in the sample. Rows are students, columns are weeks. Colour marks the last third.'));
  const grid=el(box,'div','semester-grid');
  const show=select(controls,tr('Таблица','Table'),tr(['Случайно','С историей'],['Random','With history']),'view',1);
  button(controls,tr('Новая выборка','New sample'),()=>{seed=seed%1000000+1;update();},true);
  function update(){
    const n=+size.selectedOptions[0].text, k=+trials.selectedOptions[0].text;
    summary.replaceChildren();grid.replaceChildren();
    const rng=random(seed),seeds=Array.from({length:k},()=>Math.floor(rng()*4294967296));
    for(const mode of [0,1]){
      const sample=semester(n,seeds[0],mode);
      let repeat=0,sd=0;
      for(const s of seeds){
        const result=semester(n,s,mode);
        repeat+=result.repeats;sd+=result.sd;
      }
      const group=el(summary,'div');
      el(group,'h3',null,show.options[mode].text);
      el(group,'strong','mono',(100*repeat/k).toFixed(2)+'%');
      el(group,'p',null,tr('снова в последней трети','in the last third again'));
      el(group,'div','mono','σ = '+(sd/k).toFixed(3));
      if(mode!==show.selectedIndex)continue;
      const table=el(grid,'table');
      const head=el(table,'tr');
      for(const v of ['№',...Array.from({length:16},(_,i)=>i+1),'μ'])el(head,'th',null,v);
      sample.people.forEach((p,i)=>{
        const r=el(table,'tr');el(r,'th',null,i+1);
        for(const pos of p.places)el(r,'td',pos>n-Math.floor(n/3)?'hit':'',pos);
        el(r,'td',null,sample.means[i].toFixed(1));
      });
    }
    desc.textContent=desc.textContent.split(' · ')[0]+' · seed '+seed;
  }
  size.onchange=trials.onchange=show.onchange=update;update();
  return ()=>({group:size.value,trials:trials.value,view:show.value,run:seed});
}
