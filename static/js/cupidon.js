/* Le Contrat de Cupidon — expérience publique (JavaScript vanilla) */
(() => {
"use strict";
const $ = s => document.querySelector(s);
const C = JSON.parse(document.getElementById("cupidon-config").textContent);
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches || !C.animations;
const CSRF = document.querySelector('meta[name="csrf-token"]').content;

/* ================== Données ================== */
const ICONS = {
  dinner:"M8 3h8l-1 6a3 3 0 0 1-6 0zM12 12v7M8 21h8",
  cinema:"M4 5h16v14H4zM8 5v14M16 5v14M4 9h4M4 15h4M16 9h4M16 15h4",
  sunset:"M3 17h18M6.5 17a5.5 5.5 0 0 1 11 0M12 5v3M5.6 9.6l1.8 1.8M18.4 9.6l-1.8 1.8M6 20.5h12",
  sunrise:"M3 18h18M7 18a5 5 0 0 1 10 0M12 4v6M9.5 6.5L12 4l2.5 2.5M6 21h12",
  picnic:"M3 10h18l-2 10H5zM7 10l5-6 5 6M9 14v3M15 14v3",
  icecream:"M7.5 10a4.5 4.5 0 0 1 9 0zM7.5 10L12 21l4.5-11",
  coffee:"M4 9h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM16 11h2a2 2 0 0 1 0 4h-2M8 3v3M12 3v3",
  shop:"M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2",
  compass:"M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18zM15.5 8.5l-2 5-5 2 2-5z",
  duo:"M9 19s-6-3.5-6-8a3.2 3.2 0 0 1 6-1.6A3.2 3.2 0 0 1 15 11M15 20s-5-3-5-6.8a2.7 2.7 0 0 1 5-1.3 2.7 2.7 0 0 1 5 1.3c0 3.8-5 6.8-5 6.8z",
  gift:"M4 10h16v11H4zM3 7h18v3H3zM12 7v14M12 7c-2-4-6-3-5 0M12 7c2-4 6-3 5 0",
  quill:"M20 4C11 5 6 11 5 20M20 4c-1 6-5 10-11 11M9 15l-4 5",
  sun:"M12 8a4 4 0 1 0 0 8 4 4 0 1 0 0-8zM12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5",
  moon:"M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z",
  infinity:"M7 9a3 3 0 1 0 0 6c3 0 7-6 10-6a3 3 0 1 1 0 6c-3 0-7-6-10-6z",
  candle:"M9 11h6v10H9zM12 11V9M12 3c1.6 2 1.6 3.6 0 5.2-1.6-1.6-1.6-3.2 0-5.2z",
  glass:"M7 3h10l-1 7a4 4 0 0 1-8 0zM12 14v6M8 21h8M8 7h8",
  music:"M9 18V5l11-2v13M9 18a3 3 0 1 1-3-3 3 3 0 0 1 3 3zM20 16a3 3 0 1 1-3-3 3 3 0 0 1 3 3z",
  leaf:"M5 19C5 9 11 4 20 4c0 9-5 15-15 15zM5 19l8-8",
  view:"M2 20l7-10 4 5 3-3 6 8zM17 4.5a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 1 0 0-3.6z",
  home:"M3 11l9-7 9 7M5 10v10h14V10M10 20v-5h4v5"
};
const OTHER = "other";
const RAINBOW = "conic-gradient(#b3243a,#e7a3b4,#d9c3a0,#3f7a55,#2e5c8a,#6b4a8c,#b3243a)";
const CH = C.questionnaire.chapters;
const Q = C.questionnaire.questions;
const N = Q.length;
const QUIPS = C.messages.length ? C.messages : ["Cupidon prend discrètement des notes…"];
const verdict = v => v<=3 ? "Cupidon envisage une formation de remise à niveau." : v<=6 ? "Le suspect présente un certain potentiel." : v<=8 ? "Le dossier devient intéressant…" : "Cupidon envisage de prendre sa retraite.";
const isChoice = q => ["single","multi","cards"].includes(q.type);
const pad = n => String(n).padStart(2,"0");
$("#art-no").textContent = N + 1;

/* ================== État local (reste sur l'appareil jusqu'au consentement) ================== */
const KEY = C.storageKey;
const fresh = () => ({stage:"envelope", i:0, a:{}, seenCh:[]});
let S = load() || fresh();
if(S.i >= N) S.i = Math.max(0, N-1);
function load(){ try{ return JSON.parse(localStorage.getItem(KEY)); }catch(e){ return null; } }
function save(){ try{ localStorage.setItem(KEY, JSON.stringify(S)); }catch(e){} }
const ans = q => S.a[q.id] || (S.a[q.id] = {opts:[], other:"", otherOn:false, text:"", num:null, skipped:false});
function isAnswered(q){
  const a = S.a[q.id]; if(!a) return false;
  if(isChoice(q)) return (a.opts.length>0 || a.otherOn) && (!a.otherOn || a.other.trim().length>0);
  if(q.type==="scale") return a.num!==null;
  return a.text.trim().length>0;
}

/* ================== Réseau (avec nouvelles tentatives) ================== */
function toast(msg, ms=4200){ const t=$("#toast"); t.textContent=msg; t.classList.add("show"); clearTimeout(toast.t); toast.t=setTimeout(()=>t.classList.remove("show"), ms); }
async function post(url, body, tries=3){
  for(let k=0;k<tries;k++){
    try{
      const r = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json","X-CSRFToken":CSRF}, credentials:"same-origin", body:JSON.stringify(body)});
      const data = await r.json().catch(() => ({}));
      if(r.ok) return data;
      if(r.status>=400 && r.status<500) throw Object.assign(new Error(data.error || "Requête refusée."), {fatal:true});
    }catch(e){ if(e.fatal) throw e; }
    if(k<tries-1){ toast("Connexion instable… nouvel essai."); await new Promise(res => setTimeout(res, 1200*(k+1))); }
  }
  throw new Error("La connexion semble interrompue. Vos réponses sont conservées sur ce téléphone : réessayez dans un instant.");
}
const ping = (event) => post(C.endpoints.progress, {event, question: Q[S.i] ? Q[S.i].id : null}, 1).catch(()=>{});

/* ================== Écrans ================== */
const screens = ["envelope","letter","quiz","recap","final","yes","no","bye"];
const LIGHT = new Set(["letter","quiz","recap","bye"]);
function show(name){
  screens.forEach(n => $("#screen-"+n).classList.toggle("active", n===name));
  document.body.classList.toggle("light", LIGHT.has(name));
  document.body.dataset.screen = name;
  $("#cupid").classList.toggle("hidden", !["quiz","recap","final"].includes(name));
  if(!["yes","no"].includes(name)){ S.stage = name; save(); }
  window.scrollTo({top:0,behavior:"instant"});
  if(name==="letter") revealIn("#screen-letter");
  if(name==="final") revealIn("#screen-final");
  Particles.mode(LIGHT.has(name) ? "light" : "dark");
}
function revealIn(sel){
  const els = document.querySelectorAll(sel+" .reveal, "+sel+" .ink");
  els.forEach(e => e.classList.remove("in"));
  els.forEach((e,k) => setTimeout(() => e.classList.add("in"), reduce ? 0 : 250 + k*380));
}

/* ================== Bulle de Cupidon ================== */
let bubbleT, quipN = 0;
function say(msg, ms=3400){
  const b = $("#bubble"); b.textContent = msg; b.classList.add("show");
  clearTimeout(bubbleT); bubbleT = setTimeout(() => b.classList.remove("show"), ms);
}
$("#cupid").addEventListener("click", () => say(QUIPS[Math.floor(Math.random()*QUIPS.length)]));

/* ================== Enveloppe & lettre ================== */
$("#open-seal").addEventListener("click", () => {
  $("#envelope").classList.add("open"); ping("opened");
  setTimeout(() => { refreshLetter(); show("letter"); }, reduce ? 150 : 1900);
});
function refreshLetter(){
  const started = Object.keys(S.a).length>0;
  $("#btn-start").textContent = started ? `Reprendre mon dossier · Clause ${pad(S.i+1)}` : "Ouvrir mon dossier confidentiel";
  $("#btn-restart").hidden = !started;
}
$("#btn-start").addEventListener("click", () => { show("quiz"); renderQ(1); ping("started"); });
$("#btn-restart").addEventListener("click", () => { S = fresh(); save(); show("quiz"); renderQ(1); });
$("#btn-back-letter").addEventListener("click", () => { refreshLetter(); show("letter"); });
$("#btn-quit").addEventListener("click", () => ask({
  title:"Quitter l’expérience ?", text:"Rien ne sera transmis. Vos réponses restent sur ce téléphone si vous souhaitez revenir plus tard.",
  ok:"Quitter", onOk: () => show("bye")
}));

/* ================== Questionnaire ================== */
const dots = $("#dots");
for(let k=1;k<N;k++){ if(Q[k].chapter!==Q[k-1].chapter){ const d=document.createElement("i"); d.style.left=(k/N*100)+"%"; dots.appendChild(d);} }
function progress(){
  const p = S.i/N*100;
  $("#p-fill").style.width = p+"%"; $("#p-heart").style.left = p+"%";
  $("#q-count").textContent = `Clause ${pad(S.i+1)} / ${N}`;
}
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const icon = k => ICONS[k] ? `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[k]}"/></svg>` : "";
const chevron = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d<0?"M15 5l-7 7 7 7":"M9 5l7 7-7 7"}"/></svg>`;

function optionList(q){
  const list = q.options.map(o => ({id:o.id, label:o.label, icon:o.icon}));
  if(q.allowOther){
    const sw = list.some(o => (o.icon||"").startsWith("#"));
    list.push({id:OTHER, label:"Autre", icon: sw ? "rainbow" : (q.type==="cards" ? "quill" : "")});
  }
  return list;
}
function deco(o){
  if(!o.icon) return "";
  if(o.icon==="rainbow") return `<span class="swatch" style="background:${RAINBOW}"></span>`;
  if(/^#[0-9a-fA-F]{3,8}$/.test(o.icon)) return `<span class="swatch" style="background:${o.icon}"></span>`;
  return icon(o.icon);
}

function renderQ(dir=1){
  if(!N){ return openRecap(); }
  const q = Q[S.i];
  progress();
  if(dir>0 && !S.seenCh.includes(q.chapter)) return renderChapter(q.chapter);
  const a = ans(q), ch = CH[q.chapter];
  let body = "";
  if(isChoice(q)){
    const single = q.type==="single";
    const cls = q.type==="cards" ? "cards" : (q.options.some(o => o.label.length>26) ? "wide" : "");
    body = `<div class="options ${cls}" role="${single?"radiogroup":"group"}" aria-labelledby="qt">` +
      optionList(q).map(o => {
        const sel = o.id===OTHER ? a.otherOn : a.opts.includes(o.id);
        const state = single ? `role="radio" aria-checked="${sel}"` : `aria-pressed="${sel}"`;
        return `<button type="button" class="opt" ${state} data-id="${o.id}">${deco(o)}<span>${esc(o.label)}</span></button>`;
      }).join("") +
      (q.allowOther ? `<div class="other-field ${a.otherOn?"show":""}"><label class="sr-only" for="other">Précisez</label><input class="field" id="other" maxlength="300" placeholder="Précisez, le bureau est tout ouïe…" value="${esc(a.other)}"></div>` : "") + `</div>`;
  } else if(q.type==="short"){
    body = `<label class="sr-only" for="txt">${esc(q.title)}</label><input class="field" id="txt" maxlength="${q.maxLength}" placeholder="${esc(q.placeholder)}" value="${esc(a.text)}"><div class="char"><span id="cc">${a.text.length}</span>/${q.maxLength}</div>`;
  } else if(q.type==="long"){
    body = `<label class="sr-only" for="txt">${esc(q.title)}</label><textarea class="field" id="txt" maxlength="${q.maxLength}" placeholder="${esc(q.placeholder)}">${esc(a.text)}</textarea><div class="char"><span id="cc">${a.text.length}</span>/${q.maxLength}</div>`;
  } else if(q.type==="scale"){
    const v = a.num===null ? 5 : a.num;
    body = `<div class="scale-wrap"><div class="scale-num" id="sn">${a.num===null?"–":v}<small>/10</small></div>
      <label class="sr-only" for="rg">Note de 0 à 10</label><input type="range" id="rg" min="0" max="10" step="1" value="${v}">
      <div class="scale-legend"><span>Débutant</span><span>Légende vivante</span></div>
      <p class="verdict" id="vd" aria-live="polite">${a.num===null?"Faites glisser le curseur, Cupidon retient son souffle.":verdict(v)}</p></div>`;
  }
  const typeLabel = {multi:"Plusieurs réponses possibles",cards:"Plusieurs cartes possibles",single:"Une seule réponse",short:"Réponse libre",long:"Réponse libre",scale:"Note de 0 à 10"}[q.type];
  $("#q-host").innerHTML = `<article class="clause paper q-anim ${dir<0?"back":""}" aria-labelledby="qt">
    <svg class="corner tl" aria-hidden="true"><use href="#corner"/></svg><svg class="corner tr" aria-hidden="true"><use href="#corner"/></svg>
    <div class="clause-head"><span class="clause-no">Clause ${pad(S.i+1)}</span><span class="clause-ch">Chap. ${esc(ch.numeral)} — ${esc(ch.title)}</span></div>
    <h2 id="qt">${esc(q.title)}</h2>
    ${q.intro ? `<p class="intro">${esc(q.intro)}</p>` : ""}
    <div class="meta"><span>${typeLabel}</span>${q.required?"":"<span>Facultative</span>"}</div>
    ${body}
    <nav class="quiz-nav" aria-label="Navigation du questionnaire">
      <button type="button" class="icon-btn" id="prev" aria-label="Question précédente" ${S.i===0?"disabled":""}>${chevron(-1)}</button>
      <div class="mid"><button type="button" class="btn-link" id="skip">Passer</button></div>
      <button type="button" class="btn btn-primary" id="next">${S.i===N-1?"Terminer":"Continuer"}</button>
    </nav></article>`;
  bindQ(q, a);
  const h = $("#qt"); h.setAttribute("tabindex","-1"); if(dir!==0) h.focus({preventScroll:true});
}

function bindQ(q, a){
  const next = $("#next");
  const upd = () => { next.disabled = !isAnswered(q); save(); };
  if(isChoice(q)){
    document.querySelectorAll(".opt").forEach(b => b.addEventListener("click", () => {
      const raw = b.dataset.id, id = raw===OTHER ? OTHER : +raw;
      if(q.type==="single"){
        a.opts = id===OTHER ? [] : [id]; a.otherOn = id===OTHER; if(id!==OTHER) a.other = "";
        document.querySelectorAll(".opt").forEach(x => x.setAttribute("aria-checked", x===b));
      } else if(id===OTHER){
        a.otherOn = !a.otherOn; b.setAttribute("aria-pressed", a.otherOn);
      } else {
        const on = !a.opts.includes(id);
        a.opts = on ? [...a.opts, id] : a.opts.filter(x => x!==id);
        b.setAttribute("aria-pressed", on);
      }
      a.skipped = false;
      b.classList.remove("pop"); void b.offsetWidth; b.classList.add("pop");
      const of = document.querySelector(".other-field");
      if(of){ of.classList.toggle("show", a.otherOn); if(id===OTHER && a.otherOn) setTimeout(()=>$("#other").focus(),60); }
      upd();
    }));
    const o = $("#other"); if(o) o.addEventListener("input", () => { a.other = o.value; upd(); });
  } else if(q.type==="short"||q.type==="long"){
    const t = $("#txt");
    t.addEventListener("input", () => { a.text = t.value; a.skipped=false; $("#cc").textContent = t.value.length; upd(); });
    if(q.type==="short") t.addEventListener("keydown", e => { if(e.key==="Enter" && isAnswered(q)){ e.preventDefault(); go(1); } });
  } else if(q.type==="scale"){
    const r = $("#rg"), sn = $("#sn"), vd = $("#vd"); let last = null;
    r.addEventListener("input", () => {
      const v = +r.value; a.num = v; a.skipped=false;
      sn.innerHTML = v+"<small>/10</small>"; sn.classList.remove("bump"); void sn.offsetWidth; sn.classList.add("bump");
      vd.textContent = verdict(v);
      const band = v<=3?0:v<=6?1:v<=8?2:3; if(band!==last){ last=band; say(verdict(v), 2600); }
      upd();
    });
  }
  $("#prev").addEventListener("click", () => go(-1));
  $("#skip").addEventListener("click", () => {
    a.skipped = true; a.opts=[]; a.other=""; a.otherOn=false; a.text=""; a.num=null; save(); go(1, true);
  });
  next.addEventListener("click", () => go(1));
  upd();
}

function go(dir, skipped=false){
  if(dir>0 && !skipped && isAnswered(Q[S.i])){
    quipN++; if(quipN%2===1 && Q[S.i].type!=="scale") say(QUIPS[(quipN>>1)%QUIPS.length]);
  }
  if(dir>0 && S.i===N-1) return openRecap();
  S.i = Math.max(0, Math.min(N-1, S.i+dir)); save();
  if(dir>0 && S.i%5===0) ping("started");
  renderQ(dir);
  window.scrollTo({top:0,behavior:reduce?"instant":"smooth"});
}

function renderChapter(c){
  const ch = CH[c], last = c===CH.length-1;
  $("#q-host").innerHTML = `<section class="chapter-card" aria-labelledby="cht">
    <div class="label">Chapitre</div><div class="roman" aria-hidden="true">${esc(ch.numeral)}</div>
    <h2 id="cht">${esc(ch.title)}</h2>${ch.description?`<p>${esc(ch.description)}</p>`:""}
    <button type="button" class="btn btn-primary" id="ch-go">${last && /kane/i.test(ch.title)?"Ouvrir le dossier Kane":"Commencer le chapitre"}</button></section>`;
  $("#ch-go").focus({preventScroll:true});
  $("#ch-go").addEventListener("click", () => { S.seenCh.push(c); save(); renderQ(1); });
  if(last && CH.length>1) say("Ah… nous y voilà.", 2600);
}

/* ================== Récapitulatif & consentement ================== */
function openRecap(){
  let n=0, sk=0; const per = CH.map(()=>({a:0,t:0}));
  Q.forEach(q => { per[q.chapter].t++; if(isAnswered(q)){n++;per[q.chapter].a++;} else sk++; });
  $("#st-ans").textContent = n; $("#st-skip").textContent = sk; $("#st-pct").textContent = (N?Math.round(n/N*100):0)+"%";
  $("#ch-list").innerHTML = CH.map((c,k)=>`<li><span>${esc(c.numeral)}. ${esc(c.title)}</span><span>${per[k].a} / ${per[k].t}</span></li>`).join("");
  $("#consent").checked = false; $("#btn-send").disabled = true;
  show("recap"); say("L’enquête avance remarquablement bien.");
}
$("#consent").addEventListener("change", e => $("#btn-send").disabled = !e.target.checked);

function payload(){
  return Q.map(q => {
    const a = S.a[q.id];
    if(!a || !isAnswered(q)) return {question:q.id, skipped:true};
    if(isChoice(q)) return {question:q.id, options:a.opts, other:a.otherOn ? a.other.trim() : ""};
    if(q.type==="scale") return {question:q.id, number:a.num};
    return {question:q.id, text:a.text.trim()};
  });
}
async function submit(consent, btn){
  btn.classList.add("loading");
  try{
    await post(C.endpoints.submit, consent ? {consent:true, answers:payload()} : {consent:false});
    C.submitted = true;
    if(consent) say("Dossier transmis sous scellé.");
    show("final");
  }catch(e){ toast(e.message, 6000); }
  finally{ btn.classList.remove("loading"); }
}
$("#btn-send").addEventListener("click", e => { if($("#consent").checked) submit(true, e.currentTarget); });
$("#btn-nosend").addEventListener("click", e => submit(false, e.currentTarget));
$("#btn-review").addEventListener("click", () => { S.i = 0; show("quiz"); renderQ(-1); });

/* ================== Dialogue de confirmation ================== */
const dlg = $("#dlg");
function ask({title, text, ok, onOk}){
  $("#dlg-title").textContent = title; $("#dlg-text").textContent = text; $("#dlg-ok").textContent = ok;
  $("#dlg-ok").onclick = () => { dlg.close(); onOk(); };
  if(dlg.showModal) dlg.showModal(); else if(confirm(title)) onOk();
}
$("#dlg-cancel").addEventListener("click", () => dlg.close());

/* ================== Article final ================== */
let dodged = false, swallow = false;
const btnNo = $("#btn-no");
function dodge(e){
  if(dodged) return;
  e.preventDefault(); dodged = true; swallow = e.type==="pointerdown";
  say("Même ce bouton semble hésiter !", 3600);
  if(reduce) return;
  const z = $("#zone").getBoundingClientRect(), b = btnNo.getBoundingClientRect();
  const minX = z.left-b.left+8, maxX = z.right-b.right-8, minY = z.top-b.top+8, maxY = z.bottom-b.bottom-8;
  const rnd = (lo,hi) => lo + Math.random()*(hi-lo);
  const pts = [[rnd(minX,maxX), rnd(minY,maxY)*.6],[rnd(minX,maxX), rnd(minY,maxY)],[rnd(minX,maxX)*.5, rnd(minY,maxY)*.4]];
  btnNo.animate([
    {transform:"translate(0,0) rotate(0)"},
    {transform:`translate(${pts[0][0]}px,${pts[0][1]}px) rotate(-6deg)`, offset:.3},
    {transform:`translate(${pts[1][0]}px,${pts[1][1]}px) rotate(5deg)`, offset:.62},
    {transform:`translate(${pts[2][0]}px,${pts[2][1]}px) rotate(-2deg)`, offset:.85},
    {transform:"translate(0,0) rotate(0)"}
  ], {duration:1400, easing:"cubic-bezier(.3,.7,.3,1)"});
}
btnNo.addEventListener("pointerdown", dodge);
btnNo.addEventListener("click", e => { if(swallow){ swallow=false; return; } if(!dodged){ dodge(e); return; } confirmDecision("no"); });
$("#btn-yes").addEventListener("click", () => confirmDecision("yes"));

function confirmDecision(d){
  ask({
    title: d==="yes" ? "Confirmer votre « Oui » ?" : "Confirmer votre réponse ?",
    text: d==="yes" ? "Cupidon s’apprête à apposer son cachet officiel." : "Votre choix sera respecté, sans la moindre question.",
    ok: d==="yes" ? "Oui, je confirme" : "Je confirme",
    onOk: async () => {
      const btn = d==="yes" ? $("#btn-yes") : btnNo; btn.classList.add("loading");
      try{
        C.decision = await post(C.endpoints.decision, {decision:d});
        d==="yes" ? accept() : show("no");
      }catch(e){ toast(e.message, 6000); }
      finally{ btn.classList.remove("loading"); }
    }
  });
}

/* ================== Acceptation & certificat ================== */
function accept(){
  $("#cert-no").textContent = C.decision.certificate_number; $("#cert-date").textContent = C.decision.date;
  show("yes");
  const seal = $("#cert-seal"); seal.classList.remove("stamp"); void seal.getBoundingClientRect(); seal.classList.add("stamp");
  if(!reduce) Confetti.burst();
}
$("#btn-print").addEventListener("click", () => window.print());
$("#btn-png").addEventListener("click", async () => {
  try{ await document.fonts.ready; }catch(e){}
  const W = 1600, H = 1130, cv = document.createElement("canvas"); cv.width=W; cv.height=H;
  const x = cv.getContext("2d");
  const g = x.createLinearGradient(0,0,0,H); g.addColorStop(0,"#fffaf1"); g.addColorStop(1,"#f5e6cc"); x.fillStyle=g; x.fillRect(0,0,W,H);
  x.strokeStyle="#B89A60"; x.lineWidth=4; x.strokeRect(30,30,W-60,H-60); x.lineWidth=1.5; x.strokeRect(48,48,W-96,H-96);
  x.setLineDash([6,6]); x.strokeStyle="rgba(120,31,56,.3)"; x.strokeRect(66,66,W-132,H-132); x.setLineDash([]);
  x.textAlign="center"; x.fillStyle="#781F38";
  x.font='600 22px "Cormorant Garamond",Georgia,serif'; x.fillText("B U R E A U   D E S   A F F A I R E S   S E N T I M E N T A L E S   D E   C U P I D O N", W/2, 150);
  x.font='700 66px "Cormorant Garamond",Georgia,serif'; x.fillText("Certificat officiel du Contrat de Cupidon", W/2, 240);
  x.fillStyle="#B89A60"; x.fillRect(W/2-180,272,130,1.5); x.fillRect(W/2+50,272,130,1.5); x.beginPath(); x.arc(W/2,273,6,0,Math.PI*2); x.fill();
  const wrap = (t, y, font, color, lh) => { x.font=font; x.fillStyle=color; let line=""; for(const word of t.split(/\s+/)){ const test=line?line+" "+word:word; if(x.measureText(test).width>1100){ x.fillText(line,W/2,y); y+=lh; line=word; } else line=test; } x.fillText(line,W/2,y); return y+lh; };
  let y = 350;
  const paras = [...document.querySelectorAll("#cert-text p")];
  paras.forEach((p,k) => { const it = k===paras.length-1; y = wrap(p.textContent.trim(), y + (k?14:0), `${it?"italic ":""}400 ${it?28:30}px "Lora",Georgia,serif`, it?"#5b4a4a":"#292121", 44); });
  x.font='400 20px "Lora",Georgia,serif'; x.fillStyle="#5b4a4a"; x.fillText("Certificat n°", W/2-220, y+30); x.fillText("Fait à Bamako, le", W/2+220, y+30);
  x.font='600 30px "Cormorant Garamond",Georgia,serif'; x.fillStyle="#292121"; x.fillText(C.decision.certificate_number, W/2-220, y+70); x.fillText(C.decision.date, W/2+220, y+70);
  const sy = H-170;
  x.font='64px "Pinyon Script",cursive'; x.fillStyle="#781F38"; x.fillText(C.sender, 380, sy); x.fillText(C.recipient, W-380, sy);
  x.strokeStyle="rgba(41,33,33,.45)"; x.lineWidth=1.5; x.beginPath(); x.moveTo(230,sy+18); x.lineTo(530,sy+18); x.moveTo(W-530,sy+18); x.lineTo(W-230,sy+18); x.stroke();
  x.font='600 16px "Lora",Georgia,serif'; x.fillStyle="#5b4a4a"; x.fillText("L E   D E M A N D E U R", 380, sy+50); x.fillText("L ’ A C C E P T A N T E", W-380, sy+50);
  const img = new Image();
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="220" height="220">${document.querySelector("defs").outerHTML}<use href="#seal"/></svg>`;
  const dl = () => { const a = document.createElement("a"); a.download = `certificat-cupidon-${C.decision.certificate_number}.png`; a.href = cv.toDataURL("image/png"); document.body.appendChild(a); a.click(); a.remove(); say("Certificat téléchargé. À conserver précieusement."); };
  img.onload = () => { x.save(); x.translate(W/2, sy-20); x.rotate(-.14); x.drawImage(img,-110,-110,220,220); x.restore(); dl(); };
  img.onerror = dl;
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
});

/* ================== Particules ================== */
const Particles = (() => {
  const cv = $("#particles"), x = cv.getContext("2d"); let W,H,P=[],m="dark",raf=null;
  const dpr = () => Math.min(devicePixelRatio||1, 2);
  const resize = () => { W=cv.width=innerWidth*dpr(); H=cv.height=innerHeight*dpr(); };
  const make = () => { const n = innerWidth<600?24:44; P = Array.from({length:n},()=>({x:Math.random()*W,y:Math.random()*H,r:(Math.random()*1.8+.6)*dpr(),v:Math.random()*.25+.08,a:Math.random()*Math.PI*2,h:Math.random()<.18})); };
  function heart(px,py,s){ x.beginPath(); x.moveTo(px,py+s*.3); x.bezierCurveTo(px,py,px-s*.5,py,px-s*.5,py+s*.3); x.bezierCurveTo(px-s*.5,py+s*.6,px,py+s*.8,px,py+s); x.bezierCurveTo(px,py+s*.8,px+s*.5,py+s*.6,px+s*.5,py+s*.3); x.bezierCurveTo(px+s*.5,py,px,py,px,py+s*.3); x.fill(); }
  function draw(move){
    x.clearRect(0,0,W,H);
    for(const p of P){
      if(move){ p.y -= p.v*dpr(); p.a += .01; p.x += Math.sin(p.a)*.25; if(p.y < -20){ p.y = H+20; p.x = Math.random()*W; } }
      const tw = .45 + Math.sin(p.a*2)*.3;
      x.fillStyle = m==="dark" ? `rgba(216,191,138,${tw})` : `rgba(120,31,56,${tw*.28})`;
      if(p.h) heart(p.x,p.y,p.r*5); else { x.beginPath(); x.arc(p.x,p.y,p.r,0,Math.PI*2); x.fill(); }
    }
  }
  const loop = () => { draw(true); raf = requestAnimationFrame(loop); };
  const start = () => { if(reduce){ draw(false); return; } if(!raf) loop(); };
  const stop = () => { cancelAnimationFrame(raf); raf = null; };
  addEventListener("resize", () => { resize(); make(); if(reduce) draw(false); });
  document.addEventListener("visibilitychange", () => document.hidden ? stop() : start());
  resize(); make(); start();
  return { mode(v){ m=v; if(reduce) draw(false); } };
})();

/* ================== Confettis & cœurs ================== */
const Confetti = (() => {
  const cv = $("#confetti"), x = cv.getContext("2d"); let P=[], raf=null;
  const cols = ["#781F38","#E8B4BC","#B89A60","#FFF8ED","#d8bf8a","#a73554"];
  function burst(){
    const d = Math.min(devicePixelRatio||1,2); cv.width=innerWidth*d; cv.height=innerHeight*d;
    const n = innerWidth<600?110:180;
    for(let k=0;k<n;k++){
      const heart = k%5===0;
      P.push({x:cv.width/2+(Math.random()-.5)*cv.width*.3,y:cv.height*.45,vx:(Math.random()-.5)*16*d,vy:(-Math.random()*16-6)*d,g:.32*d,r:Math.random()*Math.PI,vr:(Math.random()-.5)*.3,
        s:(heart?Math.random()*10+10:Math.random()*8+6)*d,c:cols[k%cols.length],h:heart,life:0});
    }
    if(!raf) loop();
  }
  function loop(){
    x.clearRect(0,0,cv.width,cv.height);
    P.forEach(p => { p.vy += p.g; p.vx *= .985; p.vy *= .985; p.x += p.vx; p.y += p.vy; p.r += p.vr; p.life++;
      x.save(); x.translate(p.x,p.y); x.rotate(p.r); x.globalAlpha = Math.max(0,1-p.life/220); x.fillStyle = p.c;
      if(p.h){ const s=p.s; x.beginPath(); x.moveTo(0,s*.3); x.bezierCurveTo(0,0,-s*.5,0,-s*.5,s*.3); x.bezierCurveTo(-s*.5,s*.6,0,s*.8,0,s); x.bezierCurveTo(0,s*.8,s*.5,s*.6,s*.5,s*.3); x.bezierCurveTo(s*.5,0,0,0,0,s*.3); x.fill(); }
      else x.fillRect(-p.s/2,-p.s/4,p.s,p.s/2);
      x.restore(); });
    P = P.filter(p => p.life<220 && p.y<cv.height+40);
    if(P.length) raf = requestAnimationFrame(loop); else { raf=null; x.clearRect(0,0,cv.width,cv.height); }
  }
  return {burst};
})();

/* ================== Démarrage ================== */
refreshLetter();
if(C.decision){ C.decision.decision==="yes" ? accept() : show("no"); }
else if(C.submitted){ show("final"); }
else if(S.stage==="quiz"){ show("quiz"); renderQ(0); }
else if(S.stage==="recap"){ openRecap(); }
else if(S.stage==="letter" || S.stage==="bye"){ show(S.stage); }
else { show("envelope"); }
})();
