(function(){
var BASE = "https://eyacademy.github.io/ai-guide/";

function headBottom(){
  var head = 0, menus = document.querySelectorAll(".t228, .t-menu__fixed, [class*='positionfixed']");
  for(var k=0;k<menus.length;k++){
    var r = menus[k].getBoundingClientRect();
    if(r.top<=0 && r.bottom>head && r.height<200 && r.bottom<window.innerHeight/2) head = r.bottom;
  }
  return Math.max(0, Math.round(head));
}

function update(){
  var root = document.getElementById("eyai"), toc = root && root.querySelector(".toc");
  if(!toc) return;
  var head = headBottom();
  root.style.setProperty("--eyai-head", head+"px");
  var line = head + toc.offsetHeight + 40, links = toc.querySelectorAll("a"), active = null;
  for(var i=0;i<links.length;i++){
    var sec = document.getElementById(links[i].getAttribute("href").slice(1));
    if(sec && sec.getBoundingClientRect().top <= line) active = links[i];
  }
  for(i=0;i<links.length;i++){
    var on = links[i]===active;
    if(on && !links[i].classList.contains("on")){
      var w = links[i].parentNode;
      w.scrollTo({left: links[i].offsetLeft - (w.clientWidth-links[i].offsetWidth)/2, behavior:"smooth"});
    }
    links[i].classList.toggle("on", on);
  }
}

var ticking = false;
function onScroll(){ if(ticking) return; ticking = true; requestAnimationFrame(function(){ ticking = false; update(); }); }

function bindToc(){
  var toc = document.querySelector("#eyai .toc");
  if(!toc) return;
  toc.addEventListener("click", function(e){
    var a = e.target.closest ? e.target.closest("a") : null;
    if(!a) return;
    var el = document.getElementById(a.getAttribute("href").slice(1));
    if(!el) return;
    e.preventDefault(); e.stopPropagation();
    var y = el.getBoundingClientRect().top + window.pageYOffset - headBottom() - toc.offsetHeight + 16;
    window.scrollTo({top: y, behavior: "smooth"});
  });
  update();
}

/* model comparison */
var NS = "http://www.w3.org/2000/svg";
var S = {locale:"ru-RU", sec:" с", min:" мин", hour:" ч", k:" тыс.", M:" млн", B:" млрд", level:"уровень ",
  score:"Индекс интеллекта", cost:"Стоимость задачи", time:"Время на задачу",
  tokens:"Токены на задачу", axisY:"↑ Индекс интеллекта",
  speed:"Скорость вывода", ttft:"Задержка", tps:" ток/с", subCost:"Стоимость задачи по тарифу", bestCost:"Граница эффективности: ",
  plan:"Тариф", apiPrice:"нет данных по тарифу; расчёт по ценам API", notInPlan:"не входит в тариф; расчёт по ценам API", nearFree:"≈ 0",
  pick:"Выберите модели в списке справа.", pickM:"Выберите модели в списке ниже.", used:"Тарифы: ",
  levels:"Отрезки полосы — уровни размышлений, от низкого к высокому.", noData:"Не удалось загрузить данные. Обновите страницу.",
  capScore:"Топ-{n} моделей, баллы из 100", capOmni:"Итоговый балл от −100 до 100", capAcc:"Доля верных ответов",
  capHall:"Доля галлюцинаций, меньше — лучше", capField:"Баллы из 100",
  noteOmni:"Верный ответ добавляет балл, выдуманный отнимает. За «не знаю» — ноль. Балл ниже нуля означает, что выдуманных ответов больше, чем верных.",
  noteAcc:"Доля вопросов, на которые модель ответила верно. Чем выше, тем лучше.",
  noteHall:"Как часто модель выдумывает ответ вместо «не знаю». Чем реже, тем лучше.",
  of:" из ", showAll:"Показать все ", collapse:"Свернуть", preparing:"Подготовка…",
  ratingTitle:"Рейтинг моделей", valueTitle:"Стоимость и эффективность моделей",
  credit1:"Источник: Artificial Analysis · artificialanalysis.ai",
  credit2:"Гид по ИИ-инструментам Академии бизнеса EY · eyacademyeurasia.com/ai-guide",
  nothing:"Ничего не найдено", noFigure:"нет данных", knowledgeNote:""};
var GUIDE = "guide.html";
function readI18n(){
  // The Tilda loader carries only data-lang; the wording arrives with the page it pulls in.
  var r = document.getElementById("eyai");
  if(!r) return;
  var lang = r.getAttribute("data-lang"), raw = r.getAttribute("data-i18n");
  if(lang && lang !== "ru") GUIDE = lang + "/guide.html";
  if(raw) try { var o = JSON.parse(raw); for(var k in o) S[k] = o[k]; } catch(e){}
}
readI18n();
var LABEL = S;
var EFF = ["non-reasoning","minimal","low","medium","default","high","xhigh","max","persistent"];
// Place of a level on its model's line. A level this list has not met yet goes to the end, not before "low".
function effortOrder(e){ var i = EFF.indexOf(e); return i>=0 || !e ? i : EFF.length; }

// Phones get their own drawing of the comparison: names go under the chart, bars lie flat.
function phone(){ return window.matchMedia ? window.matchMedia("(max-width:600px)").matches : window.innerWidth<=600; }
// Tab rows scroll sideways on phones: bring the chosen tab into view.
function reveal(b){
  var w = b.parentNode;
  if(w.scrollWidth <= w.clientWidth) return;
  var a = b.getBoundingClientRect(), r = w.getBoundingClientRect();
  w.scrollTo({left:w.scrollLeft + a.left - r.left - (r.width-a.width)/2, behavior:"smooth"});
}
// "ChatGPT Pro 200", 200 -> "ChatGPT Pro ($200)"
function planName(p){ return p[2] ? p[1].replace(/ \d+$/, "")+" ($"+p[2]+")" : p[1]; }

function esc(t){ return String(t).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); }
function num(v, d){ return v.toLocaleString(S.locale, {maximumFractionDigits: d}); }
function fmt(k, v, short){
  if(v==null) return "—";
  if(k==="score") return num(v, 1);
  if(k==="speed") return num(v, 0)+S.tps;
  if(k==="ttft") return num(v, v<10 ? 1 : 0)+S.sec;
  if(k==="cost"||k==="cost_total") return "$" + num(v, v<1 ? (short?2:3) : v<100 ? (short?1:2) : 0);
  if(k==="time"){
    if(v<60) return Math.round(v)+S.sec;
    if(v<3600) return short ? num(v/60,1)+S.min : Math.floor(v/60)+S.min+" "+Math.round(v%60)+S.sec;
    return short ? num(v/3600,1)+S.hour : Math.floor(v/3600)+S.hour+" "+Math.round(v%3600/60)+S.min;
  }
  if(v>=1e9) return num(v/1e9,1)+S.B;
  if(v>=1e6) return num(v/1e6,1)+S.M;
  if(v>=1e3) return num(v/1e3,short?0:1)+S.k;
  return num(v,0);
}

function el(name, attrs, parent){
  var e = document.createElementNS(NS, name);
  for(var a in attrs) if(attrs[a]!=null) e.setAttribute(a, attrs[a]);
  if(parent) parent.appendChild(e);
  return e;
}

var LOGOS = {};
function logoFile(creator){
  var k = creator.toLowerCase();
  for(var n in LOGOS) if(k.indexOf(n)>=0) return LOGOS[n];
  return null;
}
function logo(parent, cx, y, size, creator, color){
  var f = logoFile(creator);
  if(f) return el("image", {href:BASE+"logos/"+f, x:cx-size/2, y:y, width:size, height:size}, parent);
  el("circle", {cx:cx, cy:y+size/2, r:size/2, fill:color}, parent);
  el("text", {x:cx, y:y+size/2+4, "text-anchor":"middle", "class":"lgt"}, parent).textContent = creator.charAt(0).toUpperCase();
}

function logTicks(lo, hi, k){
  var steps = k==="time" ? [10,30,60,120,300,600,1200,1800,3600,7200,14400,28800] : null, out = [];
  if(steps){ for(var i=0;i<steps.length;i++) if(steps[i]>=lo && steps[i]<=hi) out.push(steps[i]); return out; }
  for(var p=Math.floor(Math.log10(lo)); p<=Math.ceil(Math.log10(hi)); p++)
    [1,2,5].forEach(function(m){ var v=m*Math.pow(10,p); if(v>=lo && v<=hi) out.push(v); });
  return out.length>8 ? out.filter(function(v){ return String(v).replace(/[0.]/g,"")==="1"; }) : out;
}

function niceStep(max){
  var raw = max/5, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw/p;
  return (m<=1 ? 1 : m<=2 ? 2 : m<=2.5 ? 2.5 : m<=5 ? 5 : 10)*p;
}

// Models nobody beats: no other model is both better on the metric and smarter.
// Then the line is tidied into a ladder a reader can follow:
// a point gives way when another model is smarter for at most a quarter more
// (or at least five points smarter for at most half more),
// and a model that cuts in for a single level between two levels of another model is skipped.
function frontier(rows, k){
  var best = -1, out = [];
  rows.slice().sort(function(a,b){ return a[k]-b[k] || b.score-a.score; }).forEach(function(m){
    if(m.score>best){ best=m.score; out.push(m); }
  });
  var kept = [];
  for(var i=out.length-1; i>=0; i--){
    var up = kept[0];
    var near = up && up.family!==out[i].family && (up[k] <= out[i][k]*1.25 || (up[k] <= out[i][k]*1.5 && up.score-out[i].score >= 5));
    if(!near) kept.unshift(out[i]);
  }
  for(i=1; i<kept.length-1; i++){
    if(kept[i-1].family===kept[i+1].family && kept[i].family!==kept[i-1].family){ kept.splice(i, 1); i = Math.max(0, i-2); }
  }
  return kept;
}

function tipHtml(m, k){
  var keys = ["score","cost","time","tokens","speed","ttft"];   // per-task figures only
  var h = "<b>"+esc(m.family)+"</b><small>"+esc(m.creator)+(m.effort ? " · "+S.level+esc(m.effort) : "")+"</small>";
  keys.forEach(function(x){
    if(m[x]==null) return;
    var label = x==="cost" && m.sub && !m.api ? S.subCost : LABEL[x], v = x==="cost" && m.sub && !m[x] ? S.nearFree : fmt(x,m[x]);
    h += '<span'+(x===k?' class="on"':'')+'><i>'+label+'</i>'+v+'</span>';
    if(x==="cost" && m.sub) h += '<span><i>'+S.plan+'</i>'+(m.plan ? esc(m.planName || m.plan)+(m.api ? " · "+S.notInPlan : "") : S.apiPrice)+'</span>';
  });
  return h;
}

function showTip(plot, m, k, x, y){
  var tip = plot.querySelector(".cmp-tip");
  if(!tip){ tip=document.createElement("div"); tip.className="cmp-tip"; plot.appendChild(tip); }
  tip.innerHTML = tipHtml(m, k);
  tip.style.display = "block";
  var w = tip.offsetWidth, h = tip.offsetHeight, W = plot.clientWidth;
  tip.style.left = Math.max(0, x+14+w > W ? x-14-w : x+14)+"px";
  tip.style.top = Math.max(0, y-h-10)+"px";
}
function hideTip(plot){ var t=plot.querySelector(".cmp-tip"); if(t) t.style.display="none"; }
function empty(plot, text){ plot.innerHTML = '<p class="cmp-load">'+text+'</p>'; }

function scatter(plot, rows, k, opt){
  rows = rows.filter(function(m){ return m[k]!=null; });
  var mob = opt.mob;
  if(!rows.length){ empty(plot, mob ? S.pickM : S.pick); return []; }
  var W = plot.clientWidth, H = mob ? Math.round(Math.max(330, Math.min(420, W*1.08))) : Math.round(Math.max(300, Math.min(480, W*0.62)));
  // Model names sit in a column right of the plot, each tied to the end of its line.
  // On phones there is no room for that column: the points carry numbers and the names are listed below.
  var fs = 12, names = {};
  rows.forEach(function(m){ names[m.family] = 1; });
  var gut = Math.min(W*0.42, Math.max.apply(0, Object.keys(names).map(function(f){ return f.length; }))*fs*0.6 + 26);
  var M = {l:mob?26:34, r:mob?6:Math.round(gut), t:12, b:34}, iw = W-M.l-M.r, ih = H-M.t-M.b;
  var pos = rows.map(function(m){ return m[k]; }).filter(function(v){ return v>0; });
  var zero = opt.log && pos.length<rows.length ? (pos.length ? Math.min.apply(0,pos) : 1)/4 : 0;
  var xv = function(m){ return m[k]>0 || !opt.log ? m[k] : zero; }, lab = opt.label || LABEL[k];
  var xs = rows.map(xv), ys = rows.map(function(m){ return m.score; });
  var y0 = Math.max(0, Math.floor((Math.min.apply(0,ys)-4)/10)*10), y1 = Math.ceil((Math.max.apply(0,ys)+3)/10)*10;
  var Y = function(v){ return M.t + (1-(v-y0)/(y1-y0))*ih; }, X, xt = [];
  if(opt.log){
    var x0 = Math.log10(Math.min.apply(0,xs)/1.35), x1 = Math.log10(Math.max.apply(0,xs)*1.35);
    X = function(v){ return M.l + (Math.log10(v)-x0)/(x1-x0)*iw; };
    xt = logTicks(zero ? zero*2 : Math.pow(10,x0), Math.pow(10,x1), k);
  } else {
    var xmax = Math.max.apply(0,xs), st = niceStep(xmax), xtop = Math.ceil(xmax*1.04/st)*st;
    X = function(v){ return M.l + v/xtop*iw; };
    for(var t0=0; t0<=xtop+st/2; t0+=st) xt.push(t0);
  }
  // Labels of the scale that would run into the previous one are left out.
  var free = zero ? X(zero)+24 : -1e9;
  xt = xt.filter(function(t){
    var half = fmt(k,t,true).length*3.3+4, x = X(t);
    if(x-half < free) return false;
    free = x+half; return true;
  });
  var svg = el("svg", {viewBox:"0 0 "+W+" "+H, height:H, role:"img", "aria-label":S.score+" / "+lab});
  for(var v=y0; v<=y1; v+=10){
    el("line", {x1:M.l, x2:W-M.r, y1:Y(v), y2:Y(v), "class":"gl", "stroke-dasharray":"2 4"}, svg);
    el("text", {x:M.l-8, y:Y(v)+4, "text-anchor":"end", "class":"ax"}, svg).textContent = v;
  }
  xt.forEach(function(t){
    el("line", {x1:X(t), x2:X(t), y1:M.t, y2:H-M.b, "class":"gl", "stroke-dasharray":"2 4"}, svg);
    el("text", {x:X(t), y:H-M.b+18, "text-anchor":"middle", "class":"ax"}, svg).textContent = fmt(k,t,true);
  });
  if(zero){
    el("line", {x1:X(zero), x2:X(zero), y1:M.t, y2:H-M.b, "class":"gl", "stroke-dasharray":"2 4"}, svg);
    el("text", {x:X(zero), y:H-M.b+18, "text-anchor":"middle", "class":"ax"}, svg).textContent = S.nearFree;
  }
  el("text", {x:W-M.r, y:H-M.b-6, "text-anchor":"end", "class":"ax"}, svg).textContent = lab+" →";
  el("text", {x:M.l+6, y:M.t+14, "class":"ax"}, svg).textContent = S.axisY;
  var leads = el("g", {}, svg);
  // Reasoning levels of one model share a thin line in its colour.
  var fams = {};
  rows.forEach(function(m){ (fams[m.family] = fams[m.family] || []).push(m); });
  for(var f in fams) if(fams[f].length>1){
    var line = fams[f].slice().sort(function(a,b){ return a.eo-b.eo || a[k]-b[k]; });
    el("polyline", {points:line.map(function(m){ return X(xv(m))+","+Y(m.score); }).join(" "), fill:"none", stroke:line[0].c, "stroke-width":1.2, "stroke-opacity":.5, "data-f":f}, svg);
  }
  var best = opt.pareto ? frontier(rows, k) : [];
  if(best.length>1) el("polyline", {points:best.map(function(m){ return X(xv(m))+","+Y(m.score); }).join(" "), fill:"none", stroke:"#2e2e38", "stroke-width":1.5, "stroke-linejoin":"round", "stroke-dasharray":"5 4"}, svg);
  var pts = [], labels = el("g", {}, svg), dots = el("g", {}, svg);
  rows.forEach(function(m){
    var on = best.indexOf(m)>=0, p = {m:m, on:on, x:X(xv(m)), y:Y(m.score)};
    p.r = on ? 6.5 : mob ? 4.5 : 5;
    p.c = m.api   // no subscription data: drawn hollow, at the API price
      ? el("circle", {cx:p.x, cy:p.y, r:p.r-0.75, fill:"#fff", stroke:m.c, "stroke-width":1.5, "class":"pt", "data-f":m.family}, dots)
      : el("circle", {cx:p.x, cy:p.y, r:p.r, fill:m.c, stroke:"#fff", "stroke-width":1.5, "fill-opacity":on?1:0.5, "class":"pt", "data-f":m.family}, dots);
    pts.push(p);
  });
  // One name per model, level with its smartest point; names that would collide slide apart.
  var top = {}, onF = {};
  pts.forEach(function(p){ var t = top[p.m.family]; if(!t || p.m.score>t.m.score || (p.m.score===t.m.score && p.x<t.x)) top[p.m.family] = p; if(p.on) onF[p.m.family] = 1; });
  plot.innerHTML = ""; plot.appendChild(svg);
  if(mob) numbered(plot, svg, el("g", {}, svg), top, onF, k, {l:M.l, r:W-M.r, t:M.t, b:H-M.b});
  else {
  var lh = fs+3, yMin = M.t+5, yMax = H-M.b-2, room = Math.floor((yMax-yMin)/lh)+1;
  var tags = Object.keys(top).map(function(f){ return top[f]; });
  if(tags.length>room) tags = tags.sort(function(a,b){ return b.m.score-a.m.score; }).slice(0, room);
  tags.sort(function(a,b){ return a.y-b.y || a.x-b.x; });
  var ly = tags.map(function(p){ return Math.max(yMin, p.y); });
  for(var i=1;i<ly.length;i++) ly[i] = Math.max(ly[i], ly[i-1]+lh);
  if(ly.length && ly[ly.length-1]>yMax){
    ly[ly.length-1] = yMax;
    for(i=ly.length-2;i>=0;i--) ly[i] = Math.min(ly[i], ly[i+1]-lh);
  }
  var gx = W-M.r+12;
  tags.forEach(function(p, i){
    el("line", {x1:p.x, y1:p.y, x2:gx-3, y2:ly[i], stroke:p.m.c, "stroke-opacity":.3, "stroke-width":1}, leads);
    el("circle", {cx:gx+3, cy:ly[i], r:3, fill:p.m.c}, labels);
    el("text", {x:gx+10, y:ly[i]+fs/3, style:"font-size:"+fs+"px", "class": onF[p.m.family] ? "lb on" : "lb"}, labels).textContent = p.m.family;
  });
  }
  var cur = null;
  function pick(e){
    var r = svg.getBoundingClientRect(), sx = W/r.width, mx = (e.clientX-r.left)*sx, my = (e.clientY-r.top)*sx, near = null, d = 26*26;
    pts.forEach(function(p){
      var dd = (p.x-mx)*(p.x-mx)+(p.y-my)*(p.y-my);
      if(p.bx!=null) dd = Math.min(dd, (p.bx-mx)*(p.bx-mx)+(p.by-my)*(p.by-my));   // its number, set aside from the point
      if(dd<d){ d=dd; near=p; }
    });
    if(near===cur) return;
    if(cur) cur.c.setAttribute("r", cur.r);
    cur = near;
    if(!near) return hideTip(plot);
    near.c.setAttribute("r", 9);
    showTip(plot, near.m, k, near.x/sx, near.y/sx);
  }
  listen(plot, svg, pick, function(){ if(cur) cur.c.setAttribute("r", cur.r); cur=null; hideTip(plot); });
  return best;
}

// Hover shows a card with figures. A finger has no hover: the card stays after a tap until the next tap elsewhere.
function listen(plot, svg, pick, clear){
  svg.addEventListener("pointermove", pick);
  svg.addEventListener("pointerdown", pick);
  svg.addEventListener("pointerleave", function(e){ if(e.pointerType!=="touch") clear(); });
  svg.addEventListener("pointercancel", clear);   // the finger turned out to be scrolling the page
  plot._clear = clear;
}

// Phones: a number on every model's smartest point and the list of names, scores and prices under the chart.
function numbered(plot, svg, layer, top, onF, k, box){
  var tags = Object.keys(top).map(function(f){ return top[f]; }).sort(function(a,b){ return b.m.score-a.m.score || a.x-b.x; });
  var R = 9, i, j, n;
  tags.forEach(function(p){ p.bx = p.x; p.by = p.y; });
  for(n=0;n<80;n++){   // numbers that would overlap push each other apart
    var moved = false;
    for(i=0;i<tags.length;i++) for(j=i+1;j<tags.length;j++){
      var a = tags[i], b = tags[j], dx = b.bx-a.bx, dy = b.by-a.by, dist = Math.sqrt(dx*dx+dy*dy);
      if(dist >= R*2+1) continue;
      if(dist < 0.5){ dx = 0.6; dy = 0.8; dist = 1; }
      var push = (R*2+1.5-Math.min(dist, R*2+1))/2;
      a.bx -= dx/dist*push; a.by -= dy/dist*push; b.bx += dx/dist*push; b.by += dy/dist*push;
      moved = true;
    }
    tags.forEach(function(p){ p.bx = Math.max(box.l+R, Math.min(box.r-R, p.bx)); p.by = Math.max(box.t+R, Math.min(box.b-R, p.by)); });
    if(!moved) break;
  }
  var key = document.createElement("div");
  key.className = "cmp-key";
  tags.forEach(function(p, i){
    var f = p.m.family, hollow = p.m.api;
    if(Math.abs(p.bx-p.x)+Math.abs(p.by-p.y) > 3) el("line", {x1:p.x, y1:p.y, x2:p.bx, y2:p.by, stroke:p.m.c, "stroke-width":1, "data-f":f}, layer);
  });
  tags.forEach(function(p, i){
    var f = p.m.family, hollow = p.m.api, g = el("g", {"data-f":f}, layer);
    el("circle", {cx:p.bx, cy:p.by, r:R, fill:hollow ? "#fff" : p.m.c, stroke:hollow ? p.m.c : "#fff", "stroke-width":1.5}, g);
    el("text", {x:p.bx, y:p.by+3.8, "text-anchor":"middle", "class":"nm", fill:hollow ? p.m.c : "#fff"}, g).textContent = i+1;
    var b = document.createElement("button");
    b.type = "button"; b.setAttribute("aria-pressed", "false");
    b.innerHTML = '<i class="'+(hollow ? "o" : "")+'" style="--c:'+p.m.c+'">'+(i+1)+'</i><span><em'+(onF[f] ? ' class="on"' : '')+'>'+esc(f)+'</em><small>'+
      fmt("score", p.m.score)+" · "+(p.m.sub && !p.m.api && !p.m[k] ? S.nearFree : fmt(k, p.m[k], k==="time"))+'</small></span>';
    // Tapping a name leaves only that model's line in colour.
    b.addEventListener("click", function(e){
      e.stopPropagation();
      var on = b.getAttribute("aria-pressed")!=="true";
      [].forEach.call(key.children, function(x){ x.setAttribute("aria-pressed", x===b && on ? "true" : "false"); });
      [].forEach.call(svg.querySelectorAll("[data-f]"), function(x){ x.style.opacity = on && x.getAttribute("data-f")!==f ? .12 : ""; });
      if(plot._clear) plot._clear();
    });
    key.appendChild(b);
  });
  plot.appendChild(key);
}

// Phones: one flat bar per model, split into its reasoning levels, with the range written out.
function flatBars(plot, rows, k){
  rows = rows.filter(function(m){ return m[k]!=null; });
  if(!rows.length){ empty(plot, S.pickM); return; }
  var byF = {};
  rows.forEach(function(m){ (byF[m.family] = byF[m.family] || []).push(m); });
  var groups = Object.keys(byF).map(function(f){ return {f:f, rows:byF[f].sort(function(a,b){ return a[k]-b[k]; })}; });
  groups.forEach(function(g){ g.max = g.rows[g.rows.length-1][k]; });
  groups.sort(function(a,b){ return k==="speed" ? b.max-a.max : a.max-b.max; });
  var W = plot.clientWidth, rh = 46, H = groups.length*rh+2, top = Math.max.apply(0, groups.map(function(g){ return g.max; }));
  var X = function(v){ return v/top*W; };
  var svg = el("svg", {viewBox:"0 0 "+W+" "+H, height:H, role:"img", "aria-label":LABEL[k]});
  groups.forEach(function(g, i){
    var y = i*rh, n = g.rows.length, lo = fmt(k, g.rows[0][k], true), hi = fmt(k, g.max, true), prev = 0;
    g.g = el("g", {"class":"col"}, svg);
    logo(g.g, 8, y+5, 16, g.rows[0].creator, g.rows[0].c);
    el("text", {x:23, y:y+18, "class":"fn"}, g.g).textContent = g.f;
    el("text", {x:W, y:y+18, "text-anchor":"end", "class":"fv"}, g.g).textContent = lo===hi ? hi : lo+" – "+hi;
    el("rect", {x:0, y:y+26, width:W, height:12, fill:"#f6f6fa"}, g.g);
    g.rows.forEach(function(m, j){
      var x = X(prev), w = X(m[k])-x;
      if(w>0) el("rect", {x:x, y:y+26, width:Math.max(1, w-(j<n-1 ? 1 : 0)), height:12, fill:m.c, "fill-opacity":n>1 ? 0.42+0.58*j/(n-1) : 1}, g.g);
      prev = m[k];
    });
  });
  plot.innerHTML = ""; plot.appendChild(svg);
  if(groups.some(function(g){ return g.rows.length>1; })){
    var p = document.createElement("p"); p.className = "cmp-lv"; p.textContent = S.levels; plot.appendChild(p);
  }
  var cur = null;
  function pick(e){
    var r = svg.getBoundingClientRect(), mx = (e.clientX-r.left)*W/r.width, g = groups[Math.floor((e.clientY-r.top)*W/r.width/rh)], m = null;
    if(g) m = g.rows.filter(function(o){ return X(o[k])>=mx; })[0] || g.rows[g.rows.length-1];
    if(m===cur) return;
    cur = m;
    groups.forEach(function(o){ o.g.setAttribute("class", "col"+(g && o!==g ? " dim" : "")); });
    if(!m) return hideTip(plot);
    showTip(plot, m, k, X(m[k])*r.width/W, (groups.indexOf(g)*rh+20)*r.width/W);
  }
  listen(plot, svg, pick, function(){ cur=null; groups.forEach(function(o){ o.g.setAttribute("class","col"); }); hideTip(plot); });
}

var ABBR = {"non-reasoning":"N","minimal":"Min","low":"L","medium":"M","default":"D","high":"H","xhigh":"X","max":"Mx","persistent":"P","reasoning":"R"};
function abbr(e){ return e ? (ABBR[e] || e.slice(0,3)) : ""; }

// Two balanced lines for a group caption.
function wrap2(text, max){
  if(text.length*6.6 <= max) return [text];
  var w = text.split(" "), best = [text], diff = 1e9;
  for(var i=1;i<w.length;i++){
    var a = w.slice(0,i).join(" "), b = w.slice(i).join(" "), d = Math.abs(a.length-b.length);
    if(d<diff){ diff=d; best=[a,b]; }
  }
  return best;
}

// Bars grouped by model, one bar per reasoning level, like the Artificial Analysis cost charts.
function columns(plot, rows, k){
  rows = rows.filter(function(m){ return m[k]!=null; });
  if(!rows.length){ empty(plot, S.pick); return; }
  var byF = {};
  rows.forEach(function(m){ (byF[m.family] = byF[m.family] || []).push(m); });
  var groups = Object.keys(byF).map(function(f){
    var r = byF[f].sort(function(a,b){ return a.eo-b.eo || a[k]-b[k]; });
    return {f:f, rows:r, c:r[0].c, max:Math.max.apply(0, r.map(function(x){ return x[k]; }))};
  }).sort(function(a,b){ return k==="speed" ? b.max-a.max : a.max-b.max; });
  var W = plot.clientWidth, narrow = W<600, n = rows.length, G = groups.length;
  var gap = narrow ? 8 : 18, M = {l:narrow?40:54, r:6, t:26};
  var unit = (W-M.l-M.r-gap*(G-1))/n, bw = Math.max(2, unit*0.8);
  var minGroup = Math.min.apply(0, groups.map(function(g){ return g.rows.length*unit; }));
  var rotate = minGroup < 58;
  M.b = rotate ? (narrow?124:140) : 84;
  var H = (narrow ? 340 : 460) + M.b - 84, ih = H-M.t-M.b, base = M.t+ih;
  var max = Math.max.apply(0, rows.map(function(m){ return m[k]; }));
  var step = k==="time" && max>=120 ? niceStep(max/60)*60 : niceStep(max), top = Math.ceil(max/step)*step;   // time: whole minutes
  var Y = function(v){ return M.t + (1-v/top)*ih; };
  var svg = el("svg", {viewBox:"0 0 "+W+" "+H, height:H, role:"img", "aria-label":LABEL[k]});
  for(var v=0; v<=top+step/2; v+=step){
    el("line", {x1:M.l, x2:W-M.r, y1:Y(v), y2:Y(v), "class":"gl", "stroke-dasharray": v ? "2 4" : null}, svg);
    el("text", {x:M.l-8, y:Y(v)+4, "text-anchor":"end", "class":"ax"}, svg).textContent = v ? fmt(k, v, true) : "0";
  }
  var bars = [], x = M.l;
  groups.forEach(function(g){
    var gx = x, cnt = g.rows.length;
    g.rows.forEach(function(m, i){
      var cx = x + unit*(i+0.5), y = Y(m[k]), grp = el("g", {"class":"col"}, svg);
      el("rect", {x:cx-bw/2, y:y, width:bw, height:Math.max(1, base-y), fill:g.c, "fill-opacity": cnt>1 ? 0.42+0.58*i/(cnt-1) : 1}, grp);
      if(unit>=24) el("text", {x:cx, y:y-6, "text-anchor":"middle", "class":"vl"}, grp).textContent = fmt(k, m[k], true);
      if(unit>=13 && m.effort) el("text", {x:cx, y:base+14, "text-anchor":"middle", "class":"ef"}, grp).textContent = abbr(m.effort);
      bars.push({g:grp, m:m, cx:cx, y:y});
    });
    x += cnt*unit;
    var mid = (gx+x)/2, ly = base + (unit>=13 ? 50 : 36);
    logo(svg, mid, ly-31, 16, g.rows[0].creator, g.c);
    if(rotate){
      el("text", {x:mid+3, y:ly-6, "text-anchor":"end", transform:"rotate(-40 "+(mid+3)+" "+(ly-6)+")", fill:g.c, "class":"gn"}, svg).textContent = g.f;
    } else {
      wrap2(g.f, x-gx+gap-4).forEach(function(line, i){
        el("text", {x:mid, y:ly+i*14, "text-anchor":"middle", fill:g.c, "class":"gn"}, svg).textContent = line;
      });
    }
    x += gap;
  });
  plot.innerHTML = ""; plot.appendChild(svg);
  var cur = null;
  function pick(e){
    var b = svg.getBoundingClientRect(), sx = W/b.width, mx = (e.clientX-b.left)*sx, c = null, d = unit/2+gap/2+1;
    bars.forEach(function(o){ var dd = Math.abs(o.cx-mx); if(dd<d){ d=dd; c=o; } });
    if(c===cur) return;
    cur = c;
    bars.forEach(function(o){ o.g.setAttribute("class", "col"+(c && o!==c ? " dim" : "")); });
    if(!c) return hideTip(plot);
    showTip(plot, c.m, k, c.cx/sx, c.y/sx);
  }
  listen(plot, svg, pick, function(){ cur=null; bars.forEach(function(o){ o.g.setAttribute("class","col"); }); hideTip(plot); });
}

var dataP = null;
function loadData(){
  if(!dataP) dataP = fetch(BASE+"data/aa-index.json", {cache:"no-cache"})
    .then(function(r){ if(!r.ok) throw 0; return r.json(); })
    .catch(function(e){ dataP = null; throw e; });
  return dataP;
}

function colorFrom(colors, creator){
  var k = creator.toLowerCase();
  for(var n in colors) if(k.indexOf(n)>=0) return colors[n];
  return "#9a9aa6";
}

/* saving a chart as a picture; the source is named once, at the top */
function credit(desc){
  // The description above most charts already names Artificial Analysis; then only the guide is credited.
  var src = String(S.credit1).split(" \u00b7 ")[0];
  return (/Artificial Analysis/i.test(desc || "") ? "" : src + " \u00b7 ") + S.credit2;
}

// The short description that sits above a chart, taken from the section it belongs to.
function secLead(node){
  var s = node && node.closest ? node.closest("section") : null, p = s && s.querySelector(".sec-lead");
  return p ? p.textContent.trim() : "";
}

// Break the description into a few lines that fit the picture.
function wrapText(text, perLine, maxLines){
  var words = String(text || "").trim().split(/\s+/), lines = [], cur = "";
  if(!words[0]) return [];
  words.forEach(function(w){
    if(!cur) cur = w;
    else if((cur + " " + w).length <= perLine) cur += " " + w;
    else { lines.push(cur); cur = w; }
  });
  if(cur) lines.push(cur);
  if(lines.length > maxLines){
    lines = lines.slice(0, maxLines);
    lines[maxLines - 1] = lines[maxLines - 1].replace(/[\s,;:.\u2014-]+$/, "") + "\u2026";
  }
  return lines;
}

// Values for the dotted scale behind the columns: a round step around the zero line.
// Top of a column scale: the next half-step above the tallest column, so it never touches the edge.
function scaleTop(v, step){ return v ? Math.ceil(v * 1.03 / (step / 2)) * (step / 2) : 0; }

function scaleTicks(pos, neg){
  var step = niceStep(pos + neg) || 1, out = [];
  for(var v = -Math.ceil(neg / step) * step; v <= pos + step / 2; v += step) out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

function dataUri(url){
  return fetch(url, {cache:"force-cache"}).then(function(r){ return r.blob(); }).then(function(b){
    return new Promise(function(ok){ var f = new FileReader(); f.onload = function(){ ok(f.result); }; f.readAsDataURL(b); });
  }).catch(function(){ return null; });
}

function svgText(parent, x, y, text, opt){
  var t = el("text", {x:x, y:y, "font-family":"Arial, sans-serif", "font-size":opt.size || 13,
    fill:opt.fill || "#2e2e38", "text-anchor":opt.anchor || "start", "font-weight":opt.bold ? "700" : "400"}, parent);
  if(opt.rotate) t.setAttribute("transform", "rotate("+opt.rotate+" "+x+" "+y+")");
  t.textContent = text;
  return t;
}

// The rating is drawn as HTML on the page, so the picture is built from the same numbers.
function ratingSvg(list, caption, pct, colors, desc){
  var W = Math.max(1100, 60 + list.length * 46), M = {l:64, r:28};
  var lines = wrapText(desc, Math.floor((W - M.l - M.r) / 7.1), 3);
  var capY = 74 + (lines.length ? lines.length * 18 + 14 : 0);
  var longest = Math.max.apply(0, list.map(function(m){ return String(m.name).length; }));
  M.t = capY + 40;                                       // air between the caption and the top of the scale
  M.b = 46 + Math.ceil(longest * 6.6 * 0.71) + 28;       // room for the slanted names, nothing under them
  var ih = 290, H = M.t + ih + M.b, iw = W - M.l - M.r, slot = iw / list.length;
  var vals = list.map(function(m){ return m.v; });
  var pos = Math.max(0, Math.max.apply(0, vals)), neg = Math.max(0, -Math.min.apply(0, vals));
  // The scale runs to the next round value above the tallest column, as on Artificial Analysis.
  var step = niceStep(pos + neg) || 1;
  var hi = pos ? Math.ceil(pos * 1.06 / step) * step : 0, lo = neg ? Math.ceil(neg * 1.06 / step) * step : 0;
  if(pos <= 100 && hi > 100) hi = 100;
  var max = (hi + lo) || 1, zero = M.t + ih * hi / max;
  var svg = el("svg", {xmlns:NS, width:W, height:H, viewBox:"0 0 "+W+" "+H});
  el("rect", {x:0, y:0, width:W, height:H, fill:"#fff"}, svg);
  svgText(svg, M.l, 46, S.ratingTitle, {size:26, bold:true});
  lines.forEach(function(t, i){ svgText(svg, M.l, 74 + i * 18, t, {size:13, fill:"#747480"}); });
  svgText(svg, M.l, capY, caption, {size:13, fill:"#747480"});
  svgText(svg, W - M.r, capY, credit(desc), {size:12, fill:"#9a9aa6", anchor:"end"});
  // Dotted scale with a line at the top as the upper bound; a solid zero line only when columns go below it.
  for(var v = -lo; v <= hi + step / 2; v += step){
    var gy = zero - v / max * ih;
    if(!v && !neg) continue;
    el("line", {x1:M.l, x2:W - M.r, y1:gy, y2:gy, stroke:v ? "#dcdce2" : "#c4c4cc", "stroke-dasharray": v ? "2 4" : null}, svg);
    svgText(svg, M.l - 10, gy + 4, Math.round(v) + (pct ? "%" : ""), {size:11, fill:"#747480", anchor:"end"});
  }
  list.forEach(function(m, i){
    var cx = M.l + slot * (i + 0.5), bw = Math.min(30, slot * 0.66);
    var h = Math.max(2, Math.abs(m.v) / max * ih), top = m.v < 0 ? zero : zero - h;
    el("rect", {x:cx - bw / 2, y:top, width:bw, height:h, fill:m.c}, svg);
    var r = Math.round(m.v), label = (r < 0 ? "−" : "") + Math.abs(r) + (pct ? "%" : "");
    svgText(svg, cx, m.v < 0 ? top + h + 15 : top - 6, label, {size:12, bold:true, anchor:"middle"});
    if(m.file) el("image", {href:BASE + "logos/" + m.file, x:cx - 10, y:M.t + ih + 10, width:20, height:20}, svg);
    svgText(svg, cx + 4, M.t + ih + 42, m.name, {size:12, anchor:"end", rotate:-45});
  });
  return svg;
}

function framed(svg, title, desc, foot, by){
  // Put the title, the description and the credit above a chart that is already drawn as SVG.
  var box = svg.viewBox.baseVal, w = box && box.width || svg.clientWidth, h = box && box.height || svg.clientHeight;
  var p = 24, lines = wrapText(desc, Math.floor(w / 7.1), 3), cr = by || credit(desc);
  var side = title.length * 11.5 + cr.length * 6.3 + 40 < w;   // the credit fits on the title line
  var feet = wrapText(foot, Math.floor(w / 7.4), 3);
  var head = 44 + (lines.length ? lines.length * 17 + 12 : 0) + (side ? 0 : 18), W = w + p * 2;
  var H = head + h + (feet.length ? 24 + feet.length * 18 : 20);
  var out = el("svg", {xmlns:NS, width:Math.round(W), height:Math.round(H), viewBox:"0 0 "+W+" "+H});
  el("rect", {x:0, y:0, width:W, height:H, fill:"#fff"}, out);
  var st = el("style", {}, out);
  st.textContent = "text{font-family:Arial,sans-serif}.gl{stroke:#e1e1e6}.ax{fill:#747480;font-size:12px}" +
    ".ef{fill:#747480;font-size:10px}.lb{fill:#747480;font-size:12px}.lb.on{fill:#2e2e38;font-weight:700}" +
    ".vl{fill:#2e2e38;font-size:11px;font-weight:700}.gn{font-size:12px;font-weight:700}";
  var copy = svg.cloneNode(true);
  copy.setAttribute("x", p); copy.setAttribute("y", head);
  copy.setAttribute("width", w); copy.setAttribute("height", h);
  out.appendChild(copy);
  svgText(out, p, 34, title, {size:20, bold:true});
  lines.forEach(function(t, i){ svgText(out, p, 56 + i * 17, t, {size:12.5, fill:"#747480"}); });
  feet.forEach(function(t, i){ svgText(out, p, head + h + 26 + i * 18, t, {size:13}); });
  if(side) svgText(out, W - p, 34, cr, {size:12, fill:"#9a9aa6", anchor:"end"});
  else svgText(out, p, 56 + lines.length * 17, cr, {size:12, fill:"#9a9aa6"});
  return out;
}

// Any CSS colour as plain rgb(), or null when it is transparent: the picture is drawn outside the page's styles.
var inkCtx;
function solid(c){
  inkCtx = inkCtx || document.createElement("canvas").getContext("2d");
  inkCtx.clearRect(0, 0, 1, 1); inkCtx.fillStyle = "#000"; inkCtx.fillStyle = c; inkCtx.fillRect(0, 0, 1, 1);
  var d = inkCtx.getImageData(0, 0, 1, 1).data;
  return d[3] ? "rgb("+d[0]+","+d[1]+","+d[2]+")" : null;
}

// A table redrawn as SVG for the picture. A copy is laid out off-screen in the .pl-shot look,
// then every background, rule, logo and line of text is drawn where the browser put it.
function tableSvg(table){
  var host = document.createElement("div");
  host.className = "pl-shot";
  host.appendChild(table.cloneNode(true));
  document.getElementById("eyai").appendChild(host);
  var copy = host.firstChild, o = copy.getBoundingClientRect(), W = Math.ceil(o.width), H = Math.ceil(o.height);
  var svg = el("svg", {xmlns:NS, width:W, height:H, viewBox:"0 0 "+W+" "+H});
  var all = copy.querySelectorAll("*"), i, e, cs, r, c;
  for(i=0;i<all.length;i++){
    e = all[i]; cs = getComputedStyle(e); r = e.getBoundingClientRect();
    if(!r.width || !r.height) continue;
    if(e.tagName === "IMG"){ el("image", {href:e.src, x:r.left-o.left, y:r.top-o.top, width:r.width, height:r.height}, svg); continue; }
    if((c = solid(cs.backgroundColor))) el("rect", {x:r.left-o.left, y:r.top-o.top, width:r.width, height:r.height, fill:c}, svg);
    if((e.tagName === "TD" || e.tagName === "TH") && parseFloat(cs.borderBottomWidth) > 0 && (c = solid(cs.borderBottomColor)))
      el("line", {x1:r.left-o.left, x2:r.right-o.left, y1:r.bottom-o.top-0.5, y2:r.bottom-o.top-0.5, stroke:c}, svg);
  }
  var tw = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT, null), rg = document.createRange(), n;
  while((n = tw.nextNode())){
    var s = n.nodeValue, re = /\S+/g, m, lines = [];
    cs = getComputedStyle(n.parentElement);
    while((m = re.exec(s))){
      rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
      var parts = [[m.index, m[0].length]];
      if(rg.getClientRects().length > 1){   // a word broken at a hyphen: one piece per character, regrouped by line below
        parts = [];
        for(var j=0;j<m[0].length;j++) parts.push([m.index + j, 1]);
      }
      parts.forEach(function(pt, j){
        rg.setStart(n, pt[0]); rg.setEnd(n, pt[0] + pt[1]);
        r = rg.getClientRects()[0];
        if(!r || !r.width) return;
        var last = lines[lines.length-1], bit = s.substr(pt[0], pt[1]);
        if(last && Math.abs(last.top - r.top) < 3){ last.text += (j ? "" : " ") + bit; last.right = r.right; }
        else lines.push({text:bit, left:r.left, right:r.right, top:r.top, h:r.height});
      });
    }
    var fs = parseFloat(cs.fontSize), up = cs.textTransform === "uppercase";
    lines.forEach(function(L){
      // textLength pins each line to the width it had on the page, whatever font the picture falls back to.
      el("text", {x:L.left-o.left, y:L.top-o.top+L.h/2+fs*0.355, "font-family":"Arial, sans-serif", "font-size":fs,
        "font-weight":parseInt(cs.fontWeight, 10) >= 600 ? 700 : 400, fill:solid(cs.color) || "#1a1a24",
        textLength:(L.right-L.left).toFixed(1), lengthAdjust:"spacingAndGlyphs"}, svg).textContent = up ? L.text.toUpperCase() : L.text;
    });
  }
  host.parentNode.removeChild(host);
  return svg;
}

function savePng(svg, name){
  var imgs = Array.prototype.slice.call(svg.querySelectorAll("image"));
  return Promise.all(imgs.map(function(el){
    var href = el.getAttribute("href") || el.getAttribute("xlink:href");
    return href && href.indexOf("data:") !== 0 ? dataUri(href).then(function(d){
      if(d) el.setAttribute("href", d); else el.remove();
    }) : null;
  })).then(function(){
    var w = +svg.getAttribute("width"), h = +svg.getAttribute("height"), scale = 2;
    var src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg));
    return new Promise(function(ok, no){
      var im = new Image();
      im.onload = function(){
        var c = document.createElement("canvas");
        c.width = w * scale; c.height = h * scale;
        var g = c.getContext("2d");
        g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
        g.drawImage(im, 0, 0, c.width, c.height);
        c.toBlob(function(b){
          var a = document.createElement("a");
          a.href = URL.createObjectURL(b); a.download = name;
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function(){ URL.revokeObjectURL(a.href); }, 5000);
          ok();
        }, "image/png");
      };
      im.onerror = no;
      im.src = src;
    });
  });
}

/* rating tabs: intelligence, knowledge reliability, fields */
function rtCap(metric, n){
  if(metric === "score") return S.capScore.replace("{n}", n);
  return {omni:S.capOmni, acc:S.capAcc, hall:S.capHall}[metric] || S.capField;
}
function rtNote(metric){ return {omni:S.noteOmni, acc:S.noteAcc, hall:S.noteHall}[metric] || ""; }

function initRating(){
  var rt = document.querySelector("#eyai .rt");
  if(!rt || rt.getAttribute("data-on")) return;
  rt.setAttribute("data-on", "1");
  var chart = rt.parentNode, ol = chart.querySelector(".bars"), grid = chart.querySelector(".rt-grid"), legend = chart.querySelector(".legend"), cap = chart.querySelector(".rt-cap");
  var dateEl = chart.querySelector(".rt-date"), dateText = dateEl ? dateEl.textContent : "";
  var note = rt.querySelector(".rt-note"), colors = {};
  try { colors = JSON.parse(rt.getAttribute("data-colors")); } catch(e){}
  var tab = "score", metric = "score", tabNote = note.textContent, shown = null;

  function render(d){
    var pct = metric==="acc" || metric==="hall", asc = metric==="hall";
    var list = (metric==="score" ? d.models.map(function(m){ return {name:m.name, creator:m.creator, effort:m.effort, v:m.score}; })
      : (d.bench||[]).filter(function(m){ return m[metric]!=null; }).map(function(m){ return {name:m.name, creator:m.creator, effort:m.effort, v:m[metric]}; }))
      .sort(function(a,b){ return asc ? a.v-b.v : b.v-a.v; }).slice(0, 30);
    // Zero line sits above the bottom when some values are negative; bars below it hang down.
    shown = list;
    var vals = list.map(function(m){ return m.v; }), pos = Math.max(0, Math.max.apply(0, vals)), neg = Math.max(0, -Math.min.apply(0, vals));
    var hi = scaleTop(pos, niceStep(pos + neg) || 1);
    if(pos <= 100 && hi > 100) hi = 100;
    var pad = neg ? (pos + neg)*0.09 : 0, max = (hi + neg + pad) || 1, seen = {}, leg = [];
    ol.style.setProperty("--z", ((neg + pad)/max*100).toFixed(2)+"%");
    if(grid) grid.innerHTML = scaleTicks(pos, neg + pad).map(function(v){
      var y = ((neg + pad + v)/max*100);
      return (!v && !neg) || y < -0.5 || y > 100.5 ? "" :
        '<i class="'+(v ? "" : "z")+'" style="--g:'+y.toFixed(2)+'%"><b>'+(Math.round(v)+(pct ? "%" : ""))+'</b></i>';
    }).join("");
    ol.innerHTML = list.map(function(m, i){
      var c = colorFrom(colors, m.creator), f = logoFile(m.creator), w = Math.max(m.v ? 2 : 0.6, Math.abs(m.v)/max*100).toFixed(2);
      m.c = c; m.file = f;
      var name = esc(m.name + (m.effort ? " ("+m.effort+")" : "")), r = Math.round(m.v), val = (r<0 ? "−" : "") + Math.abs(r) + (pct ? "%" : "");
      if(!seen[m.creator]){ seen[m.creator] = 1; leg.push('<span><i style="background:'+c+'"></i>'+esc(m.creator)+'</span>'); }
      var lo = f ? '<img src="'+BASE+'logos/'+f+'" width="20" height="20" alt="">' : '<b class="lgl" style="--c:'+c+'">'+esc(m.creator.charAt(0).toUpperCase())+'</b>';
      return '<li class="bar'+(m.v<0 ? " neg" : "")+'" title="'+name+' · '+esc(m.creator)+' · '+val+'"><span class="i">'+(i+1)+'</span><span class="lo">'+lo+'</span>'+
        '<span class="n"><span>'+name+'</span><small>'+esc(m.creator)+'</small></span><span class="t"><span class="f'+(w<14 || m.v<0 ? " sm" : "")+'" style="--c:'+c+';--w:'+w+'%"><em>'+val+'</em></span></span></li>';
    }).join("");
    legend.innerHTML = leg.join("");
    cap.textContent = rtCap(metric, list.length);
    note.textContent = rtNote(metric) || tabNote;
    if(dateEl) dateEl.textContent = tab==="know" ? (S.knowledgeNote || d.knowledge_note || dateText) : dateText;
  }
  var main = chart.querySelector(".rt-main"), value = chart.querySelector(".rt-value");
  function show(){
    var subs = rt.querySelectorAll(".rt-subs");
    for(var i=0;i<subs.length;i++) subs[i].hidden = subs[i].getAttribute("data-for")!==tab;
    if(value){ value.hidden = tab!=="value"; main.hidden = tab==="value"; }
    if(tab==="value"){ note.textContent = tabNote; window.dispatchEvent(new Event("resize")); return; }
    loadData().then(function(d){ LOGOS = d.logos || LOGOS; render(d); }).catch(function(){});
  }
  rt.addEventListener("click", function(e){
    var b = e.target.closest ? e.target.closest("button") : null;
    if(!b) return;
    if(b.classList.contains("rt-dl")){
      var busy = b.innerHTML;   // keeps the icon
      b.textContent = S.preparing; b.disabled = true;
      var cmp = value && !value.hidden ? value.querySelector(".cmp") : null;
      // A phone's own drawing leaves the names outside the chart, so the picture is drawn anew at full width.
      var plot = !cmp ? null : cmp._picture && phone() ? cmp._picture() : cmp.querySelector(".cmp-plot svg");
      var cn = plot && value.querySelector(".cmp-note");   // the open tab's own explanation, not the hover hint
      var desc = plot ? (cn ? cn.textContent : note.textContent) : secLead(chart);
      var be = plot && value.querySelector(".cmp-best");
      var svg = plot ? framed(plot, S.valueTitle, desc, be ? be.textContent : "")
        : (shown ? ratingSvg(shown, cap.textContent, metric === "acc" || metric === "hall", colors, desc) : null);
      var done = function(){ b.innerHTML = busy; b.disabled = false; };
      if(svg) savePng(svg, "ey-ai-guide-" + (plot ? "value" : metric) + ".png").then(done, done); else done();
      return;
    }
    var g = b.parentNode;
    for(var i=0;i<g.children.length;i++) g.children[i].classList.toggle("on", g.children[i]===b);
    reveal(b);
    if(b.getAttribute("data-rt")){
      tab = b.getAttribute("data-rt"); tabNote = b.getAttribute("data-note");
      var s = rt.querySelector('.rt-subs[data-for="'+tab+'"] .on');
      metric = s ? s.getAttribute("data-m") : tab;
    }
    if(b.getAttribute("data-m")) metric = b.getAttribute("data-m");
    show();
  });
  show();   // the page ships the bars as HTML; this also hands the numbers to the picture export
}

/* phones: the rating list starts collapsed */
function initMore(){
  var btn = document.querySelector("#eyai .rt-more");
  if(!btn || btn.getAttribute("data-on")) return;
  btn.setAttribute("data-on", "1");
  var ol = btn.parentNode.querySelector(".bars");
  function label(){ var n = ol.children.length; btn.hidden = n <= 10; btn.textContent = ol.classList.contains("cut") ? S.showAll + n : S.collapse; }
  btn.addEventListener("click", function(){ ol.classList.toggle("cut"); label(); });
  new MutationObserver(label).observe(ol, {childList:true});
  label();
}

/* tabs for the subscription tables */
function initPlans(){
  var boxes = document.querySelectorAll("#eyai .pl-box");
  for(var n=0;n<boxes.length;n++) (function(box){
    if(box.getAttribute("data-on")) return;
    box.setAttribute("data-on", "1");
    var bar = box.querySelector(".pl-tabs");
    var dl = bar.querySelector(".pl-dl");
    var open = box.querySelector(":scope > .pl-panel:not([hidden])");
    if(dl) dl.hidden = !(open && open.querySelector("table.pl"));
    bar.addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("button") : null;
      if(!b) return;
      var btns = bar.querySelectorAll("button:not(.pl-dl)"), panels = box.querySelectorAll(":scope > .pl-panel"), i;
      if(b === dl){
        // The open tab's table as a picture: its name on top, its footnote and the guide's credit around it.
        for(i=0;i<btns.length;i++) if(btns[i].classList.contains("on")) break;
        var table = panels[i] && panels[i].querySelector("table.pl"), cap = panels[i] && panels[i].querySelector(".src");
        if(!table) return;
        var busy = dl.innerHTML, done = function(){ dl.innerHTML = busy; dl.disabled = false; };
        dl.textContent = S.preparing; dl.disabled = true;
        savePng(framed(tableSvg(table), table.getAttribute("data-title") || btns[i].textContent, "", cap ? cap.textContent : "", S.credit2), "ey-ai-guide-plans-" + i + ".png").then(done, done);
        return;
      }
      var k = Array.prototype.indexOf.call(btns, b);
      for(i=0;i<btns.length;i++){ btns[i].classList.toggle("on", i===k); panels[i].hidden = i!==k; }
      reveal(b);
      if(dl) dl.hidden = !panels[k].querySelector("table.pl");
    });
  })(boxes[n]);
}

function initCompare(){
  var box = document.querySelector("#eyai .cmp");
  if(!box || box.getAttribute("data-on") || !window.fetch) return;
  box.setAttribute("data-on", "1");
  var plot = box.querySelector(".cmp-plot");
  loadData().then(function(d){ setupCompare(box, d); })
    .catch(function(){ empty(plot, S.noData); });
}

function setupCompare(box, d){
  var colors = {}; try { colors = JSON.parse(box.getAttribute("data-colors")); } catch(e){}
  function colorOf(creator){ var k = creator.toLowerCase(); for(var n in colors) if(k.indexOf(n)>=0) return colors[n]; return "#9a9aa6"; }
  LOGOS = d.logos || {};
  var rows = (d.variants || []).map(function(v){ v.c = colorOf(v.creator); v.eo = effortOrder(v.effort); return v; });
  var fams = {};
  rows.forEach(function(r){
    var f = fams[r.family] || (fams[r.family] = {name:r.family, creator:r.creator, c:r.c, best:r});
    if(r.score>f.best.score || (r.score===f.best.score && r.eo<f.best.eo)) f.best = r;   // equal scores: the lower level
  });
  var defaults = (d["default"] || []).filter(function(n){ return fams[n]; }), sel = {}, allEff = true, logX = true, pareto = true, setBtn = box.querySelector(".cmp-set");
  defaults.forEach(function(n){ sel[n] = 1; });
  var plot = box.querySelector(".cmp-plot"), note = box.querySelector(".cmp-note"), subs = box.querySelector(".cmp-subs"), bestEl = box.querySelector(".cmp-best");
  var ctl = box.querySelector(".cmp-ctl"), par = box.querySelector(".cmp-par input");
  var list = box.querySelector(".cmp-list"), q = box.querySelector(".cmp-q"), count = box.querySelector(".cmp-count"), eff = box.querySelector(".cmp-eff input");
  var tab = box.querySelector(".cmp-tabs .on").getAttribute("data-tab"), subOf = {}, barOf = {};
  [].forEach.call(box.querySelectorAll(".cmp-tabs [data-k]"), function(b){ barOf[b.getAttribute("data-tab")] = b.getAttribute("data-k"); });
  [].forEach.call(subs.querySelectorAll("button.on"), function(b){ subOf[b.getAttribute("data-for")] = b.getAttribute("data-sub"); });
  var on = box.querySelector(".cmp-price .on"), price = on ? on.getAttribute("data-price") : "api", tier = on && on.getAttribute("data-tier") || "basic", plans = d.subs || {}, tabNote = note.textContent;
  var priceEl = box.querySelector(".cmp-price"), tierEl = box.querySelector(".cmp-tier");

  // Cost of a task inside a subscription: API cost × the plan's share of the API price.
  function priced(rows){
    if(tab!=="cost" || price!=="sub") return rows;
    return rows.map(function(r){
      var p = (plans[r.family] || {})[tier], o = {};
      for(var x in r) o[x] = r[x];
      o.sub = true;
      if(p && p[1]) o.planName = planName(p);
      if(p && p[0]!=null){ o.cost = r.cost*p[0]; o.plan = p[1]; }
      else { o.api = true; o.plan = p ? p[1] : ""; }
      return o;
    });
  }

  function metric(){ return subOf[tab] || barOf[tab] || tab; }
  function visible(){ return rows.filter(function(r){ return sel[r.family] && (allEff || fams[r.family].best===r); }); }
  function renderList(){
    var text = q.value.trim().toLowerCase(), groups = {}, order = [];
    Object.keys(fams).map(function(n){ return fams[n]; }).sort(function(a,b){ return b.best.score-a.best.score; }).forEach(function(f){
      if(text && (f.name+" "+f.creator).toLowerCase().indexOf(text)<0) return;
      if(!groups[f.creator]){ groups[f.creator] = []; order.push(f.creator); }
      groups[f.creator].push(f);
    });
    list.innerHTML = order.map(function(c){
      var lf = logoFile(c), lg = lf ? '<img src="'+BASE+'logos/'+lf+'" alt="">' : '<i class="lgd" style="background:'+groups[c][0].c+'"></i>';
      return '<div class="cmp-grp"><span>'+lg+esc(c)+'</span>'+groups[c].map(function(f){
        // A model with no figure for the open tab stays in the list, greyed, so a click that draws nothing is explained.
        var na = !rows.some(function(r){ return r.family===f.name && r[metric()]!=null; });
        return '<label'+(na ? ' class="na"' : '')+'><input type="checkbox" data-f="'+esc(f.name)+'"'+(sel[f.name]?" checked":"")+'><i style="background:'+f.c+'"></i><em>'+esc(f.name)+'</em><small>'+(na ? S.noFigure : fmt("score", f.best.score))+'</small></label>';
      }).join("")+'</div>';
    }).join("") || '<p class="cmp-empty">'+S.nothing+'</p>';
    counted();
  }
  function counted(){
    var t = Object.keys(sel).length+S.of+Object.keys(fams).length, n = setBtn && setBtn.querySelector(".cmp-n");
    count.textContent = t; if(n) n.textContent = t;
  }
  function paint(target, mob){
    var sub = subOf[tab] || barOf[tab], vis = priced(visible());
    if(sub) return (mob ? flatBars : columns)(target, vis, sub);
    return scatter(target, vis, tab, {log:logX, pareto:pareto, mob:mob, label: tab==="cost" && price==="sub" ? S.subCost : null});
  }
  // The chart as on a wide screen, for the downloaded picture.
  box._picture = function(){
    var host = document.createElement("div");
    host.className = "cmp-plot"; host.style.cssText = "position:absolute;left:-9999px;top:0;width:960px";
    box.appendChild(host); paint(host, false);
    var svg = host.querySelector("svg");
    box.removeChild(host);
    return svg;
  };
  function draw(){
    var sub = subOf[tab] || barOf[tab], bars = !!sub, mob = phone();
    box.classList.toggle("mob", mob);
    [].forEach.call(subs.children, function(b){ b.hidden = b.getAttribute("data-for")!==tab; });
    subs.hidden = !subOf[tab];
    if(ctl) ctl.hidden = bars;
    if(priceEl) priceEl.hidden = tab!=="cost";
    if(tierEl) tierEl.hidden = tab!=="cost" || price!=="sub";
    note.textContent = tab==="cost" && price==="sub" ? subNote() : tabNote;
    if(bestEl) bestEl.innerHTML = "";
    var best = paint(plot, mob);
    if(bars) return;
    // The models on the frontier, cheapest first: easier to read than the crowded chart.
    if(bestEl && pareto && best.length) bestEl.innerHTML = S.bestCost + best.filter(function(m, i){
      return best.map(function(x){ return x.family; }).indexOf(m.family)===i;
    }).map(function(m){ return "<b>"+esc(m.family)+"</b>"; }).join(" \u2192 ");
  }
  // Which plans the prices are for: at $500 a maker without such a plan is shown at its dearest one.
  function subNote(){
    var seen = [], vol = tier!=="basic" && note.getAttribute("data-vol-note");
    visible().forEach(function(r){
      var p = (plans[r.family] || {})[tier], n = p && p[0]!=null && p[1] ? planName(p) : null;
      if(n && seen.indexOf(n)<0) seen.push(n);
    });
    return note.getAttribute("data-sub-note")+(seen.length ? " "+S.used+seen.join(", ")+"." : "")+(vol ? " "+vol : "");
  }
  box.addEventListener("click", function(e){
    var b = e.target.closest ? e.target.closest("button") : null;
    if(!b) return;
    if(b===setBtn) return b.setAttribute("aria-expanded", String(box.classList.toggle("open")));
    if(b.getAttribute("data-q")){
      sel = {};
      if(b.getAttribute("data-q")==="top") defaults.forEach(function(n){ sel[n] = 1; });
      renderList(); return draw();
    }
    var group = b.parentNode;
    var fr = b.getAttribute("data-for");   // sub-tabs of different tabs share one row
    for(var i=0;i<group.children.length;i++){
      var c = group.children[i];
      if(!fr || c.getAttribute("data-for")===fr) c.classList.toggle("on", c===b);
    }
    reveal(b);
    if(b.getAttribute("data-tab")){ tab = b.getAttribute("data-tab"); tabNote = b.getAttribute("data-note"); }
    if(b.getAttribute("data-sub")) subOf[b.getAttribute("data-for")] = b.getAttribute("data-sub");
    if(b.getAttribute("data-tab") || b.getAttribute("data-sub")) renderList();
    if(b.getAttribute("data-price")) price = b.getAttribute("data-price");
    if(b.getAttribute("data-tier")) tier = b.getAttribute("data-tier");
    draw();
  });
  list.addEventListener("change", function(e){
    var n = e.target.getAttribute("data-f");
    if(n==null) return;
    if(e.target.checked) sel[n] = 1; else delete sel[n];
    counted();
    draw();
  });
  q.addEventListener("input", renderList);
  eff.addEventListener("change", function(){ allEff = eff.checked; draw(); });
  if(par) par.addEventListener("change", function(){ pareto = par.checked; draw(); });
  var lin = box.querySelector(".cmp-lin input");   // the scale is logarithmic unless this is ticked
  if(lin){ lin.checked = false; lin.addEventListener("change", function(){ logX = !lin.checked; draw(); }); }
  document.addEventListener("pointerdown", function(e){ if(plot._clear && !plot.contains(e.target)) plot._clear(); });
  var w = plot.clientWidth, t;
  window.addEventListener("resize", function(){ clearTimeout(t); t = setTimeout(function(){ if(plot.clientWidth!==w){ w=plot.clientWidth; draw(); } }, 150); });
  renderList();
  draw();
}

function ready(){ var r = document.getElementById("eyai"); if(r) r.classList.remove("eyai-wait"); }

function refresh(){
  if(!window.fetch || !window.DOMParser) return ready();
  fetch(BASE+GUIDE,{cache:"no-cache"}).then(function(r){ if(!r.ok) throw 0; return r.text(); }).then(function(t){
    var doc = new DOMParser().parseFromString(t,"text/html");
    var fresh = doc.getElementById("eyai"), cur = document.getElementById("eyai");
    if(!fresh || !cur || fresh.getAttribute("data-v")===cur.getAttribute("data-v")) return ready();
    var st = doc.getElementById("eyai-style"), curSt = document.getElementById("eyai-style");
    if(st && curSt) curSt.textContent = st.textContent;
    cur.parentNode.replaceChild(document.importNode(fresh,true), cur);
    readI18n();
    bindToc();
    initCompare();
    initRating();
    initPlans();
    initMore();
    ready();
  }).catch(ready);
}

window.addEventListener("scroll", onScroll, {passive:true});
window.addEventListener("resize", onScroll);
bindToc();
initCompare();
initRating();
initPlans();
initMore();
refresh();
})();
