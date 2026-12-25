"use strict";
const btn=document.getElementById("menu-toggle"), side=document.getElementById("sidebar"), shade=document.getElementById("nav-shade");
function closeMenu(){side.classList.remove("open");shade.classList.remove("open");btn.setAttribute("aria-expanded","false");}
btn.addEventListener("click",()=>{const open=side.classList.toggle("open");shade.classList.toggle("open",open);btn.setAttribute("aria-expanded",String(open));});
shade.addEventListener("click",closeMenu);
document.addEventListener("keydown",event=>{if(event.key==="Escape"){closeMenu();results.hidden=true;}});
const search=document.getElementById("search-input"),results=document.getElementById("search-results"),root=document.body.dataset.root;
let indexPromise=null,generation=0;
function getIndex(){if(!indexPromise){indexPromise=fetch(root+"search-index.json",{credentials:"omit"}).then(r=>{if(!r.ok)throw new Error("index");return r.json();});}return indexPromise;}
function safeRelative(value){return typeof value==="string"&&!value.startsWith("/")&&!value.includes(":")&&!value.split("/").includes("..");}
async function runSearch(){const version=++generation,q=search.value.trim().toLowerCase();results.replaceChildren();if(!q){results.hidden=true;return;}results.hidden=false;
try{const entries=await getIndex();if(version!==generation)return;const words=q.split(/\s+/).filter(Boolean);let ranked=entries.filter(e=>words.every(w=>(e.title+" "+e.text).toLowerCase().includes(w))).map(e=>({e,score:words.reduce((n,w)=>n+(e.title.toLowerCase().includes(w)?10:1),0)})).sort((a,b)=>b.score-a.score).slice(0,14);
if(!ranked.length){results.textContent="未找到相关文档。";return;}
for(const {e} of ranked){if(!safeRelative(e.url))continue;const a=document.createElement("a");a.className="search-result";a.href=root+e.url;const title=document.createElement("strong"),desc=document.createElement("small");title.textContent=e.title;const lower=e.text.toLowerCase();const i=lower.indexOf(words[0]);desc.textContent=e.text.slice(Math.max(0,i-24),Math.max(0,i-24)+105)+(e.text.length>105?"…":"");a.append(title,desc);results.append(a);}
}catch(e){if(version===generation)results.textContent="搜索索引暂不可用，请使用目录。";}}
search.addEventListener("input",runSearch);
document.addEventListener("click",e=>{if(!e.target.closest(".search-box"))results.hidden=true;});
