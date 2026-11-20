function rng(seed){return ()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};}

function poly(points,color){if(points.some(p=>!p))return;ctx.fillStyle=color;ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();ctx.fill();}

function signArtwork(label,x,y,w,h){
 const image=schoolSignImages[label];
 if(!image)throw new Error('School sign is not loaded: '+label);
 ctx.drawImage(image,x,y,w,h);
}
function save(name,blob){const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);}
function labelText(labels){return labels.map(row=>row.map((n,i)=>i?n.toFixed(6):n).join(' ')).join('\n')+'\n';}
function png(){return new Promise(resolve=>canvas.toBlob(resolve,'image/png'));}
function tarEntry(name,data){const head=new Uint8Array(512),enc=new TextEncoder();function put(at,s){head.set(enc.encode(s),at);}put(0,name);put(100,'0000644\0');put(108,'0000000\0');put(116,'0000000\0');put(124,data.length.toString(8).padStart(11,'0')+'\0');put(136,'00000000000\0');put(148,'        ');put(156,'0');put(257,'ustar\0');put(263,'00');put(148,head.reduce((a,b)=>a+b,0).toString(8).padStart(6,'0')+'\0 ');return [head,data,new Uint8Array((512-data.length%512)%512)];}
