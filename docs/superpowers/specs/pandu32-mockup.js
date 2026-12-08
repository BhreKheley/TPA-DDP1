const K='#141414',W='#F8F8F5',WH='#FFFFFF',G='#DCDCD6',B='#1F1F1F',BH='#3C3C3C',Y='#FFD23F',YH='#FFE57D',YD='#E0A106',YDD='#B07A00',U='#1E40AF',R='#DC2626',P='#F7A8B8',PD='#E0748F',D='#7CC8F2',DL='#BFE6FA',SH='#E9D896',BR='#8B4A2B',BRD='#5E2F18';
const N=34;
function ell(cx,cy,rx,ry,rot){return(x,y)=>{let dx=x-cx,dy=y-cy;if(rot){const c=Math.cos(rot),s=Math.sin(rot);const a=dx*c+dy*s,b=-dx*s+dy*c;dx=a;dy=b;}return dx*dx/(rx*rx)+dy*dy/(ry*ry)<=1;};}
function paint(g,test,fill,border,shade){const m=[];for(let y=0;y<N;y++){m.push([]);for(let x=0;x<N;x++)m[y].push(test(x-1,y-1));}const at=(x,y)=>y>=0&&y<N&&x>=0&&x<N&&m[y][x];for(let y=0;y<N;y++)for(let x=0;x<N;x++)if(m[y][x]){const e=border&&(!at(x-1,y)||!at(x+1,y)||!at(x,y-1)||!at(x,y+1));g[y][x]=e?(border===true?K:border):((shade&&shade(x-1,y-1))||fill);}}
function px(g,l,c){l.forEach(([x,y])=>{if(g[y+1]&&x>=-1&&x<N-1)g[y+1][x+1]=c;});}
function get(g,x,y){return g[y+1]&&g[y+1][x+1];}
const Rm=a=>a.map(([x,y])=>[31-x,y]);
const blob=(cx,cy,ry)=>(x,y)=>(y<cy-ry*0.3&&x<cx)?BH:null;
const MOODS={
 lapar:{name:'Lapar',where:'Beranda, menunggu nominal',say:['Laper nih. Uang makanmu hari ini berapa?'],pose:'idle',eyes:'normal',mouth:'drool'},
 semangat:{name:'Semangat',where:'Saat nominal diketik',say:['Rp 15.000? Siap, Pandu cariin!'],pose:'up',eyes:'sparkle',mouth:'grin',prop:'sparkle'},
 menghitung:{name:'Menghitung',where:'Layar muat, sekitar 1,5 detik',say:['Ngitung receh dulu...','Ngintip menu Kansas...','Nyari yang paling kenyang...'],pose:'coin',eyes:'up',mouth:'tongue',prop:'coinflip'},
 kenyang:{name:'Kenyang',where:'Hasil, paket ketemu',say:['Ketemu! Paket ini pas di kantong.'],pose:'belly',eyes:'happy',mouth:'smile',blush:1},
 bangga:{name:'Bangga',where:'Paket hemat, masih ada sisa',say:['Hemat! Masih sisa Rp 3.000 buat jajan.'],pose:'coin',eyes:'wink',mouth:'smirk',prop:'coin',blush:1},
 bingung:{name:'Bingung',where:'Filter terlalu sempit',say:['Hmm, nggak ada menu yang cocok. Coba hapus filter?'],pose:'idle',eyes:'odd',mouth:'wavy',prop:'sweat',mark:'?'},
 sedih:{name:'Sedih',where:'Uang kurang',say:['Yah, masih kurang Rp 2.000. Bawa tumbler aja?'],pose:'idle',eyes:'sad',mouth:'frown'},
 kaget:{name:'Kaget',where:'Nominal besar sekali',say:['Wih, sultan! Semua kantin bisa nih.'],pose:'up',eyes:'big',mouth:'o',mark:'!'},
 menunjuk:{name:'Menunjuk',where:'Peta kantin dan tombol rute',say:['Kantinnya lewat sini. Buka rute di Maps!'],pose:'point',eyes:'right',mouth:'smile'},
 melambai:{name:'Melambai',where:'Halaman Tentang dan Tim',say:['Halo! Kenalan sama tim di balik MakSi.'],pose:'wave',eyes:'happy',mouth:'grin',blush:1},
 ngemil:{name:'Ngemil',where:'Selesai pilih, selamat makan',say:['Selamat makan! Jangan lupa bayar ya.'],pose:'bowl',eyes:'happy',mouth:'chew',prop:'bowl',blush:1},
 pusing:{name:'Pusing',where:'Ada yang rusak di server',say:['Aduh, ada yang error. Coba lagi sebentar ya.'],pose:'idle',eyes:'x',mouth:'wavy',prop:'stars'},
 tidur:{name:'Tidur',where:'Halaman tidak ditemukan',say:['Zzz... halaman ini nggak ada. Balik ke beranda yuk.'],pose:'idle',eyes:'closed',mouth:'tiny',prop:'bubble',mark:'z Z'}
};
function build(mood,t){
 const M=MOODS[mood];const g=Array.from({length:N},()=>Array(N).fill(null));
 paint(g,ell(15.5,31.5,10.5,0.9),SH,false);
 paint(g,ell(11,30,2.8,1.6),B,true,blob(11,30,1.6));paint(g,ell(20,30,2.8,1.6),B,true,blob(20,30,1.6));
 paint(g,(x,y)=>ell(15.5,27,9,8)(x,y)&&y<=29.4,Y,true,(x,y)=>(x>21.5||y>28.5)?YD:(x<10&&y<26?YH:null));
 for(let y=19;y<=30;y++)for(let x=0;x<32;x++){const c=get(g,x,y);if(c===K||c===null)continue;const d=Math.abs(x-15.5);
  if(y<=23&&d<=23.5-y)px(g,[[x,y]],x>15?'#E6E6E1':WH);else if(y<=24&&d<=24.5-y)px(g,[[x,y]],YDD);else if(x===15&&y>=24&&y<=29)px(g,[[x,y]],YD);}
 px(g,[[16,25],[16,28]],K);
 px(g,[[9,26],[10,26],[11,26],[12,26],[9,27],[12,27]],YD);
 paint(g,ell(19.5,25,2.4,2.4),U,true,(x,y)=>x>=20?R:null);
 const armL=(cx,cy,rot)=>paint(g,ell(cx,cy,2.3,3.6,rot),Y,true,(x,y)=>x<cx-0.8?YH:null);
 const armR=(cx,cy,rot)=>paint(g,ell(cx,cy,2.3,3.6,rot),Y,true,()=>YD);
 const paw=(cx,cy)=>paint(g,ell(cx,cy,1.9,1.7),B,true,blob(cx,cy,1.7));
 const cuff=(cx,y)=>{for(let x=Math.round(cx-2);x<=Math.round(cx+2);x++){const c=get(g,x,y);if(c===Y||c===YH||c===YD)px(g,[[x,y]],YDD);}};
 const after=[];
 const idleL=()=>{armL(6.8,24.5,0);cuff(6.8,27);paw(6.8,28.4);};
 const idleR=()=>{armR(24.2,24.5,0);cuff(24.2,27);paw(24.2,28.4);};
 switch(M.pose){
  case 'belly':armL(8,24,0.55);armR(23,24,-0.55);paw(11,26.6);paw(20,26.6);break;
  case 'coin':idleL();armR(25.4,21.5,-0.35);after.push(()=>paw(27,18.2));break;
  case 'up':{const s=(Math.floor(t/3)%2)?0.5:0;armL(6.2,20.5,0.55);armR(24.8,20.5,-0.55);after.push(()=>{paw(4.6,17.6-s);paw(26.4,17.6-s);});break;}
  case 'point':idleL();paint(g,ell(25,23.2,3.6,2.1),Y,true,()=>YD);cuff(27,23);after.push(()=>{paw(29,23.2);px(g,[[31,23]],B);});break;
  case 'wave':{idleL();const r=(Math.floor(t/3)%2)?0.45:0.05;armR(25.3,20,r);after.push(()=>paw(25.3+3.6*Math.tan(r)*0.9,16.6));break;}
  case 'bowl':armL(9,24.5,0.6);armR(22,24.5,-0.6);break;
  default:idleL();idleR();
 }
 paint(g,ell(7.5,5,3.4,3.4),B,true,blob(7.5,5,3.4));paint(g,ell(23.5,5,3.4,3.4),B,true,blob(23.5,5,3.4));
 paint(g,ell(8,5.6,1.5,1.5),'#4A4A4A',false);paint(g,ell(23,5.6,1.5,1.5),'#4A4A4A',false);
 paint(g,ell(15.5,12,10.5,8.3),W,true,(x,y)=>ell(12,7.4,4.5,2)(x,y)?WH:(y>=17?G:null));
 const patch=[[11,9],[12,9],[10,10],[11,10],[12,10],[13,10],[9,11],[10,11],[11,11],[12,11],[13,11],[9,12],[10,12],[11,12],[12,12],[13,12],[9,13],[10,13],[11,13],[12,13],[13,13],[9,14],[10,14],[11,14],[12,14],[10,15],[11,15]];px(g,patch.concat(Rm(patch)),B);
 const blink=(M.eyes==='normal'&&t%28===27);
 const sq=(x0,x1,y0,y1)=>{const a=[];for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)a.push([x,y]);return a;};
 const E=M.eyes;
 if(blink){px(g,[[11,12],[12,12],[19,12],[20,12]],WH);}
 else if(E==='normal'){px(g,sq(11,12,11,12).concat(sq(19,20,11,12)),WH);px(g,[[12,12],[19,12]],K);}
 else if(E==='up'){px(g,sq(11,12,11,12).concat(sq(19,20,11,12)),WH);px(g,[[12,11],[20,11]],K);}
 else if(E==='right'){px(g,sq(11,12,11,12).concat(sq(19,20,11,12)),WH);px(g,[[12,12],[20,12]],K);}
 else if(E==='happy'){const e=[[10,12],[11,11],[12,11],[13,12]];px(g,e.concat(Rm(e)),WH);}
 else if(E==='closed'){const e=[[10,12],[11,13],[12,13],[13,12]];px(g,e.concat(Rm(e)),WH);}
 else if(E==='wink'){px(g,[[10,12],[11,11],[12,11],[13,12]],WH);px(g,sq(19,20,11,12),WH);px(g,[[19,12]],K);}
 else if(E==='big'){px(g,sq(11,13,10,12).concat(sq(18,20,10,12)),WH);px(g,[[12,11],[19,11]],K);}
 else if(E==='sparkle'){px(g,sq(11,13,10,12).concat(sq(18,20,10,12)),WH);px(g,sq(12,13,11,12).concat(sq(18,19,11,12)),K);px(g,[[12,11],[18,11]],WH);}
 else if(E==='sad'){px(g,sq(11,12,11,12).concat(sq(19,20,11,12)),WH);px(g,[[11,12],[12,12],[19,12],[20,12]],K);px(g,[[10,10],[11,10],[20,10],[21,10]],K);if(Math.floor(t/4)%2)px(g,[[10,14],[21,14]],D);px(g,[[10,15],[21,15]],D);}
 else if(E==='x'){const e=[[10,10],[12,10],[11,11],[10,12],[12,12]];px(g,e.concat(Rm(e)),WH);}
 else if(E==='odd'){px(g,sq(11,13,10,12),WH);px(g,[[12,11]],K);px(g,[[19,12]],WH);}
 px(g,[[8,15],[9,15],[22,15],[23,15]],P);if(M.blush)px(g,[[7,15],[8,16],[9,16],[24,15],[23,16],[22,16]],P);
 px(g,[[15,15],[16,15]],K);
 const Mo=M.mouth;
 if(Mo==='drool'){px(g,[[14,17],[15,17],[16,17],[17,17],[14,18],[17,18],[15,19],[16,19]],K);px(g,[[15,18],[16,18]],P);px(g,[[18,18],[18,19],[18,20]].slice(0,1+Math.floor(t/3)%3),D);}
 else if(Mo==='tongue'){px(g,[[14,17],[15,17],[16,17]],K);px(g,[[17,17],[17,18]],P);}
 else if(Mo==='smile'){px(g,[[13,17],[14,18],[15,18],[16,18],[17,18],[18,17]],K);}
 else if(Mo==='grin'){px(g,[[13,17],[18,17],[14,18],[17,18],[15,19],[16,19]],K);px(g,[[14,17],[15,17],[16,17],[17,17],[15,18],[16,18]],P);px(g,[[15,18],[16,18]],PD);}
 else if(Mo==='smirk'){px(g,[[14,18],[15,18],[16,18],[17,17]],K);}
 else if(Mo==='wavy'){px(g,[[13,18],[14,17],[15,18],[16,17],[17,18],[18,17]],K);}
 else if(Mo==='frown'){px(g,[[13,18],[14,17],[15,17],[16,17],[17,17],[18,18]],K);}
 else if(Mo==='o'){px(g,[[15,17],[16,17],[14,18],[17,18],[15,19],[16,19]],K);px(g,[[15,18],[16,18]],PD);}
 else if(Mo==='chew'){if(Math.floor(t/2)%2)px(g,[[14,17],[15,18],[16,18],[17,17]],K);else px(g,[[14,18],[15,18],[16,18],[17,18]],K);}
 else{px(g,[[15,18],[16,18]],K);}
 const pr=M.prop;
 if(pr==='coinflip'||pr==='coin'){const rx=pr==='coin'?2.7:[2.7,1.9,0.9,1.9][Math.floor(t/2)%4];paint(g,ell(28.6,13.8,rx,2.7),Y,true,(x,y)=>(Math.abs(x-28.6)<0.6&&rx>1.5&&Math.abs(y-13.8)<1.6)?YD:(x<28&&y<13&&rx>1.5?YH:null));}
 after.forEach(f=>f());
 if(pr==='coin'&&Math.floor(t/4)%2)px(g,[[30,9],[29,10],[30,10],[31,10],[30,11]],WH);
 if(pr==='sweat'){paint(g,ell(3.6,9.5,1.1,1.6),D,false,(x,y)=>y<9?DL:null);px(g,[[3,7]],D);}
 if(pr==='sparkle'){const on=Math.floor(t/3)%2;const st=(x,y)=>px(g,[[x,y-1],[x-1,y],[x,y],[x+1,y],[x,y+1]],YDD);if(on){st(2,4);st(29,6);}else{st(4,2);st(28,3);}}
 if(pr==='stars'){const a=t*0.5;[0,2.1,4.2].forEach(o=>{const x=Math.round(15.5+9*Math.cos(a+o)),y=Math.round(2.5+1.5*Math.sin(a+o));px(g,[[x,y-1],[x-1,y],[x,y],[x+1,y],[x,y+1]],YDD);});}
 if(pr==='bubble'){const r=[0.6,1,1.5,1][Math.floor(t/4)%4];paint(g,ell(18+r*0.4,16.8,r+0.3,r+0.3),DL,D);}
 if(pr==='bowl'){paint(g,(x,y)=>ell(15.5,24,6,4.4)(x,y)&&y>=24,BR,true,(x,y)=>x>18?BRD:(y<26?'#A8623A':null));paint(g,(x,y)=>ell(15.5,25,4.8,4.4)(x,y)&&y<25,WH,true,(x,y)=>x>17?'#E6E6E1':null);paw(9.6,26.4);paw(21.4,26.4);}
 return g;
}
function draw(cv,g,s,dy){const c=cv.getContext('2d');c.clearRect(0,0,cv.width,cv.height);for(let y=0;y<N;y++)for(let x=0;x<N;x++){const v=g[y][x];if(!v)continue;c.fillStyle=v;c.fillRect(x*s,(y+dy)*s,s,s);}}
