#!/usr/bin/env node
// Reproduce the exact source-derived static SVGs and JSON. Node.js standard
// library only. Does not check out, edit, or fetch firmware; read pinned Git blobs.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
const SOURCE_REPO="WaylonWalker/rmk-config-42block";
const SOURCE_COMMIT="cc3cbf5afe8882e3327595b1a185615b19165164";
const defs=[
  {
    "title": "42-key Shortblock / PortaJohn",
    "slug": "42-key",
    "source": "keyboard.toml",
    "blob": "34f594efdbe2c89f9127a80057c42231f961e431",
    "subtitle": "One 4 × 12 matrix across both key fields • 42 switches",
    "overlay": "source/42block.overlay",
    "overlayBlob": "8376a4e015bd78a3668ccc40871fa37ade9bd77a"
  },
  {
    "title": "Wyatt Macro15",
    "slug": "wyatt-macro15",
    "source": "variants/wyatt-macro15.toml",
    "blob": "1724b1e7a12165d24de38c57259b54cbb620f1d5",
    "subtitle": "One 3 × 5 matrix • 15 switches • not the historical calibration shield",
    "overlay": "source/wyatt-macro15.overlay",
    "overlayBlob": "bf51de7369083a536da85207d486e31dbc85c84e"
  },
  {
    "title": "TMK SAM Rev 1",
    "slug": "tmk-sam-rev1",
    "source": "variants/tmk-sam.toml",
    "blob": "a8385ea43fb5dac65e7f3279e29b8b213eae9d34",
    "subtitle": "One sparse 4 × 6 matrix • 21 intended switches • population not physically verified",
    "overlay": "source/tmk-sam.overlay",
    "overlayBlob": "b726c643f8d80f5674d26ce7d715315097af0d5a"
  }
];
const args=process.argv.slice(2);
let repo, check=false, outdir=dirname(fileURLToPath(import.meta.url));
while(args.length) {
  const arg=args.shift();
  if(arg==="--check") check=true;
  else if(arg==="--firmware-repo" && args.length) repo=resolve(args.shift());
  else if(arg==="--output-dir" && args.length) outdir=resolve(args.shift());
  else throw new Error("usage: node generate.mjs --firmware-repo PATH [--check] [--output-dir PATH]");
}
assert(repo,"Provide --firmware-repo PATH (local clone containing the pinned commit).");
function exactBlob(path,expected) {
  const bytes=execFileSync("git",["-C",repo,"show",SOURCE_COMMIT+":"+path]);
  const digest=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
  assert.equal(digest,expected,path+" pinned Git blob");
  return bytes.toString("utf8");
}
function parse(def) {
  const source=exactBlob(def.source,def.blob), overlay=exactBlob(def.overlay,def.overlayBlob);
  const matrix=source.match(/\[matrix\]([^]*?)(?=\n\[)/)?.[1];
  assert(matrix,"missing matrix");
  const pins=k=>Array.from(matrix.match(new RegExp(k+"_pins = \\[(.*?)\\]"))[1].matchAll(/"P(\d)_(\d+)"/g),m=>"P"+m[1]+"."+m[2]);
  const rows=pins("row"),cols=pins("col");
  assert.equal(new Set([...rows,...cols]).size,rows.length+cols.length);
  const o=k=>Array.from(overlay.match(new RegExp(k+"-gpios\\s*=([^;]+);"))[1].matchAll(/&gpio(\d)\s+(\d+)/g),m=>"P"+m[1]+"."+m[2].padStart(2,"0"));
  assert.deepEqual(rows,o("row"));assert.deepEqual(cols,o("col"));
  const row2col=matrix.match(/row2col = (true|false)/)?.[1];
  assert.equal(row2col,"false");
  if(def.slug==="tmk-sam-rev1"){
    assert(overlay.includes('diode-direction = "row2col"')&&overlay.includes("GPIO_ACTIVE_LOW")&&overlay.includes("GPIO_PULL_UP"));
  }else{
    assert(overlay.includes('diode-direction = "col2row"')&&overlay.includes("GPIO_ACTIVE_HIGH")&&overlay.includes("GPIO_PULL_DOWN"));
  }
  const layout=source.match(/\[layout\]([^]*?)map = """([^]*?)"""/);
  assert.equal(Number(layout[1].match(/rows = (\d+)/)[1]),rows.length);
  assert.equal(Number(layout[1].match(/cols = (\d+)/)[1]),cols.length);
  const cells=Array.from(layout[2].matchAll(/\((\d+),(\d+)(?:,[LR](?:,@[\w_]+)?)?\)/g),m=>[Number(m[1]),Number(m[2])]);
  const positions=Array.from(overlay.matchAll(/RC\((\d+),(\d+)\)/g),m=>[Number(m[1]),Number(m[2])]);
  assert.deepEqual(cells,positions);
  assert(cells.length&&new Set(cells.map(x=>x.join(","))).size===cells.length);
  assert(cells.every(([r,c])=>r>=0&&r<rows.length&&c>=0&&c<cols.length));
  return {...def,rows,cols,cells,row2col};
}
const specs=defs.map(parse);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));
const colors=["#B04B29","#00685F","#6D4A91","#9A5100"], pale=["#F9E7DE","#DDF3EB","#EEE5F7","#F8EACF"];
const t=(x,y,s,size=15,fill="#182329",weight=500,anchor="start")=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${weight}" text-anchor="${anchor}">${esc(s)}</text>`;
const rect=(x,y,w,h,fill,stroke="none",rx=0,sw=1)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
const line=(x1,y1,x2,y2,stroke="#20353c",sw=1,dash="")=>`<path d="M ${x1} ${y1} L ${x2} ${y2}" fill="none" stroke="${stroke}" stroke-width="${sw}" ${dash?`stroke-dasharray="${dash}"`:""}/>`;
function build(s){
const W=1440, cell= Math.min(126,Math.floor(1128/s.cols.length)), rows=s.rows.length, cols=s.cols.length, panelH=126+rows*67, tableY=245+panelH*2, height=tableY+280+Math.ceil((rows+cols)/4)*57;
let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${height}" viewBox="0 0 ${W} ${height}" role="img" aria-labelledby="title desc"><title id="title">${esc(s.title)} — RMK matrix wiring</title><desc id="desc">Source-derived schematic showing top and mirrored underside of the same ${s.cells.length} electrical switch positions, row and column GPIO labels, individual wire order and diode orientation. Flip left to right, keeping rear edge up. No physical connector or routing fit claims.</desc><metadata>RMK ${SOURCE_REPO} @ ${SOURCE_COMMIT}; ${esc(s.source)}; blob ${s.blob}; row2col=false</metadata><g font-family="DejaVu Sans, Arial, sans-serif">`;
svg+=rect(0,0,W,height,"#F7F4EB")+rect(0,0,W,150,"#1A292A")+rect(0,0,12,150,"#DF8150")+t(42,35,"TICKLE MY KEYS   /   WORKSHOP ELECTRICAL",17,"#C5D2C8",700)+t(42,88,s.title,43,"#FFF9E9",750)+t(43,125,s.subtitle,20,"#F0C6A4",500);
svg+=t(42,178,"READ THE COORDINATES, NOT THE WIRE SHAPE",18,"#183D3A",750)+t(42,204,"R0 is rear/top. C0 is typing-side left. Colored rows connect cathodes; numbered blue column guides identify switch terminals.",17)+t(42,226,"Coordinates identify electrical positions, not actual case outlines or routing. Dashes are empty positions.",17);
const cells=new Set(s.cells.map(x=>x.join(",")));
function panel(y,mirror){
let out=`<g id="${mirror?"underside":"top"}">`+rect(30,y,1380,panelH-8,"#FFFFFF","#B8B5A9",12,1.4);
out+=t(50,y+30,mirror?"02   UNDERSIDE / SOLDER VIEW":"01   TOP / TYPING VIEW",24,"#1B3B3A",750);
out+=t(50,y+56,mirror?"Flipped LEFT ↔ RIGHT; rear remains up. C numbers reverse visually; R numbers stay the same.":"Rear edge stays at top. Normal typing-side left to right.",17);
const baseX=235, ycol=y+92, gridY=y+112;
out+=t(50,ycol-4,"REAR ↑",15,"#60685C",700);
for(let j=0;j<cols;j++){
const c=mirror?cols-1-j:j, x=baseX+j*cell;
out+=rect(x+4,ycol-22,cell-8,34,"#E2EDF7","#62839C",5,1)+t(x+cell/2,ycol-7,`C${c}`,15,"#143A58",750,"middle")+t(x+cell/2,ycol+7,s.cols[c],12,"#143A58",500,"middle");
out+=line(x+cell/2,ycol+13,x+cell/2,gridY+rows*67-12,"#7097B4",1.8,"4 4");
}
for(let r=0;r<rows;r++){
const cy=gridY+r*67;
out+=rect(50,cy+6,153,54,pale[r],colors[r],6,1.5)+t(62,cy+29,`R${r}`,19,colors[r],750)+t(107,cy+29,s.rows[r],15,"#1C2526",550)+t(62,cy+48,`${s.cells.filter(x=>x[0]===r).length} diode bands`,12,colors[r],650);
const active=s.cells.filter(x=>x[0]===r).map(x=>mirror?cols-1-x[1]:x[1]);if(active.length)out+=line(baseX+Math.min(...active)*cell+cell/2,cy+55,baseX+Math.max(...active)*cell+cell/2,cy+55,colors[r],3);
for(let j=0;j<cols;j++){
const c=mirror?cols-1-j:j,x=baseX+j*cell;
if(cells.has(`${r},${c}`)){
out+=`<g data-r="${r}" data-c="${c}" data-row-gpio="${s.rows[r]}" data-col-gpio="${s.cols[c]}">`+rect(x+6,cy+7,cell-12,48,pale[r],colors[r],6,1.4)+rect(x+6,cy+48,cell-12,7,colors[r],"none",2)+t(x+cell/2,cy+33,`R${r} C${c}`,15,colors[r],740,"middle")+"</g>";
}else{
out+=rect(x+6,cy+7,cell-12,48,"#FBFAF6","#D3D1C9",6,1)+t(x+cell/2,cy+34,"—",20,"#9A9D99",500,"middle");
}
}
}
out+=`</g>`;return out;
}
svg+=panel(245,false)+panel(245+panelH,true);
svg+=rect(30,tableY,1380,163,"#E8F0EC","#95ACA1",12,1.4);
svg+=t(50,tableY+31,"03   ONE SWITCH, ONE DIODE",24,"#1B3B3A",750);
svg+=t(50,tableY+56,"All three RMK targets: forward COL → ROW. For SAM, the old active-low ZMK scanner name is not a physical polarity reversal.",16);
const cy=tableY+104;
svg+=rect(52,cy-20,126,40,"#D9EAF7","#497A9E",5,1.5)+t(115,cy+5,"Cn  COLUMN",15,"#133E59",700,"middle")+line(178,cy,235,cy,"#426F8C",3);
svg+=`<circle cx="238" cy="${cy}" r="5" fill="#1B292C"/><circle cx="315" cy="${cy}" r="5" fill="#1B292C"/>`+line(241,cy-2,309,cy-20,"#1B292C",3)+t(278,cy+26,"SWITCH",13,"#1B292C",700,"middle")+line(315,cy,420,cy,"#1B292C",3);
svg+=rect(420,cy-15,174,30,"#F6D6A5","#A6723D",14,1.6)+rect(563,cy-14,14,28,"#354038","none",2)+line(594,cy,656,cy,"#1B292C",3)+rect(656,cy-20,125,40,"#F9E7DE","#B04B29",5,1.5)+t(718,cy+5,"Rn  ROW",15,"#703722",700,"middle");
svg+=t(424,cy-24,"ANODE (unbanded)",13,"#684722",700)+t(580,cy+35,"CATHODE band → row",13,"#684722",700,"middle")+t(815,cy-9,"POWER OFF • METER DIODE MODE",17,"#183D3A",750)+t(815,cy+16,"Red probe on Cn; black on Rn. Press one key, then reverse probes.",15)+t(815,cy+38,"Open switch and reverse direction must block.",15);
let TY=tableY+189;
svg+=t(42,TY,"04   WIRE ORDER — LABEL BOTH ENDS, CHECK EACH NET BEFORE THE NEXT",22,"#1B3B3A",750);
const entries=[...s.rows.map((p,i)=>({label:`R${i}`,pin:p,num:s.cells.filter(x=>x[0]===i).length,type:"cathodes",color:colors[i],bg:pale[i]})),...s.cols.map((p,i)=>({label:`C${i}`,pin:p,num:s.cells.filter(x=>x[1]===i).length,type:"switches",color:"#315D80",bg:"#E2EDF7"}))];
for(let i=0;i<entries.length;i++){const e=entries[i],x=42+(i%4)*342,y=TY+17+Math.floor(i/4)*57;
svg+=rect(x,y,326,49,"#FFFFFF","#C5C8C0",6,1)+rect(x+5,y+5,35,39,e.bg,e.color,4,1)+t(x+22.5,y+29,i+1,17,e.color,750,"middle")+t(x+51,y+21,`${e.label}   ${e.pin}`,17,e.color,700)+t(x+51,y+39,`${e.num} ${e.type}`,13,"#45534F",550);
}
svg+=t(42,height-36,"SOURCE: RMK "+SOURCE_COMMIT.slice(0,7)+"  /  "+s.source+"  •  GPIO numbers only; verify actual PCB contacts and clone labels.",14,"#52665E",600)+t(42,height-16,"Engineering schematic, not a fit, charge circuit, cable clearance or physical continuity claim. Disconnect USB + battery before soldering.",13,"#52665E",500)+"</g></svg>";
if(s.cols.length<=6){
let x=235+s.cols.length*126+30;
function note(y,mirror){let lines=mirror?["LABEL BOTH ENDS", "Follow the C labels, not visual order.", "Meter each key with power disconnected.", "No shorts between different nets."]:s.slug==="wyatt-macro15"?["8 MATRIX NETS","5 column wires + 3 row wires.","Old Macro15 CAD calibration shield","uses different GPIOs. Do not reuse","its wire endpoints."]:["10 MATRIX NETS","6 column wires + 4 row wires.","R3 C3–5 are the three intended thumbs.","21 positions; verify actual population."];return `<g><rect x="${x}" y="${y+119}" width="${1378-x}" height="145" rx="8" fill="#F0F4EF" stroke="#C6D4C8" stroke-width="1.5"/>`+lines.map((v,i)=>`<text x="${x+17}" y="${y+145+i*25}" font-size="${i===0?19:15}" font-weight="${i===0?750:500}" fill="${i===0?'#17473E':'#344C46'}">${esc(v)}</text>`).join("")+"</g>";}
svg=svg.replace('</g><g id="underside">',note(245,false)+'</g><g id="underside">').replace('</g><rect x="30" y="'+(245+panelH*2)+'"',note(245+panelH,true)+'</g><rect x="30" y="'+(245+panelH*2)+'"');
}
return svg;
}
const data={schema:"tmk-rmk-matrix-reference-v1",source_repository:SOURCE_REPO,source_commit:SOURCE_COMMIT,scope:"Source-derived position map, not physical wiring/fit/pad certification. Top view rear edge up, C0 typing left. Underside is mirror C only. All three collated RMK configurations use row2col=false; physical forward diode current column to row.",boards:specs.map(s=>({id:s.slug,source_path:s.source,source_blob:s.blob,row2col:false,matrix_rows:s.rows.length,matrix_columns:s.cols.length,positions:s.cells.map(([row,col])=>({row,col})),row_gpios:s.rows,column_gpios:s.cols,wire_order:[...s.rows.map((gpio,i)=>({net:"R"+i,gpio,terminal:"diode_cathode",positions:s.cells.filter(x=>x[0]===i).length})),...s.cols.map((gpio,i)=>({net:"C"+i,gpio,terminal:"switch",positions:s.cells.filter(x=>x[1]===i).length}))].map((x,i)=>({step:i+1,...x})),diagram:s.slug+".svg",limitations:s.slug==="wyatt-macro15"?"Historical Macro15 calibration shield used different GPIOs; do not apply its endpoints to Wyatt.":s.slug==="tmk-sam-rev1"?"21 intended positions; physical population unverified; not interchangeable with 18-key design.":"Shortblock and PortaJohn use same one-controller matrix, not Ironhorse reversed transform."}))};
const files=specs.map(s=>[s.slug+".svg",build(s)+"\n"]);
files.push(["matrix-reference.json",JSON.stringify(data,null,2)+"\n"]);
for(const [name,content] of files) {
  const path=join(outdir,name);
  if(check) assert.equal(readFileSync(path,"utf8"),content,name+" must match generated bytes");
  else writeFileSync(path,content,"utf8");
  console.log((check?"PASS ":"WROTE ")+name);
}
