import {el,row,tr,button,plot,select,number} from './lab.js';
export function mount(box){
  const bar=row(box);
  const limit=select(bar,tr('Итерации','Iterations'),[48,100,250,500],'n',1);
  const ctx=plot(box,tr('Множество Мандельброта','Mandelbrot set'),800,450);
  ctx.canvas.classList.add('zoom');
  const out=el(box,'output','mono');
  let x=number('x',-.55,-5,5),y=number('y',0,-5,5),scale=number('z',1,1,1e11),frame;
  function paint(){
    cancelAnimationFrame(frame);
    const max=Number(limit.selectedOptions[0].text), pixel=3.9/(800*scale);
    out.textContent='×'+scale.toLocaleString()+'   ·   '+x.toFixed(13)+(y<0?' − ':' + ')+Math.abs(y).toFixed(13)+'i';
    let j=0;
    function strip(){
      const h=Math.min(12,450-j),image=ctx.createImageData(800,h);
      for(let k=0;k<800*h;k++){
        const a=x+(k%800-400)*pixel,b=y+(225-j-Math.floor(k/800))*pixel;
        let u=0,v=0,i=0;
        const q=(a-.25)**2+b*b;
        if(q*(q+a-.25)<=b*b/4||(a+1)**2+b*b<1/16)i=max;
        while(u*u+v*v<=4 && i<max){const tmp=u*u-v*v+a;v=2*u*v+b;u=tmp;i++;}
        const t=i===max?0:Math.pow((i+1-Math.log2(Math.log2(Math.hypot(u,v))))/max,.42);
        const p=k*4;
        image.data[p]=8+245*t*t; image.data[p+1]=13+217*t;
        image.data[p+2]=26+220*Math.sin(t*2.5); image.data[p+3]=255;
      }
      ctx.putImageData(image,0,j);j+=h;
      if(j<450)frame=requestAnimationFrame(strip);
    }
    strip();
  }
  ctx.canvas.onclick=e=>{
    const r=ctx.canvas.getBoundingClientRect();
    x+=((e.clientX-r.left)/r.width-.5)*3.9/scale;y-=( (e.clientY-r.top)/r.height-.5)*3.9*450/800/scale;
    x=Math.max(-5,Math.min(5,x));y=Math.max(-5,Math.min(5,y));scale=Math.min(1e11,scale*2);paint();
  };
  button(bar,'−',()=>{scale=Math.max(1,scale/2);paint();});
  button(bar,'+',()=>{scale=Math.min(1e11,scale*2);paint();});
  button(bar,tr('Спираль','Spiral'),()=>{x=-.743643887037151;y=.13182590420533;scale=2048;limit.selectedIndex=3;paint();},true);
  button(bar,tr('Сброс','Reset'),()=>{x=-.55;y=0;scale=1;limit.selectedIndex=1;paint();});
  el(box,'p','demo-msg',tr('Нажми на точку, чтобы приблизить её вдвое.','Click a point to centre it and zoom in twice.'));
  box.settings=()=>({x,y,z:scale,n:limit.value});
  limit.onchange=paint;paint();
}
