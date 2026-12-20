/* Run in a browser canvas with the supplied export script. */
() => {
  const canvas = document.createElement('canvas'), g = canvas.getContext('2d'), images = {};
  const tau = Math.PI * 2, {sin,cos,pow,exp} = Math;
  let seed = 125;
  function rand() {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function start(size = 450) {
    canvas.width = canvas.height = size;
    g.translate(size/2,size/2);
    g.scale(size/450,size/450);
  }
  function save(id) { images[id] = canvas.toDataURL().split(',')[1]; }
  function dot(x,y,r,color,alpha) {
    g.globalAlpha = alpha;
    g.fillStyle = color;
    g.beginPath(); g.arc(x,y,r,0,tau); g.fill();
  }
  function glow(x,y,r,color,alpha) {
    const grad = g.createRadialGradient(x,y,0,x,y,r);
    grad.addColorStop(0,color); grad.addColorStop(1,color+'00');
    dot(x,y,r,grad,alpha);
  }
  function curve(a,u,noise=0) {
    const w = sin(a*2 + u*3.6 + .55);
    const r = 156 + 23*u + 22*w + 7*sin(a*5+u*4) + noise;
    return [r*cos(a), r*sin(a)*(.78+.22*Math.abs(sin(a))) - 10*cos(a)];
  }
  start();
  g.globalCompositeOperation='lighter';
  for (let j=0; j<96; j++) {
    const u = (j/48-1)*1.14;
    g.beginPath();
    for(let k=0;k<=800;k++){
      const a = tau*k/800;
      g.lineTo(...curve(a,u));
    }
    g.strokeStyle=u>0?'#58BCBD':'#F9AC60';
    g.lineWidth=j%12===0?.85:.48;
    g.globalAlpha=j%12===0?.42:.125;
    g.stroke();
  }
  save('filaments');
  for (let b=0;b<16;b++){
    start(344);
    for(let i=0;i<2**b;i++){
      const a=rand()*tau, u=rand()*2-1;
      const scatter=rand()<.15?48:9;
      let [x,y]=curve(a,u,(rand()+rand()-1)*scatter);
      const radius=Math.hypot(x,y);
      if(radius>202){ const k=(202-0.5*(radius-202))/radius; x*=k; y*=k; }
      const warm = u + .4*sin(3*a) < 0;
      const color = warm ? (rand()<.3?'#FFF5CE':'#FFB264') : (rand()<.3?'#C8FAFF':'#55CACE');
      const v=rand()**5, power=Math.min(1,Math.sqrt(13000/(2**b)));
      if(v>.89)glow(x,y,6,color,.17*power);
      dot(x,y,.5+v*1.1,color,(.44+.56*v)*power);
    }
    save('days_'+(2**b));
  }
  start();
  g.scale(1,.6);
  const shade=g.createRadialGradient(0,0,0,0,0,220);
  for(const [t,a] of [[0,1],[.44,.98],[.61,.93],[.76,.75],[.91,.1],[1,0]])
    shade.addColorStop(t,'rgba(3,10,19,'+a+')');
  dot(0,0,220,shade,1);
  save('umbra');
  start();
  g.translate(0,-115);
  g.globalCompositeOperation='lighter';
  glow(0,0,56,'#FF7013',.34);
  glow(0,0,32,'#FF6C11',.65);
  glow(0,0,17,'#FF8F22',1);
  for(let i=0;i<320;i++){
    g.rotate(rand()*tau);
    g.beginPath();g.moveTo(0,0);g.lineTo(0,10+rand()**4*22);
    g.strokeStyle='#FFAE4B';g.lineWidth=.55;g.globalAlpha=rand()*.45;
    g.stroke();
  }
  for(let i=0;i<2;i++){
    g.beginPath();g.arc(0,0,16+i*6,0,tau);
    g.strokeStyle='#FFE9B0';g.lineWidth=.8;g.globalAlpha=.54-.3*i;g.stroke();
  }
  dot(0,0,8,'#FFF7D1',1);
  save('today');
  start();
  for(let i=0;i<60;i++){
    if(i%5===0) dot(0,-212,2.35,'#FFF3D6',.95);
    else {
      g.globalAlpha=.55;
      g.fillStyle='#FFF6E2';
      g.fillRect(-.65,-216,1.3,5);
    }
    g.rotate(tau/60);
  }
  save('scale');
  for(const [id,w,h,left,right] of [['hour_wedge',36,39,'#FFF1AC','#FF9A39'],['minute_wedge',18,50,'#FFFFFF','#BFE9F5']]){
    canvas.width=w; canvas.height=h;

    for(const [x,col] of [[0,left],[w,right]]){
      g.fillStyle=col;
      g.beginPath();g.moveTo(x,0);g.lineTo(w/2,h);g.lineTo(w/2,0);g.fill();
    }
    save(id);
  }
  start();
  for (const u of [-.52,.55]) {
    g.beginPath();
    for(let k=0;k<=800;k++){
      const [x,y]=curve(tau*k/800,u);
      g.lineTo(x+Math.sign(x)*Math.max(0,181-Math.abs(x))*Math.exp(-((y/85)**4)),y);
    }
    g.strokeStyle=u>0?"#346F77":"#975530";g.lineWidth=1.15;g.stroke();
  }
  dot(0,-115,6,"#FFC06A",1);
  g.beginPath();g.arc(0,-115,13,0,tau);g.strokeStyle="#AE6F3A";g.stroke();
  save("afterglow");
  return images;
}
