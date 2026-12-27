import {el,row,tr,button,plot,number,random,select} from './lab.js';
const data=[[0,0,0],[1,0,1],[0,1,1],[1,1,0]];
// Violet → charcoal at the decision boundary → mint.
const stops=[[162,128,255],[29,28,43],[61,222,177]];
const palette=Array.from({length:257},(_,i)=>{
  const end=stops[i<128?0:2],t=Math.abs(i-128)/128;
  const rgb=stops[1].map((v,k)=>Math.round(v+(end[k]-v)*t));
  return 'rgb('+rgb.join(',')+')';
});
export function model(seed,rate){
  const rng=random(seed);
  const w=Array.from({length:17},()=>rng()*2-1);
  const h=new Float64Array(4);
  function predict(x,y){
    let z=w[16];
    for(let j=0;j<4;j++){
      h[j]=Math.tanh(w[j]*x+w[4+j]*y+w[8+j]);
      z+=w[12+j]*h[j];
    }
    return 1/(1+Math.exp(-z));
  }
  function train(n){
    const g=new Float64Array(17);
    for(let i=0;i<n;i++){
      g.fill(0);
      for(const [x,y,label] of data){
        const error=predict(x,y)-label;
        for(let j=0;j<4;j++){
          const d=error*w[12+j]*(1-h[j]*h[j]);
          g[j]+=d*x;g[j+4]+=d*y;g[j+8]+=d;g[j+12]+=error*h[j];
        }
        g[16]+=error;
      }
      for(let j=0;j<17;j++)w[j]-=rate*g[j]/4;
    }
  }
  return {train,predict};
}
export function mount(box){
  let seed=Math.floor(number('seed',42,0,1e6)),epoch=0,net;
  const bar=row(box);
  const rate=select(bar,tr('Шаг обучения','Learning rate'),[0.1,0.5,1],'lr',1);
  const ctx=plot(box,tr('Классы XOR и прогноз сети','XOR labels and predictions'),560,400);
  const scale=el(box,'div','xor-scale mono');
  el(scale,'div','xor-gradient').style.backgroundImage='linear-gradient(to right,'+[palette[0],palette[128],palette[256]].join(',')+')';
  for(const label of ['0',tr('0,5','0.5'),'1'])el(scale,'span','',label);
  const out=el(box,'output','mono');
  function train(n){
    const steps=Math.min(n,20000-epoch);
    net.train(steps);epoch+=steps;
    for(let x=0;x<560;x+=2)for(let y=0;y<400;y+=2){
      const z=net.predict((x+1-130)/300,(350-y-1)/300);
      ctx.fillStyle=palette[Math.round(256*z)];
      ctx.fillRect(x,y,2,2);
    }
    let loss=0,correct=0;
    for(const [x,y,label] of data){
      const p=net.predict(x,y),cx=130+x*300,cy=350-y*300;
      loss-=Math.log(Math.max(1e-12,label?p:1-p))/4;
      correct+=Number((p>=.5)===!!label);
      ctx.beginPath();ctx.arc(cx,cy,21,0,2*Math.PI);ctx.fillStyle=palette[label*256];ctx.fill();
      ctx.strokeStyle='#151421';ctx.lineWidth=3;ctx.stroke();
      ctx.font='bold 21px monospace';ctx.textAlign='center';ctx.fillStyle='#151421';ctx.fillText(label,cx,cy+7);
      ctx.fillRect(cx+28,cy-15,66,30);
      ctx.fillStyle='white';ctx.font='18px monospace';ctx.fillText(p.toFixed(3),cx+61,cy+6);
    }
    out.textContent=tr('Эпоха ','Epoch ')+epoch+' / 20000  ·  loss '+loss.toFixed(5)+'  ·  '+correct+'/4';
  }
  function reset(n=0){epoch=0;net=model(seed,Number(rate.selectedOptions[0].text));train(n);}
  for(const n of [1,100,1000])button(bar,'+ '+n,()=>train(n),n===1000);
  button(bar,tr('Сначала','Restart'),()=>reset());
  button(bar,tr('Новые веса','New weights'),()=>{seed=Math.floor(Math.random()*1e6);reset();});
  el(box,'p','demo-msg',tr('В круге — верный класс, рядом — вероятность класса 1 по оценке сети. Фиолетовый ближе к 0, мятный — к 1. На тёмной границе оба класса равновероятны. Смена шага запускает обучение заново.','Circles show the true class. The number beside each is the predicted probability of class 1. Violet is near 0 and mint near 1. On the dark boundary both classes are equally likely. Changing the rate restarts training.'));
  rate.onchange=()=>reset();
  reset(Math.floor(number('epoch',0,0,20000)));
  box.settings=()=>({seed,epoch,lr:rate.value});
}
