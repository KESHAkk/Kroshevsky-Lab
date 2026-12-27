import {tr, el, stepper,number} from './lab.js';
export function mount(box){
  const code=['int *p = malloc(2 * sizeof *p);','p[0] = 7;','int *q = p;','q[1] = 42;','free(p);','p = NULL;','q = NULL;'];
  const notes=tr(['Входим в функцию.','Память выделена. Значения ещё не заданы.','Первый int занимает четыре байта.','Оба указателя ссылаются на один блок.','Чтение p[1] теперь даст 42.','Блок освобождён. Оба указателя больше нельзя использовать для доступа к нему.','Переменная q не изменилась.','Оба указателя обнулены.'],
  ['Enter the function.','Memory allocated. Values are indeterminate.','The first int takes four bytes.','Both pointers reference the same block.','Reading p[1] now gives 42.','Block freed. Neither pointer may access it.','q is unchanged.','Both pointers are null.']);
  const prog=el(box,'div','program');
  const lines=code.map(v=>el(prog,'code',null,v));
  const diagram=el(box,'div','mem');
  const note=el(box,'output');
  const step=stepper(box,i=>{
    lines.forEach((line,n)=>line.classList.toggle('hit',i===n+1));
    note.textContent=notes[i];diagram.replaceChildren();
    function column(title,rows){
      const c=el(diagram,'div');
      el(c,'strong',null,title);
      for (const line of rows)el(c,'div','mono',line);
    }
    const ptr=(begin,end)=>i<begin?'—':i>=end?'NULL':i>=5?tr('недействителен','invalid'):'→ 0x1000';
    column(tr('Стек','Stack'),['p  '+ptr(1,6),'q  '+ptr(3,7)]);
    column(tr('Куча','Heap'),!i?['—']:i>=5?[tr('Освобождено','Freed')]:['0x1000   '+(i>=2?'7':'?'),'0x1004   '+(i>=4?'42':'?')]);
  },7,Math.floor(number('step',3,0,7)));
  box.settings=()=>({step:step()});
}
