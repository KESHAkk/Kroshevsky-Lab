import {el,row,tr,select,stepper,number,plot} from './lab.js';
import {themeColors} from './wasm.js';
const cases=[
 ['x³ − x − 2', x=>x**3-x-2, x=>3*x*x-1,1,2],
 ['cos(x) − x', x=>Math.cos(x)-x, x=>-Math.sin(x)-1,0,1],
 ['x² − 2', x=>x*x-2, x=>2*x,1,2]
];
export function trace(index,mode){
  const [,f,df,left,right]=cases[index], frames=[];
  let a=left,b=right;
  for(let i=0;i<60;i++){
    const slope=mode===1?df(b):(f(b)-f(a))/(b-a);
    const x=mode?b-f(b)/slope:(a+b)/2;
    frames.push({a,b,x,slope});
    if(Math.abs(f(x))<1e-8)break;
    if(mode){a=b;b=x;}
    else if(f(a)*f(x)<0)b=x;
    else a=x;
  }
  return frames;
}
export function mount(box){
  const bar=row(box);
  const func=select(bar,'f(x)',cases.map(c=>c[0]),'f');
  const method=select(bar,tr('Метод','Method'),tr(['Деление пополам','Ньютон','Секущие'],['Bisection','Newton','Secant']),'m',1);
  const ctx=plot(box,tr('График функции, ось x и шаг метода','Function, x-axis and current step'));
  const status=el(box,'output','mono'), actions=el(box,'div');
  let repaint;
  function reset(start=0){
    const mode=method.selectedIndex, [,f,,lo,hi]=cases[func.selectedIndex];
    const frames=trace(func.selectedIndex, mode);
    actions.replaceChildren();
    const X=x=>50+610*(x-lo),Y=y=>280-(y-f(lo))*230/(f(hi)-f(lo));
    function paint(i){
      const {a,b,x,slope}=frames[i], c=themeColors(['ink','hue','ink2','line','win'],box);
      ctx.fillStyle=c.win;ctx.fillRect(0,0,720,340);
      function line(x1,y1,x2,y2,color,w=1){
        ctx.strokeStyle=color;ctx.lineWidth=w;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
      }
      for(let j=0;j<=10;j++)line(50+j*61,15,50+j*61,300,c.line);
      line(15,Y(0),700,Y(0),c.ink2,2);
      ctx.fillStyle=c.ink2;ctx.font='19px monospace';
      for (let j=0;j<=5;j++)ctx.fillText((lo+j/5).toFixed(1),32+122*j,324);
      ctx.beginPath();
      for(let j=0;j<=610;j++)ctx.lineTo(50+j,Y(f(lo+j/610)));
      ctx.strokeStyle=c.ink;ctx.lineWidth=3;ctx.stroke();
      ctx.setLineDash([6,5]);
      if(mode)line(X(lo),Y((lo-x)*slope),X(hi),Y((hi-x)*slope),c.hue,3);
      else {for(const z of [a,b])line(X(z),20,X(z),295,c.ink2);line(X(x),20,X(x),295,c.hue,3);}
      ctx.setLineDash([]);
      for(const z of mode===1?[b]:[a,b]){ctx.beginPath();ctx.arc(X(z),Y(f(z)),5,0,Math.PI*2);ctx.fillStyle=c.ink;ctx.fill();}
      ctx.fillStyle=c.hue;ctx.beginPath();ctx.arc(X(x),Y(0),8,0,Math.PI*2);ctx.fill();
      status.textContent=tr('Итерация ','Iteration ')+(i+1)+'  ·  x = '+x.toFixed(9)+'  ·  |f(x)| = '+Math.abs(f(x)).toExponential(3);
    }
    const step=stepper(actions,paint,frames.length-1,start,1);
    repaint=()=>paint(step());
    box.settings=()=>({f:func.value,m:mode,step:step()});
  }
  document.addEventListener('lab:theme',()=>repaint());
  func.onchange=method.onchange=()=>reset();reset(Math.floor(number('step',0,0,60)));
}
