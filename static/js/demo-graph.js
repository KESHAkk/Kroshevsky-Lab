import {tr, params, el, row, select, button, stepper, number} from './lab.js';

const sample='A B 4\nA C 2\nC B 1\nB D 5\nC E 7\nD E 1\nD F 6\nE F 3';
const vertices='ABCDEF';
function parse(input, mode) {
  const edges=[], seen=new Set();
  for (const line of input.trim().toUpperCase().split(/\n/)) {
    if (!line.trim()) continue;
    const m=line.trim().match(/^([A-F])\s+([A-F])\s+(-?\d{1,2})$/);
    if (!m || m[1]===m[2]) throw Error(tr('Формат ребра: A B 4. Вершины A–F, вес от −99 до 99.','Use A B 4. Vertices A–F, weight −99 to 99.'));
    const [,a,b,w]=m;
    const key=mode===2?a+b:[a,b].sort().join('');
    if(seen.has(key)) throw Error(tr('Повтор ребра ','Duplicate edge ')+key);
    if(mode===1 && +w<0) throw Error(tr('Для Дейкстры нужен вес ≥ 0.','Dijkstra requires nonnegative weights.'));
    seen.add(key);edges.push({a,b,w:+w});
  }
  return edges;
}
export function solve(edges,mode,source) {
  const frames=[], chosen=new Set(), dist={}, pred={};
  for(const v of vertices) dist[v]=v===source?0:Infinity;
  const info=()=>[...vertices].map(v=>v+' '+(isFinite(dist[v])?dist[v]:'∞')).join('   ');
  function frame(msg,active=null) {
    frames.push({msg,active,selected:new Set(mode?Object.values(pred):chosen),info:mode?info():tr('Сумма весов: ','Total weight: ')+[...chosen].reduce((s,e)=>s+e.w,0)});
  }
  frame(mode?tr('Старт из ','Start at ')+source:tr('Рассматриваем рёбра по возрастанию веса.','Consider edges in ascending weight order.'));
  if(!mode){
    const parent={};
    const root=v=>parent[v] ? (parent[v]=root(parent[v])) : v;
    for(const e of [...edges].sort((a,b)=>a.w-b.w)){
      const x=root(e.a),y=root(e.b);
      if(x!==y){parent[x]=y;chosen.add(e);}
      frame(e.a+'–'+e.b+' · '+(x===y?tr('Пропускаем цикл','Skip cycle'):tr('Объединяем компоненты','Merge components')),e);
      if(chosen.size===5) break;
    }
    frame(chosen.size===5?tr('Минимальное остовное дерево','Minimum spanning tree'):tr('Граф несвязный. Получился лес.','Disconnected graph. Result is a forest.'));
    return frames;
  }
  const relax=(e,a,b)=>{
    if(dist[a]+e.w>=dist[b])return false;
    dist[b]=dist[a]+e.w;pred[b]=e;
    frame(a+' → '+b+' · '+dist[a]+' + ('+e.w+') = '+dist[b],e);return true;
  };
  if(mode===1){
    const adjacency=Object.fromEntries([...vertices].map(v=>[v,[]]));
    edges.forEach(e=>{adjacency[e.a].push(e);adjacency[e.b].push(e);});
    const todo=new Set(vertices);
    while(todo.size){
      const a=[...todo].sort((x,y)=>dist[x]-dist[y])[0];
      if(!isFinite(dist[a]))break;
      todo.delete(a);frame(tr('Фиксируем ','Finalize ')+a);
      for(const e of adjacency[a])relax(e,a,e.a===a?e.b:e.a);
    }
  }else{
    for(let i=1;i<=5;i++){
      frame(tr('Проход ','Pass ')+i);
      let changed=false;
      for(const e of edges)if(relax(e,e.a,e.b))changed=true;
      if(!changed)break;
    }
    const bad=edges.find(e=>dist[e.a]+e.w<dist[e.b]);
    if(bad){frame(tr('Достижим отрицательный цикл. Оценки не окончательны.','Reachable negative cycle. Estimates are not final.'),bad);return frames;}
  }
  frame(tr('Кратчайшие расстояния · ∞ означает, что пути нет.','Shortest distances · ∞ means unreachable.'));
  return frames;
}
function draw(box,edges,f,directed){
  box.replaceChildren();
  const svg=(tag,attrs,text)=>{
    const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
    if(text!=null)node.textContent=text;
    box.append(node);return node;
  };
  const pos={A:[48,155],B:[206,45],C:[195,260],D:[435,50],E:[425,268],F:[590,150]};
  const labels=[];
  for(const edge of edges){
    const {a,b,w}=edge,[x,y]=pos[a],[u,v]=pos[b],angle=Math.atan2(v-y,u-x);
    const offset=directed && edges.some(e=>e.a===b&&e.b===a)?10:0;
    const len=Math.hypot(u-x,v-y),color=f.active===edge?'var(--ink)':f.selected.has(edge)?'var(--hue)':'var(--ink2)';
    const attrs={transform:'translate('+x+' '+y+') rotate('+angle*180/Math.PI+') translate(0 '+offset+')'};
    svg('line',{...attrs,x1:22,x2:len-23,stroke:color,'stroke-width':f.active===edge||f.selected.has(edge)?5:1.7});
    if(directed)svg('polygon',{...attrs,points:[len-23,0,len-37,-6,len-37,6].join(' '),fill:color});
    labels.push({x:x+(u-x)*0.46-(offset?17:0)*Math.sin(angle),y:y+(v-y)*0.46+(offset?17:0)*Math.cos(angle),w});
  }
  for(const {x,y,w} of labels)svg('text',{x,y,stroke:'var(--win)','stroke-width':8,'paint-order':'stroke'},w);
  for(const [v,[cx,cy]] of Object.entries(pos)){
    svg('circle',{cx,cy,r:23,fill:'var(--win)',stroke:'var(--hue)','stroke-width':3});
    svg('text',{x:cx,y:cy},v);
  }
}
export function mount(box){
  const bar=row(box);
  const mode=select(bar,tr('Алгоритм','Algorithm'),tr(['Крускал','Дейкстра','Беллман — Форд'],['Kruskal','Dijkstra','Bellman–Ford']),'mode');
  const start=select(bar,tr('Старт','Source'),[...vertices],'start');
  const editor=el(box,'details');
  el(editor,'summary',null,tr('Редактировать рёбра','Edit edges'));
  const field=el(editor,'label','field',tr('Откуда, куда, вес · A–F','From, to, weight · A–F'));
  const input=el(field,'textarea');input.rows=8;input.maxLength=320;
  input.value=(params.get('edges')??sample).slice(0,320);
  const buttons=row(editor);
  button(buttons,tr('Применить','Apply'),()=>build(),true);
  button(buttons,tr('Пример','Example'),()=>{input.value=sample;build();});
  const output=el(box,'div','lab-stack');
  function build(i=0){
    output.replaceChildren();start.disabled=!mode.selectedIndex;
    const m=mode.selectedIndex, data=input.value;
    let edges;
    try {edges=parse(data,m);}catch(e){editor.open=true;el(output,'p',null,e.message);return;}
    const frames=solve(edges,m,vertices[start.selectedIndex]);
    el(output,'p','demo-msg',m===2?tr('Ориентированный граф · стрелки задают направление','Directed graph · follow the arrows'):tr('Неориентированный граф · жирным выделены выбранные рёбра','Undirected graph · bold edges show the selection'));
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 640 310');svg.setAttribute('aria-hidden','true');svg.classList.add('network');output.append(svg);
    const status=el(output,'output','mono');
    const step=stepper(output,j=>{const f=frames[j];draw(svg,edges,f,m===2);status.textContent=f.msg+'\n'+f.info;},frames.length-1,i);
    box.settings=()=>({mode:m,edges:data,start:start.value,step:step()});
  }
  mode.onchange=start.onchange=()=>build();build(Math.floor(number('step',0,0,200)));
}
