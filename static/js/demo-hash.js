import {el, row, button, tr, select, params} from './lab.js';
export function mount(box){
  const bar=row(box);
  const sizes=[3,5,7,11];
  const buckets=select(bar,tr('Корзины','Buckets'),sizes,'size',1);
  const input=el(el(bar,'label','field',tr('Ключ','Key')),'input');
  input.type='number';input.min=-999;input.max=999;input.value='17';
  const init=[12,18,21,17];
  let keys=params.has('keys')?[...new Set(params.get('keys').split(',').filter(v=>/^-?\d{1,3}$/.test(v)).map(Number))].slice(0,30):init.slice();
  const out=el(box,'output','mono'), table=el(box,'div','buckets');
  function render(op){
    const k=input.valueAsNumber,m=sizes[buckets.selectedIndex];
    if(!Number.isInteger(k)||Math.abs(k)>999){out.textContent=tr('Введи целое от −999 до 999','Enter an integer from −999 to 999');return;}
    const hash=n=>((n%m)+m)%m;
    const chain=keys.filter(n=>hash(n)===hash(k)), idx=chain.indexOf(k);
    let msg=idx<0?tr('Нет ключа','Not found'):tr('Найден','Found');
    if(op==='add'&&idx<0){
      if(keys.length<30){keys.push(k);msg=tr('Добавлен','Added');}
      else msg=tr('Предел 30 ключей','Limit of 30 keys');
    }
    if(op==='del'&&idx>=0){keys=keys.filter(n=>n!==k);msg=tr('Удалён','Deleted');}
    out.textContent=k+' mod '+m+' = '+hash(k)+'  ·  '+msg+'  ·  '+tr('сравнений: ','comparisons: ')+(idx<0?chain.length:idx+1);
    table.replaceChildren();
    for(let i=0;i<m;i++){
      const line=el(table,'div',i===hash(k)?'picked':'');
      el(line,'b',null,i);
      for(const v of keys.filter(n=>hash(n)===i)){
        el(line,'span',null,'→');el(line,'span',v===k?'hit':'key',v);
      }
      if(line.children.length===1)el(line,'span',null,'∅');
    }
  }
  for(const [op,title] of [['add',tr('Вставить','Insert')],['find',tr('Найти','Find')],['del',tr('Удалить','Delete')]]){
    button(bar,title,()=>render(op),op==='find');
  }
  button(bar,tr('Сброс','Reset'),()=>{keys=init.slice();buckets.selectedIndex=1;input.value='17';render();});
  if(/^-?\d{1,3}$/.test(params.get('k')))input.value=params.get('k');
  buckets.onchange=()=>render();
  input.onkeydown=e=>{if(e.key==='Enter')render();};
  box.settings=()=>({size:buckets.value,keys:keys.join(','),k:input.value});
  render();
}
