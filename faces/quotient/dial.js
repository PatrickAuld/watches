() => {
  const canvas = document.createElement('canvas'), g = canvas.getContext('2d'), images = {};
  function start(w,h,scale=1) {
    canvas.width=w*scale; canvas.height=h*scale; g.scale(scale,scale);
  }
  function save(id) { images[id] = canvas.toDataURL().split(',')[1]; }
  const paths = [
    'M17 4 C32 4 32 56 17 56 C2 56 2 4 17 4Z',
    'M7 13 L19 5 V57',
    'M6 17 C7 -2 30 1 27 17 Q26 27 6 55 H30',
    'M5 5 H28 L13 26 C34 19 33 56 16 56 Q6 56 4 46',
    'M23 57 V4 H21 L4 40 H31',
    'M29 5 H9 L6 29 C14 19 29 22 29 39 C29 58 9 62 5 46',
    'M26 4 Q5 22 5 39 C5 61 29 63 29 39 C29 19 6 19 5 39',
    'M4 5 H30 L10 57',
    'M17 28 C2 21 4 4 17 4 C30 4 32 21 17 28 C-1 36 3 56 17 56 C31 56 35 36 17 28Z',
    'M8 56 Q29 39 29 21 C29 -1 5 -3 5 21 C5 41 28 41 29 21'
  ];
  paths.forEach((d,i)=>{
    start(34,60,3);
    g.strokeStyle='#FFF6E1';g.lineWidth=3.5;
    g.stroke(new Path2D(d));
    save('numeral_'+i);
  });
  start(13,60,3);
  g.fillStyle='#FFF6E1';g.beginPath();g.arc(6.5,54,2.8,0,Math.PI*2);g.fill();save('point');
  start(36,60,3);
  g.strokeStyle='#F4CE91';g.lineWidth=2.5;
  g.stroke(new Path2D('M8 46 L31 14'));
  for(const [x,y] of [[12,21],[27,39]]){
    g.beginPath();g.ellipse(x,y,4.8,6.8,0,0,2*Math.PI);g.stroke();
  }
  save('percent');
  for(const [id,w,h,left,right] of [['hour_wedge',30,32,'#FFE5AD','#D49A55'],['minute_wedge',14,43,'#FFFFFF','#D5DED9']]){
    start(w,h,3);
    for(const [x,col] of [[0,left],[w,right]]){
      g.fillStyle=col;
      g.beginPath();g.moveTo(x,0);g.lineTo(w/2,h);g.lineTo(w/2,0);g.fill();
    }
    save(id);
  }
  start(450,450);
  for(let i=0;i<12;i++){
    g.save();g.translate(225,225);g.rotate(i*Math.PI/6);
    g.fillStyle='#FFEBD0AA';g.fillRect(-.9,-215,1.8,i%3===0?10:5);
    g.restore();
  }
  save('indices');
  start(450,900);
  const frame=g.createImageData(450,900);
  for(let y=0;y<900;y++)for(let x=0;x<450;x++){
    const u=(x-224.5)/225,v=y-450;
    const wash=v<0?Math.exp(v/49):Math.exp(-v/124);
    const core=Math.exp(-Math.abs(v)/10);
    const beam=Math.exp(-Math.abs(v)/.9);
    const a=(v<0?.23:.87)*wash;
    const i=4*(y*450+x);
    const side=.48+.52*u*u;
    const b=side*(a+.31*core+.46*beam*(.15+.85*u*u));
    frame.data.set([10+154*b,23+75*b,34+26*b,255],i);
  }
  g.putImageData(frame,0,0);save('light');
  start(450,450);
  const rim=g.createRadialGradient(225,225,0,225,225,225);
  for(const [at,color] of [[0,'#01050A66'],[.46,'#01050A55'],[.8,'#01050A00'],[.867,'#01050A00'],[.874,'#030B13E6'],[.97,'#030B13F0'],[1,'#02060AFF']])
    rim.addColorStop(at,color);
  g.fillStyle=rim;g.fillRect(0,0,450,450);
  g.lineWidth=1;g.strokeStyle='#FEDFAA50';
  g.beginPath();g.arc(225,225,195,0,2*Math.PI);g.stroke();
  save('rim');
  start(74,74);
  const halo=g.createRadialGradient(37,37,0,37,37,37);
  for(const [at,color] of [[0,'#FFF6CC'],[.1,'#FFE8AE'],[.16,'#FFBB5D99'],[.37,'#FC963738'],[1,'#FF872400']])
    halo.addColorStop(at,color);
  g.fillStyle=halo;g.fillRect(0,0,74,74);
  g.fillStyle='#FFF8CE';g.beginPath();g.arc(37,37,4.5,0,2*Math.PI);g.fill();
  save('pearl');
  return images;
}
