import {el,row,tr,button,select} from './lab.js';
const docs=tr([
  ['Доставка','Доставка заказа до пункта выдачи занимает два рабочих дня. Курьера можно вызвать в пределах города.'],
  ['Гарантия','Гарантия на датчик действует 12 месяцев с даты покупки. Для ремонта нужен чек.'],
  ['Монтаж','Монтаж датчика выполняет инженер. Перед выездом согласуйте дату и адрес.']
],[
  ['Delivery','Delivery to a pickup point takes two working days. Courier service is available within the city.'],
  ['Warranty','The sensor warranty lasts 12 months from purchase. Repairs require a receipt.'],
  ['Installation','An engineer handles sensor installation. Confirm the date and address before the visit.']
]);
const questions=tr(['Сколько времени занимает доставка заказа?','Какой срок гарантии на датчик?','Кто выполняет монтаж датчика?','Есть ли скидка для студентов?'],['How long does delivery take?','How long is the sensor warranty?','Who handles sensor installation?','Is there a student discount?']);
const tokens=s=>(s.toLowerCase().match(/[а-яёa-z]{4,}/g)||[]).map(x=>x.slice(0,4));
const topics=[['дост','курь','прив','deli','cour','ship'],['гара','ремо','warr','repa'],['монт','уста','inst','fit']];

export function retrieve(question) {
  const words=[...new Set(tokens(question))];
  const corpus=docs.map(([,body])=>tokens(body));
  const avg=corpus.reduce((n,d)=>n+d.length,0)/corpus.length;
  const ranks=docs.map(([title,body],i)=>{
    const terms=corpus[i];
    let score=0;
    for(const word of words){
      const df=corpus.filter(doc=>doc.includes(word)).length;
      const tf=terms.filter(t=>t===word).length;
      const idf=Math.log(1+(corpus.length-df+.5)/(df+.5));
      score+=idf*tf*2.2/(tf+1.2*(.25+.75*terms.length/avg));
    }
    const topic=Number(topics[i].some(key=>words.includes(key)));
    return {title,body,score,topic,rank:0};
  });
  for(const key of ['score','topic']){
    const list=ranks.filter(r=>r[key]>0).sort((a,b)=>b[key]-a[key]);
    list.forEach((r,i)=>r.rank+=1/(61+i));
  }
  return ranks.sort((a,b)=>b.rank-a.rank);
}
export function mount(box){
  el(box,'p','demo-msg',tr('Учебный пример на вымышленных документах. Локальная модель RAG с поиском и извлечением цитаты. Без вызова модели и отправки заявок.','Illustrative documents. Local RAG walkthrough with extractive answers. No model calls or real leads.'));
  const bar=row(box);
  const q=select(bar,tr('Вопрос посетителя','Visitor question'),questions,'q');
  const custom=el(el(box,'label','field',tr('Свой вопрос · только в браузере','Custom question · local only')),'input');
  custom.maxLength=160;
  custom.placeholder=tr('Например, есть ли курьер?','For example, do you have a courier?');
  const steps=el(box,'div','flow'), output=el(box,'div','lab-stack');
  let current=0;
  const labels=tr(['Чат','FastAPI','Поиск','Контекст','Ответ','Заявка'],['Chat','FastAPI','Search','Context','Reply','Lead']);
  const tabs=labels.map((title,i)=>button(steps,title,()=>paint(i)));
  const next=button(box,tr('Следующий этап →','Next step →'),()=>paint((current+1)%tabs.length),true);
  function paint(i){
    current=i;
    tabs.forEach((tab,j)=>tab.setAttribute('aria-pressed',String(i===j)));
    next.textContent=i===5?tr('К началу','Start over'):tr('Следующий этап →','Next step →');
    output.replaceChildren();
    const question=custom.value.trim()||questions[q.selectedIndex];
    const ranks=retrieve(question);
    const best=ranks[0],answer=best.rank?best.body:tr('В базе нет ответа.','No answer in the knowledge base.');
    const lines=tr(['Посетитель задаёт вопрос.','Сервер связывает сообщение с сессией.','BM25 ищет совпадения по первым четырём буквам слов. Второй поиск сверяет тему по словарю. Вместо эмбеддингов здесь три заданные темы. RRF суммирует 1/(60 + место) по двум спискам.','В контекст попадает лучший документ с ненулевой оценкой.','Вместо генерации показана цитата из источника. При нулевой оценке срабатывает отказ.','Пример состояния записи в PostgreSQL после согласия на обратную связь.'],
    ['The visitor asks a question.','The server associates the message with a session.','BM25 matches four-letter prefixes. A three-topic dictionary stands in for embeddings. RRF sums 1/(60 + rank) over both lists.','Only the best nonzero match enters the context.','This demo quotes the document or declines an unsupported question.','Example PostgreSQL record after consent to follow up.']);
    el(output,'p',null,lines[i]);
    const values=[question,'POST /chat\n'+JSON.stringify({session:'demo',text:question}),ranks.map(d=>'BM25 '+d.score.toFixed(2)+'  ·  '+tr('тема ','topic ')+d.topic+'  ·  RRF '+d.rank.toFixed(4)+'\n'+d.title+' — '+d.body).join('\n\n'),best.rank?best.body:'∅',answer,'session: demo\ntopic: '+question+'\nstatus: draft'];
    el(output,'div','readout mono',values[i]);
  }
  q.onchange=()=>{custom.value='';paint(0);};
  custom.oninput=()=>paint(0);
  el(box,'p','demo-msg',tr('Ссылка сохраняет этап и выбранный пример. Текст своего вопроса в неё не входит.','Links save the step and preset. Custom text stays out of the URL.'));
  paint(Math.min(5,Math.max(0,parseInt(new URLSearchParams(location.search).get('step'),10)||0)));
  box.settings=()=>({q:q.value,step:current});
}
