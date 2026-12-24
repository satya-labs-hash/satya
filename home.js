'use strict';

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const wideMotion = matchMedia('(min-width: 800px) and (min-height: 620px) and (prefers-reduced-motion: no-preference)');
const clamp = value => Math.max(0, Math.min(1, value));
function ease(value, start, end) {
  const t = clamp((value - start) / (end - start));
  return t * t * (3 - 2 * t);
}

const masthead = document.querySelector('.masthead');
const homeMenus = [...masthead.querySelectorAll('.home-menu')];
const hoverMenus = matchMedia('(min-width: 601px) and (hover: hover) and (pointer: fine)');
let closeMenuTimer;
let hoveredMenu = null;

function showMenu(active) {
  clearTimeout(closeMenuTimer);
  if (hoveredMenu !== active) hoveredMenu = null;
  homeMenus.forEach(menu => { menu.open = menu === active; });
}
homeMenus.forEach(menu => {
  const trigger = menu.querySelector('summary');
  trigger.addEventListener('click', event => {
    event.preventDefault();
    const openedByHover = hoveredMenu === menu && event.pointerType === 'mouse';
    hoveredMenu = null;
    showMenu(menu.open && !openedByHover ? null : menu);
  });
  trigger.addEventListener('keydown', event => {
    if (event.key !== 'ArrowDown') return;
    event.preventDefault();
    showMenu(menu);
    menu.querySelector('.menu-feature').focus();
  });
  menu.addEventListener('pointerenter', event => {
    if (!hoverMenus.matches || event.pointerType !== 'mouse') return;
    hoveredMenu = menu.open && hoveredMenu !== menu ? null : menu;
    showMenu(menu);
  });
  menu.addEventListener('pointerleave', event => {
    if (!hoverMenus.matches || event.pointerType !== 'mouse') return;
    closeMenuTimer = setTimeout(() => {
      if (!menu.querySelector(':focus-visible')) showMenu(null);
    }, 170);
  });
});
document.addEventListener('click', event => {
  if (!event.target.closest('.home-menu') || event.target.closest('.menu-panel a')) showMenu(null);
});
document.addEventListener('focusin', event => {
  const openMenu = homeMenus.find(menu => menu.open);
  if (openMenu && !openMenu.contains(event.target)) showMenu(null);
});
document.addEventListener('keydown', event => {
  const openMenu = homeMenus.find(menu => menu.open);
  if (event.key !== 'Escape' || !openMenu) return;
  const trigger = openMenu.querySelector('summary');
  const restoreFocus = masthead.contains(document.activeElement);
  showMenu(null);
  if (restoreFocus) trigger.focus({preventScroll:true});
});

const hero = document.querySelector('.hero');
const canvas = document.querySelector('#adjudication-art');
const ctx = canvas.getContext('2d');
const canvasWidth = 660;
const canvasHeight = 482;
const heroDuration = 7950;
const heroStart = performance.now();
let heroFrame = 0;
canvas.width = canvasWidth * 2;
canvas.height = canvasHeight * 2;
if (ctx) ctx.scale(2,2);

const project = ([x,y,z]) => [330+(x-y)*.87,296+(x+y)*.438-z];
function interpolate(a,b,t) {
  return a+(b-a)*t;
}
function path(points,stroke,fill) {
  ctx.beginPath();
  points.forEach((point,index)=>{
    const [x,y]=project(point);
    if(index) ctx.lineTo(x,y);
    else ctx.moveTo(x,y);
  });
  if(fill) {
    ctx.closePath();
    ctx.fillStyle=fill;
    ctx.fill();
  }
  if(stroke) {
    ctx.strokeStyle=stroke;
    ctx.stroke();
  }
}
function rectangle(x,y,w,d,z) {
  return [[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]];
}
function slab(x,y,w,d,z,depth,colors) {
  const top=rectangle(x,y,w,d,z);
  const lower=top.map(([a,b,c])=>[a,b,c-depth]);
  path([top[1],top[2],lower[2],lower[1]],colors[3],colors[1]);
  path([top[2],top[3],lower[3],lower[2]],colors[3],colors[2]);
  path(top,colors[3],colors[0]);
}
function fraction(seed) {
  const n=Math.sin(seed*73.428+41.08)*43758.5453;
  return n-Math.floor(n);
}

const metal=['#f5f5f5','#9a9a9a','#b5b5b5','#303030'];
const cap=['#303030','#141414','#222222','#070707'];
const paper=['#ffffff','#cacaca','#e6e6e6','#606060'];
const socket=['#eeeeee','#9f9f9f','#bcbcbc','#606060'];
const balanceEdge='#606060';

// Canvas and the document illustrations draw the same separable pieces.
const balancePieces=['foot','column','beam','left-pan','right-pan'];
function paintBalance(origin,span,settings,face,wire,only=null) {
  const [cx,cy,cz]=origin;
  const {column=1,beam=1,left=1,right=1,settling=1}=settings;
  const point=(u,v,z)=>[cx+(u+v)*.77,cy+(-u+v)*.77,cz+z];
  function solid(u,v,z,w,d,depth,colors,notch=3) {
    const b=Math.min(notch,w/7,d/7);
    const top=[[u+b,v],[u+w-b,v],[u+w,v+b],[u+w,v+d-b],[u+w-b,v+d],[u+b,v+d],[u,v+d-b],[u,v+b]];
    const high=top.map(([x,y])=>point(x,y,z));
    const low=top.map(([x,y])=>point(x,y,z-depth));
    for(const i of [2,3,4,5,6]) face([high[i],high[i+1],low[i+1],low[i]],colors[3],i<4?colors[1]:colors[2]);
    face(high,colors[3],colors[0]);
  }
  const height=span*1.12;
  const spread=span*.12;
  const dip=Math.sin(settling*Math.PI*2)*(1-settling)**2*12;
  if(!only || only==='foot') {
    solid(-24,-12,8,48,24,8,metal);
    solid(-10,-8,20,20,16,12,cap);
  }
  if((!only || only==='column') && column>0) {
    const section=(height-20)/4;
    for(let i=0;i<4;i++){
      const dock=ease(column,i*.16,i*.16+.46);
      if(!dock) continue;
      const w=14-i*1.3;
      const z=20+section*(i+1)+(1-dock)*(21+i*12);
      solid(-w/2+(i%2?1:-1)*(1-dock)*17,-5,z,w,10,section-1,i%2?socket:metal);
    }
  }
  if((!only || only==='beam') && beam>0) {
    const reaches=[ease(beam,0,.83),ease(beam,.12,1)];
    for(const [index,side] of [-1,1].entries()) {
      const reach=reaches[index];
      if(!reach) continue;
      const start=point(0,0,height+9+17*(1-reach));
      const finish=point(side*span*reach,0,height+9+side*dip*reach);
      wire([start,finish],cap[0],4);
      wire([point(0,0,height+11+17*(1-reach)),point(side*span*reach,0,height+11+side*dip*reach)],metal[2],1);
    }
    solid(-9,-7,height+17+15*(1-beam),18,14,8,cap);
    solid(-4,-4,height+20+15*(1-beam),8,8,3,metal);
  }
  for(const [side,progress,name] of [[-1,left,'left-pan'],[1,right,'right-pan']]){
    if((only && only!==name)||!progress) continue;
    const arm=side*span;
    const level=height+side*dip;
    const pan=level-span*.53-33*(1-progress);
    const u=arm+side*38*(1-progress);
    const v=20*(1-progress);
    const cord=ease(progress,.56,1);
    for(const endpoint of [[u-spread*1.45,v+5],[u+spread*1.45,v+5],[u,v+spread*1.8]]){
      if(!cord) continue;
      const [x,y]=endpoint;
      wire([point(arm,0,level+8),point(interpolate(arm,x,cord),y*cord,interpolate(level+8,pan,cord))],balanceEdge,.9);
    }
    solid(u-spread*1.75,v-spread*1.5,pan,spread*3.5,spread*3.45,5,cap);
    solid(u-6,v-4,pan+6,12,11,6,metal);
  }
}

const moduleStages=[
  {stage:[-113,78,10],scale:.49,target:[0,0,-12],tiles:[232,198],make:drawRuleModule},
  {stage:[-5,-6,21],scale:.56,target:[0,0,21],tiles:[182,158],make:drawEvidenceModule},
  {stage:[105,-83,24],scale:.67,target:[0,0,62],tiles:[146,132],make:drawAdjudicationModule},
];
const moduleFragments=moduleStages.map(({stage,scale,tiles:[w,d]},layer)=>{
  const count=layer===0?7:6;
  return Array.from({length:count*count},(_,i)=>{
    const seed=1+layer*107+i;
    const angle=fraction(seed+23)*Math.PI*2;
    const radius=123+fraction(seed+99)*111;
    return {
      x0:Math.cos(angle)*radius,
      y0:Math.sin(angle)*radius*.78,
      z0:(fraction(seed+34)-.53)*238,
      tx:stage[0]+(-w/2+(i%count)*w/count)*scale,
      ty:stage[1]+(-d/2+Math.floor(i/count)*d/count)*scale,
      tz:stage[2]+fraction(seed+80)*10,
      swing:(fraction(seed+62)-.5)*76,
      delay:layer*128+fraction(seed+33)*375,
      time:770+fraction(seed+48)*365,
      tile:w/count*scale,
      metallic:fraction(seed+7)>.79,
    };
  }).sort((a,b)=>a.tx+a.ty-b.tx-b.ty);
});

function drawRuleModule(x,y,z,elapsed) {
  slab(x-116,y-99,232,198,z,16,paper);
  slab(x-101,y-84,202,168,z+4,4,socket);
  slab(x-94,y-77,188,154,z+7,3,paper);
  for(const row of [-54,-24,6,36,60]) {
    path([[x-80,y+row,z+7],[x-60,y+row,z+7],[x+77,y+row,z+7]],'#858585');
    for(const col of [-73,67]) path(rectangle(x+col,y+row-1,4,3,z+7),'#858585','#aaaaaa');
  }
  const latch=ease(elapsed,1260,1930);
  slab(x-102,y+73+46*(1-latch),204,16,z+11,5,socket);
}
function drawEvidenceModule(x,y,z,elapsed) {
  const step=ease(elapsed,1460,2340);
  const gap=36*(1-step);
  slab(x-92,y-79,184,158,z,14,paper);
  slab(x-22,y-24,45,48,z+7,7,cap);
  slab(x-79-gap,y-65,63,130,z+18,18,socket);
  slab(x+12+gap,y-65,67,130,z+18,18,paper);
  for(const row of [-48,-21,13,39]) {
    path(rectangle(x-66-gap,y+row,39,10,z+18),'#757575','#d2d2d2');
    path(rectangle(x+24+gap,y+row,42,10,z+18),'#a0a0a0','#f5f5f5');
  }
  slab(x-13,y-9,27,20,z+12+21*(1-step),5,metal);
}
function drawAdjudicationModule(x,y,z,elapsed) {
  slab(x-75,y-66,150,132,z,19,cap);
  path(rectangle(x-66,y-57,132,114,z),'#858585');
  slab(x-34,y-28,68,56,z+5,5,socket);
  const assembly={
    column:ease(elapsed,1570,2480),
    beam:ease(elapsed,2320,2990),
    left:ease(elapsed,2840,3490),
    right:ease(elapsed,3190,3870),
    settling:ease(elapsed,7120,7860),
  };
  paintBalance([x,y,z+5],73,assembly,path,(points,color,width)=>{
    ctx.lineWidth=width;
    path(points,color);
    ctx.lineWidth=.9;
  });
}
function drawHero(time) {
  heroFrame=0;
  const elapsed=reduced.matches?heroDuration:Math.min(time-heroStart,heroDuration);
  ctx.clearRect(0,0,canvasWidth,canvasHeight);
  ctx.lineWidth=.85;
  ctx.lineJoin='round';
  ctx.lineCap='round';
  ctx.globalAlpha=.28+.72*ease(elapsed,250,1500);
  for(let point=-165;point<=165;point+=22) {
    path([[point,-142,-32],[point,142,-32]],'#e8e8e8');
    if(Math.abs(point)<=142) path([[-165,point,-32],[165,point,-32]],'#e8e8e8');
  }
  ctx.globalAlpha=1;
  moduleStages.forEach(({stage,scale,target,make},index)=>{
    const solid=ease(elapsed,1130+index*125,1420+index*125);
    if(solid<1) {
      for(const piece of moduleFragments[index]) {
        const {tx,ty,tz,x0,y0,z0,swing,delay,time:travel,tile,metallic}=piece;
        const motion=ease(elapsed,delay,delay+travel);
        const arc=Math.sin(Math.PI*motion);
        const x=interpolate(x0,tx,motion)+swing*arc;
        const y=interpolate(y0,ty,motion)-swing*.35*arc;
        const z=interpolate(z0,tz,motion)+22*arc;
        const width=interpolate(metallic?6.4:2.5,tile-.6,ease(motion,.63,1));
        const tone=motion>.65?(index===2?cap[0]:paper[0]):metallic?'#303030':'#aaaaaa';
        ctx.globalAlpha=(1-solid)*(metallic?.97:.67+.33*motion);
        path(rectangle(x,y,width,width,z),motion>.68?balanceEdge:null,tone);
      }
    }
    if(solid) {
      const docking=[[4780,5490],[5570,6300],[6370,7200]][index];
      const dock=ease(elapsed,docking[0],docking[1]);
      const origin=stage.map((coordinate,axis)=>interpolate(coordinate,target[axis],dock));
      const size=interpolate(scale,1,dock);
      const [px,py]=project(origin);
      ctx.save();
      ctx.globalAlpha=solid;
      ctx.translate(px,py);
      ctx.scale(size,size);
      ctx.translate(-px,-py);
      make(...origin,elapsed);
      ctx.restore();
    }
    ctx.globalAlpha=1;
  });
  const guide=ease(elapsed,6330,7670);
  if(guide) {
    ctx.setLineDash([3,5]);
    ctx.globalAlpha=.5*guide;
    for(const [x,y] of [[-74,-64],[73,64]]) path([[x,y,-27],[x,y,-27+87*guide]],'#858585');
    ctx.setLineDash([]);
  }
  ctx.globalAlpha=1;
  canvas.dataset.phase=elapsed<580?'scattered':elapsed<1570?'modules-assembling':elapsed<2320?'column-assembling':
    elapsed<2840?'beam-attaching':elapsed<3190?'left-pan-attaching':elapsed<3870?'right-pan-attaching':
    elapsed<4780?'modules-paused':elapsed<5570?'rules-stacking':elapsed<6370?'evidence-stacking':
    elapsed<7200?'adjudication-stacking':'scales-complete';
  if(elapsed<heroDuration) heroFrame=requestAnimationFrame(drawHero);
}
function refreshHero() {
  if(!ctx) return;
  cancelAnimationFrame(heroFrame);
  drawHero(performance.now());
}
refreshHero();

const svgns='http://www.w3.org/2000/svg';
const modulePalettes={
  ivory:['#ffffff','#d7d7d7','#eeeeee','#606060','#b5b5b5'],
  stone:['#e7e7e7','#ababab','#cacaca','#606060','#999999'],
  graphite:['#888888','#414141','#606060','#303030','#b5b5b5'],
  ink:['#303030','#171717','#222222','#070707','#727272'],
};
function svgPart(parent,name,attributes={}) {
  const node=document.createElementNS(svgns,name);
  for(const [key,value] of Object.entries(attributes)) node.setAttribute(key,value);
  parent.append(node);
  return node;
}
function moduleProject([x,y,z]) {
  return [310 + (x-y)*.88,245+(x+y)*.42-z];
}
function modulePath(group,points,style,close=false) {
  const d=points.map((p,i)=>{
    const [x,y]=moduleProject(p);
    return (i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1);
  }).join(' ')+(close?'Z':'');
  return svgPart(group,'path',{d,...style});
}
function moduleLine(group,points,stroke,dash) {
  return modulePath(group,points,{fill:'none',stroke,'stroke-width':1,
    ...(dash?{'stroke-dasharray':dash}:{})});
}
function moduleBlock(group,x,y,z,width,depth,height,tone,detail='') {
  const [top,side,front,edge,mark]=modulePalettes[tone];
  const chamfer=Math.min(5,width/6,depth/6);
  const upper=[[x+chamfer,y,z],[x+width-chamfer,y,z],[x+width,y+chamfer,z],
    [x+width,y+depth-chamfer,z],[x+width-chamfer,y+depth,z],[x+chamfer,y+depth,z],
    [x,y+depth-chamfer,z],[x,y+chamfer,z]];
  const lower=upper.map(([a,b,c])=>[a,b,c-height]);
  const face=(points,fill)=>modulePath(group,points,{fill,stroke:edge,'stroke-width':.9,'stroke-linejoin':'round'},true);
  for(const i of [1,2,3,4,5]) face([upper[i],upper[i+1],lower[i+1],lower[i]],i<4?side:front);
  face(upper,top);
  moduleLine(group,[[x+chamfer+4,y+3,z+.4],[x+width-chamfer-3,y+3,z+.4]],top);
  if(detail==='rail') {
    for(const row of [.32,.57,.77]) {
      moduleLine(group,[[x+width*.16,y+depth*row,z+.3],[x+width*.72,y+depth*row,z+.3]],mark);
    }
  } else if(detail==='stud') {
    for(const xpos of [.24,.74]) {
      const [a,b]=moduleProject([x+xpos*width,y+depth*.68,z+.4]);
      svgPart(group,'ellipse',{cx:a,cy:b,rx:2.7,ry:1.4,fill:mark,stroke:edge,'stroke-width':.45});
    }
  } else if(detail==='seam') {
    moduleLine(group,[[x+width*.5,y+3,z+.3],[x+width*.5,y+depth-3,z+.3],[x+width*.5,y+depth,z-height+2]],mark);
    moduleLine(group,[[x+3,y+depth*.5,z+.3],[x+width-3,y+depth*.5,z+.3],[x+width,y+depth*.5,z-height+2]],mark);
  }
}
function moduleDeck(svg) {
  modulePath(svg,[[-128,-96,-18],[120,-96,-18],[132,100,-18],[-116,107,-18]],{fill:'#e6e6e6',opacity:.68},true);
  moduleBlock(svg,-126,-91,-13,250,184,10,'ivory','stud');
}
function newModuleArt(svg) {
  const kind=svg.dataset.module;
  const paper='ivory';
  const contrast='stone';
  const join='#606060';
  const actual='graphite';
  const bodies=[];
  const fit=(group,x,y,z,tone,detail='stud',size=55,height=44)=>{
    moduleBlock(group,x,y,z,size,size,height,tone,detail);
  };
  // Each moving group contains a physical part and travels in the same projection as its destination.
  const part=(build, offset=[0,0,0], start=0, end=1, reveal=false, dock=null)=>{
    const group=svgPart(svg,'g');
    build(group);
    bodies.push({group,offset,start,end,reveal,dock,fragments:null});
    return group;
  };
  const balance=(g,origin,span,piece)=>paintBalance(origin,span,{},
    (points,stroke,fill)=>modulePath(g,points,{fill,stroke,'stroke-width':.85,'stroke-linejoin':'round'},true),
    (points,color,width)=>modulePath(g,points,{fill:'none',stroke:color,'stroke-width':width,'stroke-linecap':'round'}),piece);
  const buildBalance=(origin,span,start,end=1,dock=null)=>{
    const pieces=[
      {offset:[0,0,14],start:0,end:.27},
      {offset:[0,0,47],start:.08,end:.46},
      {offset:[17,-12,58],start:.29,end:.70},
      {offset:[-48,24,-12],start:.57,end:.92},
      {offset:[52,-32,-9],start:.66,end:1},
    ];
    pieces.forEach(({offset,start:from,end:to},index)=>{
      part(g=>balance(g,origin,span,balancePieces[index]),offset,
        interpolate(start,end,from),interpolate(start,end,to),false,dock);
    });
  };
  moduleDeck(svg);
  if(kind==='split') {
    const rail=svgPart(svg,'g');
    moduleLine(rail,[[0,51,-12],[0,10,-12],[-54,-44,-12]],join,'3 4');
    moduleLine(rail,[[0,10,-12],[57,-43,-12]],join,'3 4');
    part(g=>fit(g,-25,33,30,paper,'rail',49,42),[0,37,29],0,.31);
    part(g=>{
      fit(g,-97,-59,41,contrast,'stud',60,53);
      fit(g,-97,-59,58,paper,'rail',60,13);
    },[68,30,31],.19,.68);
    part(g=>{
      fit(g,36,-59,40,actual,'seam',60,52);
      fit(g,36,-59,58,paper,'rail',60,14);
    },[-65,-32,47],.35,.95);
  } else if(kind==='positions') {
    const route=part(g=>{
      moduleLine(g,[[-79,-1,-9],[-30,1,-9],[0,24,-9],[34,1,-9],[83,-2,-9]],join,'3 4');
    },[0,0,0],.31,.66,true);
    route.setAttribute('stroke-linecap','round');
    part(g=>{
      moduleBlock(g,-112,-51,22,95,80,35,paper,'rail');
      moduleBlock(g,-96,-39,58,57,53,36,contrast,'rail');
    },[-22,-19,13],.04,.64);
    part(g=>{
      moduleBlock(g,28,-51,22,82,79,35,paper,'rail');
      moduleBlock(g,55,-28,51,43,37,29,actual,'seam');
    },[32,-18,16],.19,.86);
    part(g=>moduleBlock(g,-14,20,6,35,42,17,actual,'stud'),[0,25,14],.33,.96);
  } else if(kind==='offset') {
    part(g=>{
      moduleBlock(g,-97,-54,9,111,101,20,paper,'stud');
      moduleBlock(g,-81,-38,20,79,69,9,contrast,'rail');
    });
    const lead=part(g=>moduleLine(g,[[-30,1,24],[3,35,20],[52,35,20],[81,9,21]],join,'3 4'),[0,0,0],.29,.83,true);
    lead.setAttribute('stroke-linecap','round');
    part(g=>{
      moduleBlock(g,34,-42,8,82,98,21,contrast,'stud');
      moduleBlock(g,47,-29,24,49,62,13,actual,'rail');
      moduleBlock(g,57,-17,28,28,25,4,paper,'stud');
    },[19,-34,97],.16,.88);
    part(g=>moduleBlock(g,-88,-45,53,94,86,13,paper,'rail'),[-55,20,16],.04,.57);
  } else if(kind==='proof') {
    part(g=>{
      moduleBlock(g,-105,-63,9,121,137,22,contrast,'stud');
      moduleBlock(g,-93,-51,12,98,112,7,paper,'rail');
      moduleBlock(g,-105,-61,29,16,132,23,contrast,'stud');
      moduleBlock(g,-3,-61,29,17,132,23,contrast,'stud');
    });
    part(g=>{
      moduleBlock(g,40,-53,39,68,113,53,paper,'seam');
      moduleBlock(g,51,-32,45,43,64,7,actual,'rail');
    });
    part(g=>{
      moduleBlock(g,-77,-26,28,63,68,19,actual,'rail');
    },[123,-20,61],.10,.92);
    part(g=>moduleLine(g,[[-10,13,25],[27,15,25],[58,0,46]],join,'3 4'),[0,0,0],.45,.96,true);
  } else if(kind==='missing') {
    part(g=>fit(g,-82,-51,44,contrast,'seam',58,54),[-48,9,25],.02,.46);
    part(g=>fit(g,-15,16,44,contrast,'rail',58,54),[18,49,31],.14,.56);
    part(g=>fit(g,52,-51,44,contrast,'stud',58,54),[43,-26,33],.23,.65);
    part(g=>{
      moduleLine(g,[[52,16,-12],[110,16,-12],[110,74,-12],[52,74,-12],[52,16,-12]],join,'4 5');
      moduleLine(g,[[81,45,-12],[81,45,44]],join,'4 5');
    },[0,0,0],.16,.73,true);
    part(g=>moduleBlock(g,-75,-47,89,173,111,14,'ink','rail'),[0,0,78],.49,.97);
  } else if(kind==='rule') {
    part(g=>{
      for(const y of [-50,8]) for(const x of [-80,-22,36]) fit(g,x,y,32,paper,'stud',53,45);
      moduleBlock(g,-85,-57,46,175,121,9,contrast,'rail');
      moduleBlock(g,-67,-42,60,126,90,10,paper,'rail');
    });
    part(g=>{
      moduleBlock(g,30,-36,73,46,61,15,actual,'rail');
      moduleLine(g,[[29,-33,70],[-15,-31,59]],join,'3 4');
    },[-56,8,-7],.08,.85);
  } else if(kind==='review') {
    part(g=>{
      for(const x of [-108,27]) {
        for(const y of [-55,-10]) for(const dx of [0,45]) fit(g,x+dx,y,26,paper,'stud',42,37);
        for(const y of [-55,-10]) for(const dx of [0,45]) {
          if(x===27&&y===-10&&dx===45) continue;
          fit(g,x+dx,y,65,contrast,'stud',42,36);
        }
      }
      moduleLine(g,[[-19,26,44],[15,26,44]],join,'3 4');
    });
    part(g=>fit(g,72,-10,65,actual,'seam',42,36),[20,-16,54],.28,.96);
  } else if(kind==='execution') {
    part(g=>{
      moduleBlock(g,-111,-51,10,209,105,24,paper,'stud');
      moduleBlock(g,-96,-18,28,151,40,18,contrast,'rail');
      moduleBlock(g,55,-32,48,28,65,38,'ink','stud');
    });
    part(g=>moduleBlock(g,-81,-12,49,57,29,20,actual,'seam'),[-58,0,28],.12,.77);
    part(g=>moduleLine(g,[[7,6,29],[28,6,29],[55,6,29]],join,'3 4'),[0,0,0],.47,1,true);
  } else if(kind==='export') {
    part(g=>moduleBlock(g,-96,-45,25,116,102,38,'ink','rail'));
    part(g=>moduleBlock(g,-75,-36,47,108,76,10,contrast,'rail'),[-27,0,19],.02,.58);
    part(g=>moduleBlock(g,34,-36,53,72,76,12,paper,'rail'),[-115,0,5],.13,.89);
    part(g=>moduleBlock(g,52,-22,65,42,43,12,actual,'seam'),[0,0,43],.54,.99);
  } else if(kind==='reason') {
    part(g=>{
      moduleBlock(g,-104,-49,16,76,87,29,paper,'rail');
      moduleBlock(g,40,-49,17,74,87,30,contrast,'stud');
    },[0,-17,12],.04,.68);
    part(g=>moduleBlock(g,-25,15,33,110,68,15,'ink','rail'),[13,2,68],.17,.51);
    buildBalance([22,49,34],59,.30);
  } else {
    const ruleDock={offset:[-87,82,8],start:.61,end:.71};
    const evidenceDock={offset:[92,-80,7],start:.72,end:.83};
    const balanceDock={offset:[25,27,72],start:.84,end:1};
    part(g=>moduleBlock(g,-69,-37,11,140,108,24,paper,'rail'),[0,21,12],0,.22,false,ruleDock);
    part(g=>moduleBlock(g,-69,-37,23,140,108,12,contrast,'rail'),[37,-14,16],.10,.35,false,ruleDock);
    part(g=>moduleBlock(g,-42,-28,31,68,89,9,paper,'rail'),[-52,6,9],.16,.40,false,ruleDock);

    part(g=>moduleBlock(g,-60,-32,49,112,29,18,actual,'stud'),[-34,-25,16],.05,.31,false,evidenceDock);
    part(g=>moduleBlock(g,27,-3,49,25,67,18,actual,'stud'),[39,-5,12],.09,.35,false,evidenceDock);
    part(g=>moduleBlock(g,-60,-3,48,87,67,16,contrast,'seam'),[-25,30,24],.15,.42,false,evidenceDock);
    part(g=>moduleBlock(g,-33,12,53,57,37,6,paper,'stud'),[0,0,46],.28,.46,false,evidenceDock);

    part(g=>moduleBlock(g,-63,-36,66,123,103,12,'ink','rail'),[0,24,25],0,.20,false,balanceDock);
    buildBalance([-4,23,66],51,.08,.49,balanceDock);
  }
  function seedFragments(part,index) {
    if (part.reveal || !part.offset.some(Boolean)) return [];
    const bounds=part.group.getBBox();
    if (!bounds.width || !bounds.height) return [];
    const cloud=svgPart(svg,'g',{'aria-hidden':'true'});
    return Array.from({length:7},(_,i)=>{
      const seed=index*61+i*13;
      const x=bounds.x+bounds.width*(.14+.72*fraction(seed+9));
      const y=bounds.y+bounds.height*(.14+.68*fraction(seed+12));
      const radius=15+fraction(seed+24)*44;
      const angle=fraction(seed+38)*2*Math.PI;
      const width=2.1+fraction(seed+21)*4.6;
      const glyph=svgPart(cloud,'path',{
        d:'M'+x.toFixed(1)+' '+y.toFixed(1)+'l'+width.toFixed(1)+' '+(-width*.5).toFixed(1)+
          ' '+width.toFixed(1)+' '+(width*.5).toFixed(1)+' '+(-width).toFixed(1)+' '+(width*.5).toFixed(1)+'Z',
        fill:i%3===0?'#606060':'#ababab',
      });
      return {glyph,x:Math.cos(angle)*radius,y:Math.sin(angle)*radius};
    });
  }
  let previous=-1;
  const render=value=>{
    const progress=Math.round(value*150)/150;
    if(progress===previous) return;
    previous=progress;
    svg.dataset.assembly=progress.toFixed(3);
    bodies.forEach((part,index)=>{
      const {group,offset,start,end,reveal,dock}=part;
      const motion=ease(progress,start,end);
      const travel=dock?1-ease(progress,dock.start,dock.end):0;
      const [x,y]=moduleProject(offset.map((v,axis)=>v*(1-motion)+(dock?.offset[axis]??0)*travel));
      group.setAttribute('transform','translate('+(x-310).toFixed(2)+' '+(y-245).toFixed(2)+')');
      if(reveal) {
        group.setAttribute('opacity',motion.toFixed(3));
        return;
      }
      if(!offset.some(Boolean)) return;
      if(!part.fragments && motion<1) part.fragments=seedFragments(part,index);
      group.setAttribute('opacity',(.40+.60*ease(motion,.20,.85)).toFixed(3));
      for(const {glyph,x:spreadX,y:spreadY} of part.fragments||[]){
        const scatter=1-ease(motion,.04,.86);
        const dx=(x-310)*.62+spreadX*scatter;
        const dy=(y-245)*.62+spreadY*scatter;
        glyph.setAttribute('transform','translate('+dx.toFixed(2)+' '+dy.toFixed(2)+')');
        glyph.setAttribute('opacity',(.70*scatter).toFixed(3));
      }
    });
  };
  render(1);
  return render;
}

const artwork=new Map([...document.querySelectorAll('.module-art')].map(svg=>[svg,newModuleArt(svg)]));
document.querySelectorAll('.menu-feature').forEach(link => {
  const render = artwork.get(link.querySelector('svg'));
  let animation;
  const settle = () => {
    cancelAnimationFrame(animation);
    render(1);
  };
  const play = () => {
    if (reduced.matches) return;
    cancelAnimationFrame(animation);
    const started = performance.now();
    const advance = time => {
      const progress = clamp((time-started)/620);
      render(progress);
      if (progress < 1) animation = requestAnimationFrame(advance);
    };
    animation = requestAnimationFrame(advance);
  };
  link.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') play(); });
  link.addEventListener('focus', () => { if (link.matches(':focus-visible')) play(); });
  link.addEventListener('pointerleave', settle);
  link.addEventListener('blur', settle);
});
function renderModule(container,progress) {
  const picture=container.querySelector('.module-art');
  artwork.get(picture)?.(progress);
}

const track = document.querySelector('.problem-track');
const projectionTransfer = document.querySelector('.projection-transfer');
const stage = document.querySelector('.problem-stage');
const scenes = [...stage.querySelectorAll('.problem-scene')];
const sceneButtons = scenes.map(scene=>scene.querySelector('button'));
const sceneDescriptions = scenes.map(scene=>scene.querySelector('.scene-copy p'));
const stops = [.12,.48,.89];
const scenePictures=scenes.map(scene=>scene.querySelector('svg'));
const visibleScenes=new Set();
const playedScenes=new Set();
const sceneFrames=new Map();

function resetScene(picture) {
  cancelAnimationFrame(sceneFrames.get(picture));
  sceneFrames.delete(picture);
  artwork.get(picture)(reduced.matches?1:0);
}
function playScene(index) {
  const picture=scenePictures[index];
  resetScene(picture);
  if (reduced.matches) return;
  const started=performance.now();
  const animate=time=>{
    const progress=clamp((time-started)/1450);
    artwork.get(picture)(progress);
    if (progress<1) sceneFrames.set(picture,requestAnimationFrame(animate));
    else sceneFrames.delete(picture);
  };
  sceneFrames.set(picture,requestAnimationFrame(animate));
}
const sceneVisibility=new IntersectionObserver(entries=>{
  for(const {target,intersectionRatio} of entries) {
    if (intersectionRatio>=.72) visibleScenes.add(target);
    else visibleScenes.delete(target);
  }
  queueScroll();
},{threshold:.72});
scenePictures.forEach(picture=>{resetScene(picture);sceneVisibility.observe(picture);});

function sceneTravel() {
  const bounds = track.getBoundingClientRect();
  return {
    start:bounds.top+scrollY-parseFloat(getComputedStyle(stage).top),
    length:Math.max(1,bounds.height-stage.offsetHeight),
  };
}
function jumpToScene(index) {
  if (!wideMotion.matches || (activeScene===index && visibleScenes.has(scenePictures[index]))) { playScene(index); return; }
  const travel=sceneTravel();
  window.scrollTo({top:travel.start+stops[index]*travel.length,behavior:'smooth'});
}
sceneButtons.forEach((button,index)=>{
  button.addEventListener('click',()=>jumpToScene(index));
  button.addEventListener('keydown',event=>{
    if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    event.preventDefault();
    const next=event.key==='Home'?0:event.key==='End'?2:(index+(event.key==='ArrowRight'?1:2))%3;
    sceneButtons[next].focus({preventScroll:true});
    jumpToScene(next);
  });
});

const definition=document.querySelector('.definition-visual');
const definitionArt=definition.querySelector('.module-art');
const stack=document.querySelector('.volume-stack');
const volumes=[...stack.querySelectorAll('.volume')];
const anchors=[...stack.querySelectorAll('.volume-anchor')];
const tabs=volumes.map(volume=>volume.querySelector('.volume-tab'));
const indexLinks=[...document.querySelectorAll('.volume-index a')];
const chapterLinks=[...document.querySelectorAll('.chapter-rail a')];
const chapters=chapterLinks.map(link=>link.hash==='#home-main'?hero:document.querySelector(link.hash));

let activeScene=-1;
let activeVolume=-1;
let chapter=-1;
let prevWide=null;
let frame=0;

function updateScenes() {
  if (prevWide!==wideMotion.matches) {
    playedScenes.clear();
    scenePictures.forEach(resetScene);
    activeScene=-1;
  }
  if (!wideMotion.matches) {
    sceneDescriptions.forEach(description=>description.removeAttribute('aria-hidden'));
    scenePictures.forEach((picture,index)=>{
      if(visibleScenes.has(picture) && !playedScenes.has(picture)) {
        playedScenes.add(picture);
        playScene(index);
      }
    });
    return;
  }
  const travel=sceneTravel();
  const progress=(scrollY-travel.start)/travel.length;
  const position=ease(progress,.19,.42)+ease(progress,.56,.82);
  const focused=Math.round(position);
  if (focused!==activeScene) {
    playedScenes.clear();
    scenes.forEach((scene,index)=>{
      const active=index===focused;
      scene.toggleAttribute('data-active',active);
      sceneDescriptions[index].setAttribute('aria-hidden',String(!active));
    });
    stage.dataset.active=focused;
    activeScene=focused;
  }
  scenes.forEach((scene,index)=>{
    const weight=clamp(1-Math.abs(position-index));
    stage.style.setProperty('--scene-'+index,(1+weight*1.5).toFixed(3)+'fr');
    scene.style.setProperty('--weight',weight.toFixed(3));
    scene.style.setProperty('--detail',ease(weight,.56,.95).toFixed(3));
  });
  const picture=scenePictures[focused];
  if (stage.getBoundingClientRect().top<=innerHeight*.38 && visibleScenes.has(picture) && !playedScenes.has(picture)) {
    playedScenes.add(picture);
    playScene(focused);
  }
}
function updateVolumes(line) {
  let selected=0;
  volumes.forEach((volume,index)=>{
    if (wideMotion.matches) {
      const dock=parseFloat(getComputedStyle(volume).top)-anchors[index].getBoundingClientRect().top;
      renderModule(volume,ease(dock,-64,116));
      if (dock>=-1) selected=index;
    } else {
      renderModule(volume,1);
      if (volume.getBoundingClientRect().top<line) selected=index;
    }
  });
  if (selected!==activeVolume) {
    [tabs,indexLinks].forEach(links=>{
      links[activeVolume]?.removeAttribute('aria-current');
      links[selected].setAttribute('aria-current','location');
    });
    stack.dataset.active=selected;
    activeVolume=selected;
  }
}
function updateScroll() {
  frame=0;
  const line=innerHeight*.54;
  const selected=chapters.reduce((last,entry,index)=>entry.getBoundingClientRect().top<line?index:last,0);
  if(selected!==chapter) {
    chapterLinks[chapter]?.removeAttribute('aria-current');
    chapterLinks[selected].setAttribute('aria-current','location');
    chapter=selected;
  }
  const heroBounds=hero.getBoundingClientRect();
  hero.style.setProperty('--hero-leave',clamp(-heroBounds.top/heroBounds.height).toFixed(3));

  if (!reduced.matches) {
    const transfer=(innerHeight*.85-projectionTransfer.getBoundingClientRect().top)/(innerHeight*.9);
    projectionTransfer.style.setProperty('--transfer',ease(transfer,0,.54).toFixed(3));
    const artworkBounds=definitionArt.getBoundingClientRect();
    const join=(innerHeight*.90-(artworkBounds.top+artworkBounds.height*.62))/(innerHeight*.49);
    renderModule(definition,ease(join,.02,.98));
  } else {
    renderModule(definition,1);
  }
  updateScenes();
  updateVolumes(line);
  prevWide=wideMotion.matches;
}
function queueScroll() {
  if(!frame) frame=requestAnimationFrame(updateScroll);
}
document.documentElement.classList.add('motion-ready');
window.addEventListener('scroll',queueScroll,{passive:true});
window.addEventListener('resize',queueScroll);
wideMotion.addEventListener('change',queueScroll);
reduced.addEventListener('change',()=>{
  refreshHero();
  playedScenes.clear();
  scenePictures.forEach(resetScene);
  queueScroll();
});
updateScroll();

const caseRows=[...document.querySelectorAll('[data-case-row]')];
const caseChoices=[...document.querySelectorAll('[data-case-step]')];
const caseLinks=document.querySelector('.case-links');
const sampleText=[
  '"The Director of the Office of Personnel Management and authorized representatives of the Director may administer oaths to witnesses in matters pending before the Office."',
  'Satya-0.7b identifies the exact legal actors written in the text: both "the Director of the Office of Personnel Management" and "authorized representatives of the Director."',
  'Question: May someone formally authorized by the Director administer oaths? Satya-0.7b confirms the person matches the covered role, answers Permitted, and cites sentence [1] verbatim.',
  'Question: May an assistant to the Director who lacks authorization administer oaths? Earlier model 0.6c wrongly answered Permitted. Satya-0.7b catches the missing authorization, abstains, and attaches zero citations.',
];
sampleText.forEach((content,index)=>{caseRows[index].querySelector('p').textContent=content;});
function selectCaseStep(step) {
  caseChoices.forEach((button,index)=>button.setAttribute('aria-pressed',String(index===step)));
  caseRows.forEach((row,index)=>{
    row.hidden=index>step;
    row.classList.toggle('current',index===(step===4?2:step));
  });
  caseLinks.hidden=step<4;
}
caseChoices.forEach(button=>button.addEventListener('click',()=>selectCaseStep(Number(button.dataset.caseStep))));
selectCaseStep(location.hash==='#trace'?4:0);
window.addEventListener('hashchange',()=>{if(location.hash==='#trace')selectCaseStep(4);});

const scenarioOptions=[
  ['No old skills lost, and zero inference drift.','Across 4,872 historical legal tests, Satya-0.7b keeps every single answer earlier versions got right (4,538/4,872, zero regressions). It also solves 21/21 paired long-subject U.S. Code tests and produces identical answers across 4,832 single and batch runs.','Inspect gate.json on GitHub','https://github.com/satya-labs-hash/satya/blob/main/model-training/runs/satya07b/gate.json'],
  ['Tested on brand-new laws sealed before scoring.','After locking all code and weights with SHA-256 hashes, we opened 118 unseen questions: 54 on new U.S. Code sections (35/54 right; unsupported guesses cut from 7 down to 3) and 64 on multi-sentence factual scenarios (50/64 right; zero regressions).','Browse the blind test tables','https://github.com/satya-labs-hash/satya/tree/main/model-training/runs/satya07b'],
  ['Why Satya-0.7b is still an experimental build.','On the brand-new U.S. Code test, Satya-0.7b still missed 2 everyday word swaps ("worker" for "employee"; "person acting in a fiduciary capacity" for "fiduciary") by being overly cautious and abstaining. Until blind regressions drop to zero, it stays experimental.','Read how to reproduce locally','https://github.com/satya-labs-hash/satya/blob/main/model-training/satya0/%E5%A4%8D%E7%8E%B0-0.7.md'],
];
const scenarioDetail=document.querySelector('.scenario-detail');
const scenarioChoices=[...scenarioDetail.querySelectorAll('[data-scenario]')];
const scenarioPictures=[...document.querySelectorAll('[data-case-art]')];
const scenarioQuestion=document.querySelector('#scenario-question');
const scenarioDescription=document.querySelector('#scenario-description');
const scenarioLink=document.querySelector('#scenario-link');
let currentScenario=0;
let scenarioFrame=0;
function selectScenario(index) {
  const changed=currentScenario!==index;
  currentScenario=index;
  const [question,description,label,href]=scenarioOptions[index];
  scenarioChoices.forEach((button,position)=>button.setAttribute('aria-pressed',String(position===index)));
  scenarioPictures.forEach((picture,position)=>{picture.toggleAttribute('hidden',position!==index);});
  cancelAnimationFrame(scenarioFrame);
  const render=artwork.get(scenarioPictures[index]);
  if (changed && !reduced.matches) {
    const started=performance.now();
    const animate=time=>{
      const progress=clamp((time-started)/760);
      render(progress);
      if(progress<1) scenarioFrame=requestAnimationFrame(animate);
    };
    render(0);
    scenarioFrame=requestAnimationFrame(animate);
  } else {
    render(1);
  }
  scenarioQuestion.textContent=question;
  scenarioDescription.textContent=description;
  scenarioLink.href=href;
  scenarioLink.target=href.startsWith('http')?'_blank':'';
  scenarioLink.rel=href.startsWith('http')?'noopener noreferrer':'';
  scenarioLink.textContent=label+' ↗';
}
scenarioDetail.addEventListener('click',event=>{
  const button=event.target.closest('button');
  if (!button) return;
  selectScenario(button.hasAttribute('data-offset')
    ? (currentScenario+Number(button.dataset.offset)+scenarioOptions.length)%scenarioOptions.length
    : Number(button.dataset.scenario));
});
selectScenario(0);

const motionSwitch=document.querySelector('#motion-switch');
const scenarioMotion=document.querySelector('#scenario-motion');
motionSwitch.addEventListener('click',()=>{
  const paused=scenarioMotion.classList.toggle('paused');
  motionSwitch.textContent=paused?'Resume scrolling':'Pause scrolling';
});
