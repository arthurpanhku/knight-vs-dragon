// 骑士vs魔龙 (Knight vs Dragon) – browser client.
// Draws the map, reads the keyboard and shows menus, battles and dialogue.
// Every rule is decided by the server through /api/*; this file only renders
// the state it gets back. All text comes from i18n.py via the #strings tag.
// Written with AI assistance (Claude); reviewed and adjusted by the author.

"use strict";

const CSRF = document.querySelector('meta[name="csrf-token"]').content;
const L = JSON.parse(document.getElementById("strings").textContent);
const EQUIP_TYPES = Object.keys(L.slots);
const ELEMENT_COLORS = { fire: "#ff7a45", ice: "#7fdcff", thunder: "#ffd84a", venom: "#a5e04a", holy: "#fff3b0", none: "#ccc", shadow: "#b48aff" };
const KEYS = {
  ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right",
  w: "up", s: "down", a: "left", d: "right", W: "up", S: "down", A: "left", D: "right",
};

const $ = (id) => document.getElementById(id);
const canvas = $("map");
const ctx = canvas.getContext("2d");

let S = null;                 // latest public state from the server
let busy = false;             // one request at a time
let heldDir = null;
let lastStep = 0;
const heroDraw = { x: 0, y: 0 };
const images = { hero: loadImage("/sprite/hero.svg"), boss: null, npc: null };
let bossId = null, npcStage = null;

function t(key, params = {}) {
  let s = L.ui[key] || key;
  for (const [k, v] of Object.entries(params)) s = s.replace(`{${k}}`, v);
  return s;
}

function loadImage(src) {
  const img = new Image();
  img.src = src;
  return img;
}

function esc(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function chip(element, label) {
  const color = ELEMENT_COLORS[element] || "#ccc";
  return `<span class="chip" style="border-color:${color};color:${color}">${esc(label || L.elements[element] || element)}</span>`;
}

function statusChip(status, turns) {
  return `<span class="chip status">${esc(L.statuses[status])}${turns ? " " + turns : ""}</span>`;
}

// ------------------------------------------------------------------ API

async function api(path, body) {
  const opts = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": CSRF },
    body: JSON.stringify(body),
  };
  busy = true;
  try {
    const res = await fetch(path, opts);
    if (res.status === 401) { location.href = "/login"; return null; }
    const data = await res.json();
    if (data.state) setState(data.state);
    if (data.error) showMessage("⚠ " + data.error);
    if (data.ending) setTimeout(() => openEnding(data.ending), 600);
    return data;
  } catch (err) {
    showMessage("⚠ " + t("connection_lost"));
    return null;
  } finally {
    busy = false;
  }
}

function setState(state) {
  const firstLoad = S === null;
  const stageChanged = S && S.stage.id !== state.stage.id;
  S = state;
  if (firstLoad || stageChanged) {
    heroDraw.x = S.x; heroDraw.y = S.y;
    canvas.width = S.stage.width * TILE;
    canvas.height = S.stage.height * TILE;
    showStageTitle();
  }
  if (bossId !== S.stage.boss) { bossId = S.stage.boss; images.boss = loadImage(`/sprite/${bossId}.svg`); }
  if (npcStage !== S.stage.id) { npcStage = S.stage.id; images.npc = loadImage(`/sprite/npc_${npcStage}.svg`); }
  renderStatus();
  if (S.message) showMessage(S.message);
}

// ------------------------------------------------------------------ map

function drawMap(time) {
  if (!S) return;
  ctx.imageSmoothingEnabled = false;
  for (let y = 0; y < S.tiles.length; y++) {
    const row = S.tiles[y];
    for (let x = 0; x < row.length; x++) drawTile(ctx, row[x], x, y, S.stage.theme, time, images);
  }
  heroDraw.x += (S.x - heroDraw.x) * 0.35;
  heroDraw.y += (S.y - heroDraw.y) * 0.35;
  const hx = heroDraw.x * TILE, hy = heroDraw.y * TILE;
  ctx.fillStyle = "rgba(0,0,0,.25)";
  ctx.fillRect(hx + 6, hy + 27, 20, 4);
  if (images.hero.complete) {
    ctx.save();
    const bob = Math.sin(time / 250);
    if (S.facing === "left") {
      ctx.translate(hx + TILE, hy);
      ctx.scale(-1, 1);
      ctx.drawImage(images.hero, 0, -2 + bob, TILE, TILE);
    } else {
      ctx.drawImage(images.hero, hx, hy - 2 + bob, TILE, TILE);
    }
    ctx.restore();
  }
  if (S.stage.theme === "cave" || S.stage.theme === "castle") {
    const g = ctx.createRadialGradient(hx + 16, hy + 16, 60, hx + 16, hy + 16, 340);
    g.addColorStop(0, "rgba(0,0,0,0)");
    g.addColorStop(1, "rgba(0,0,0,.55)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
}

function loop(time) {
  drawMap(time);
  if (heldDir && !busy && time - lastStep > 130) {
    lastStep = time;
    step(heldDir);
  }
  requestAnimationFrame(loop);
}

function canWalk() {
  return S && !S.battle && !S.dialog && $("modal").classList.contains("hidden");
}

async function step(dir) {
  if (!canWalk() || busy) return;
  const data = await api("/api/move", { dir });
  if (!data || data.error) return;
  const ev = data.event;
  if (ev) heldDir = null;
  if (ev === "battle") openBattle();
  else if (ev === "dialog") openDialog();
  else if (ev === "shop") openShop("buy");
  else if (ev === "inn") openInn();
  else if (ev === "chest" || ev === "talk") flashMessage();
}

function showStageTitle() {
  const el = $("stage-title");
  el.textContent = `${t("stage_n", { n: S.stage.id })} · ${S.stage.name}`;
  el.style.opacity = 1;
  clearTimeout(showStageTitle.timer);
  showStageTitle.timer = setTimeout(() => (el.style.opacity = 0), 2600);
}

// ------------------------------------------------------------------ side panel

function pct(a, b) { return b ? Math.max(0, Math.min(100, (a / b) * 100)) : 100; }

function renderStatus() {
  const st = S.stats;
  $("hero-name").textContent = S.name;
  $("hero-level").textContent = `Lv ${S.level}`;
  $("hp-fill").style.width = pct(S.hp, st.maxhp) + "%";
  $("hp-fill").parentElement.classList.toggle("low", S.hp < st.maxhp * 0.25);
  $("mp-fill").style.width = pct(S.mp, st.maxmp) + "%";
  $("exp-fill").style.width = (S.exp_next ? pct(S.exp, S.exp_next) : 100) + "%";
  $("hp-text").textContent = `${S.hp}/${st.maxhp}`;
  $("mp-text").textContent = `${S.mp}/${st.maxmp}`;
  $("exp-text").textContent = S.exp_next ? `${S.exp}/${S.exp_next}` : "MAX";
  $("gold").textContent = S.gold.toLocaleString();
  $("stats").innerHTML = ["atk", "def", "spi", "spd", "luk"]
    .map((k) => `<div><dt>${esc(L.stats[k])}</dt><dd>${st[k]}</dd></div>`).join("") +
    `<div><dt>${esc(t("place"))}</dt><dd>${esc(S.stage.name)}</dd></div>`;
  let chips = "";
  if (S.attack_element) chips += `${esc(t("attack_element"))} ${chip(S.attack_element)} `;
  if (S.battle) for (const [s, n] of Object.entries(S.battle.hero_status)) chips += statusChip(s, n);
  $("hero-chips").innerHTML = chips;
}

function showMessage(text) { $("message").textContent = text; }

function flashMessage() {
  $("message").animate([{ background: "#5a4a10" }, { background: "transparent" }], { duration: 900 });
}

// ------------------------------------------------------------------ battle

function openBattle() {
  const b = S.battle;
  $("battle").classList.remove("hidden");
  document.querySelector(".canvas-box").classList.add("battling");
  $("battle-field").className = "battle-field " + S.stage.theme;
  const enemy = document.querySelector(".enemy");
  enemy.className = "enemy" + (b.boss ? " boss" : "");
  $("enemy-img").src = `/sprite/${b.monster}.svg`;
  $("enemy-name").textContent = `${b.name}  Lv${b.level}`;
  updateEnemy();
  $("battle-log").innerHTML = "";
  b.log.forEach(addLog);
  if (b.over) battleOverCommands(); else mainCommands();
}

function updateEnemy() {
  const b = S.battle;
  $("enemy-hp-fill").style.width = pct(b.hp, b.maxhp) + "%";
  let html = "";
  if (b.weak.length) html += `<span class="chip-label">${esc(t("weak"))}</span>` + b.weak.map((e) => chip(e)).join("");
  if (b.resist.length) html += `<span class="chip-label">${esc(t("resist"))}</span>` + b.resist.map((e) => chip(e)).join("");
  for (const [s, n] of Object.entries(b.enemy_status)) html += statusChip(s, n);
  $("enemy-info").innerHTML = html;
  renderStatus();
}

function addLog(line) {
  const p = document.createElement("p");
  p.textContent = line;
  $("battle-log").appendChild(p);
  $("battle-log").scrollTop = 1e6;
}

function setCommands(buttons) {
  const box = $("battle-cmds");
  box.innerHTML = "";
  for (const b of buttons) {
    const el = document.createElement("button");
    el.className = "btn" + (b.cls ? " " + b.cls : "");
    el.innerHTML = b.html;
    el.disabled = !!b.disabled;
    el.addEventListener("click", b.onClick);
    box.appendChild(el);
  }
}

function mainCommands() {
  const el = S.attack_element;
  setCommands([
    { html: `⚔ ${esc(t("attack"))} ${el ? chip(el) : ""}<small>A</small>`, onClick: () => act("attack") },
    { html: `✦ ${esc(t("magic"))} <small>M</small>`, onClick: magicCommands },
    { html: `🎒 ${esc(t("items"))} <small>I</small>`, onClick: itemCommands },
    { html: `🛡 ${esc(t("defend"))} <small>D</small>`, onClick: () => act("defend") },
    { html: `💨 ${esc(t("flee"))} <small>F</small>`, onClick: () => act("flee"), disabled: S.battle.boss },
  ]);
}

function isWeak(element) {
  if (!S.battle || !element) return false;
  return element === "weakness" ? S.battle.weak.length > 0 : S.battle.weak.includes(element);
}

function magicCommands() {
  const list = S.spells.map((sp) => ({
    html: `${isWeak(sp.element) ? "★ " : ""}${esc(sp.name)} ${sp.element ? chip(sp.element) : ""}<small>${sp.mp} MP</small>`,
    cls: isWeak(sp.element) ? "good" : "",
    disabled: S.mp < sp.mp,
    onClick: () => act("magic", sp.id),
  }));
  setCommands([...list, { html: "↩ " + esc(t("back")), onClick: mainCommands }]);
}

function itemCommands() {
  const list = S.inventory.filter((it) => it.battle).map((it) => ({
    html: `${isWeak(it.element) ? "★ " : ""}${esc(it.name)} ${it.element ? chip(it.element) : ""}<small>×${it.qty}</small>`,
    cls: isWeak(it.element) ? "good" : "",
    onClick: () => act("item", it.id),
  }));
  if (!list.length) list.push({ html: esc(t("no_usable")), disabled: true, onClick: () => {} });
  setCommands([...list, { html: "↩ " + esc(t("back")), onClick: mainCommands }]);
}

async function act(action, target) {
  if (busy || !S.battle || S.battle.over) return;
  const beforeEnemy = S.battle.hp, beforeHero = S.hp;
  setCommands([{ html: "……", disabled: true, onClick: () => {} }]);
  const data = await api("/api/battle", { action, target });
  if (!data || data.error) { if (S.battle) mainCommands(); return; }
  for (const line of data.log || []) {
    addLog(line);
    await new Promise((r) => setTimeout(r, 200));
  }
  const enemy = document.querySelector(".enemy");
  if (S.battle.hp < beforeEnemy) {
    enemy.classList.remove("hit"); void enemy.offsetWidth; enemy.classList.add("hit");
    setTimeout(() => enemy.classList.remove("hit"), 400);
  }
  if (S.hp < beforeHero) {
    const box = $("battle");
    box.classList.remove("flash"); void box.offsetWidth; box.classList.add("flash");
  }
  updateEnemy();
  if (S.battle.over) {
    if (S.battle.over === "win") enemy.classList.add("dead");
    battleOverCommands();
  } else {
    mainCommands();
  }
}

function battleOverCommands() {
  const key = { win: "win_continue", lose: "lose_continue", fled: "fled_continue" }[S.battle.over];
  setCommands([{ html: esc(t(key)), onClick: closeBattle }]);
}

async function closeBattle() {
  const data = await api("/api/battle/end", {});
  if (!data || data.error) return;
  $("battle").classList.add("hidden");
  document.querySelector(".canvas-box").classList.remove("battling");
  heroDraw.x = S.x; heroDraw.y = S.y;
  if (S.dialog) openDialog();
}

// ------------------------------------------------------------------ story dialogue

let dialogPage = 0;

function openDialog() {
  const d = S.dialog;
  if (!d) return;
  heldDir = null;
  dialogPage = 0;
  $("dialog").classList.remove("hidden");
  $("dialog-speaker").textContent = d.speaker;
  const portrait = { dragon_offer: "demon_dragon", dragon_defeated: "demon_dragon", dragon_truth: "demon_dragon",
                     elder_reveal: "elder_true" }[d.id];
  $("dialog-img").src = `/sprite/${portrait}.svg`;
  renderDialogPage();
}

function renderDialogPage() {
  const d = S.dialog;
  $("dialog-text").textContent = d.pages[dialogPage];
  const box = $("dialog-options");
  box.innerHTML = "";
  if (dialogPage < d.pages.length - 1) {
    const next = document.createElement("button");
    next.className = "btn";
    next.textContent = t("more");
    next.addEventListener("click", () => { dialogPage++; renderDialogPage(); });
    box.appendChild(next);
    return;
  }
  d.options.forEach((o, i) => {
    const b = document.createElement("button");
    b.className = "btn option" + (o.id === "listen" ? " secret" : "");
    b.textContent = `${i + 1}. ${o.label}`;
    b.addEventListener("click", () => choose(o.id));
    box.appendChild(b);
  });
}

async function choose(option) {
  if (busy) return;
  const data = await api("/api/choose", { option });
  if (!data || data.error) return;
  $("dialog").classList.add("hidden");
  if (S.dialog) openDialog();
  else if (S.battle) openBattle();
}

// ------------------------------------------------------------------ modals

function openModal(title, html) {
  $("modal-title").textContent = title;
  $("modal-body").innerHTML = html;
  $("modal").classList.remove("hidden");
  heldDir = null;
}

function closeModal() { $("modal").classList.add("hidden"); }

function statText(stats) {
  return Object.entries(stats || {}).map(([k, v]) => `${L.stats[k] || k}${v >= 0 ? "+" : ""}${v}`).join("  ");
}

function diffText(item) {
  if (!EQUIP_TYPES.includes(item.type)) return "";
  const cur = S.equipment[item.type];
  const curStats = cur ? cur.stats : {};
  const keys = new Set([...Object.keys(item.stats), ...Object.keys(curStats)]);
  const parts = [];
  for (const k of keys) {
    const d = (item.stats[k] || 0) - (curStats[k] || 0);
    if (d) parts.push(`<span class="${d > 0 ? "up" : "down"}">${esc(L.stats[k])}${d > 0 ? "▲" : "▼"}${Math.abs(d)}</span>`);
  }
  return parts.length ? parts.join(" ") : `<span class="desc">${esc(t("same_as_current"))}</span>`;
}

function itemRow(item, actions) {
  const equipLine = EQUIP_TYPES.includes(item.type) ? `<div class="desc">${esc(statText(item.stats))}　${diffText(item)}</div>` : "";
  return `<li><div><span class="name">${esc(item.name)}</span>${item.qty ? ` ×${item.qty}` : ""}
            <span class="tag">${esc(L.types[item.type] || "")}</span>${item.element ? chip(item.element) : ""}
            <div class="desc">${esc(item.desc)}</div>${equipLine}</div>
          <div class="acts">${actions}</div></li>`;
}

function openItems() {
  const rows = S.inventory.map((it) => {
    let acts = "";
    if (it.field) acts += `<button class="btn small" data-use="${it.id}">${esc(it.read ? t("read") : t("use"))}</button>`;
    if (EQUIP_TYPES.includes(it.type)) acts += `<button class="btn small" data-equip="${it.id}">${esc(t("equip"))}</button>`;
    return itemRow(it, acts);
  });
  openModal("🎒 " + t("items"), rows.length ? `<ul class="list">${rows.join("")}</ul>` : `<p class="hint">${esc(t("bag_empty"))}</p>`);
  openModal.kind = "items";
}

function openEquip() {
  const slots = EQUIP_TYPES.map((slot) => {
    const it = S.equipment[slot];
    return `<li><div><span class="tag">${esc(L.slots[slot])}</span>
              <span class="name">${it ? esc(it.name) : "—"}</span>${it && it.element ? chip(it.element) : ""}
              <div class="desc">${it ? esc(statText(it.stats)) : ""}</div></div>
            <div class="acts">${it ? `<button class="btn small" data-unequip="${slot}">${esc(t("unequip"))}</button>` : ""}</div></li>`;
  }).join("");
  const spare = S.inventory.filter((it) => EQUIP_TYPES.includes(it.type))
    .map((it) => itemRow(it, `<button class="btn small" data-equip="${it.id}">${esc(t("equip"))}</button>`)).join("");
  const st = S.stats;
  const bonus = Object.keys(S.bonus).length ? `<p class="desc">${esc(t("seed_bonus"))}: ${esc(statText(S.bonus))}</p>` : "";
  const statLine = Object.keys(L.stats).map((k) => `${esc(L.stats[k])} ${st[k]}`).join("　");
  openModal("🛡 " + t("equip"), `<p>${statLine}</p>${bonus}<ul class="list">${slots}</ul>
    <h2 style="margin-top:14px">${esc(t("spare_gear"))}</h2>
    ${spare ? `<ul class="list">${spare}</ul>` : `<p class="hint">${esc(t("no_spare"))}</p>`}`);
  openModal.kind = "equip";
}

function openMagic() {
  const rows = S.spells.map((sp) => {
    const act = sp.field ? `<button class="btn small" data-cast="${sp.id}" ${S.mp < sp.mp ? "disabled" : ""}>${esc(t("use"))}</button>` : "";
    return `<li><div><span class="name">${esc(sp.name)}</span>
              <span class="tag">${esc(L.kinds[sp.kind])} · ${sp.mp} MP · Lv${sp.level}</span>${sp.element ? chip(sp.element) : ""}
              <div class="desc">${esc(sp.desc)}</div></div><div class="acts">${act}</div></li>`;
  }).join("");
  openModal("✦ " + t("magic"), `<ul class="list">${rows}</ul><p class="hint">${esc(t("learn_hint"))}</p>`);
}

function openShop(tab = "buy") {
  if (!S.shop) return;
  let body = `<div class="tabs">
      <button class="btn ${tab === "buy" ? "active" : ""}" data-shoptab="buy">${esc(t("buy"))}</button>
      <button class="btn ${tab === "sell" ? "active" : ""}" data-shoptab="sell">${esc(t("sell"))}</button>
      <span style="margin-left:auto;color:var(--gold)">💰 ${S.gold.toLocaleString()} G</span></div>`;
  if (tab === "buy") {
    body += `<ul class="list">${S.shop.map((it) => itemRow(it,
      `<input type="number" min="1" max="99" value="1" id="qty-${it.id}" aria-label="${esc(t("qty"))}">
       <button class="btn small" data-buy="${it.id}" ${S.gold < it.price ? "disabled" : ""}>${it.price} G</button>`)).join("")}</ul>`;
  } else {
    const rows = S.inventory.filter((it) => it.type !== "key")
      .map((it) => itemRow(it, `<button class="btn small" data-sell="${it.id}">${esc(t("sell_for", { p: it.sell }))}</button>`));
    body += rows.length ? `<ul class="list">${rows.join("")}</ul>` : `<p class="hint">${esc(t("nothing_to_sell"))}</p>`;
  }
  openModal("🏪 " + t("shop_title", { v: S.stage.village }), body);
}

function openInn() {
  openModal("🛏 " + t("inn_title", { v: S.stage.village }), `
    <p>${esc(t("inn_text", { p: S.stage.inn_price }))}</p>
    <p class="hint">HP ${S.hp}/${S.stats.maxhp}　MP ${S.mp}/${S.stats.maxmp}</p>
    <button class="btn primary" data-inn="1" ${S.gold < S.stage.inn_price ? "disabled" : ""}>${esc(t("stay"))}</button>
    <button class="btn" data-close="1">${esc(t("leave"))}</button>`);
}

async function openSlots(mode) {
  const data = await api("/api/saves");
  if (!data) return;
  const rows = data.saves.map((s) => {
    const info = s.empty ? `<span class="hint">${esc(t("empty"))}</span>`
      : `${esc(s.hero_name)} · Lv ${s.level} · ${esc(s.stage_name)}<div class="desc">${esc(s.saved_at)} UTC</div>`;
    const btn = mode === "save"
      ? `<button class="btn small" data-save="${s.slot}" ${S.battle || S.dialog ? "disabled" : ""}>${esc(t("save"))}</button>`
      : `<button class="btn small" data-load="${s.slot}" ${s.empty ? "disabled" : ""}>${esc(t("load"))}</button>`;
    return `<li><div><span class="tag">${esc(t("slot"))} ${s.slot}</span> ${info}</div><div class="acts">${btn}</div></li>`;
  }).join("");
  openModal(mode === "save" ? "💾 " + t("save_title") : "📂 " + t("load_title"), `<ul class="list">${rows}</ul>`);
}

function openHelp() {
  const chart = ["fire", "ice", "thunder", "venom", "holy"].map((e) =>
    `<li>${chip(e)} → ${statusChip({ fire: "burn", ice: "freeze", thunder: "stun", venom: "poison", holy: "confuse" }[e])}</li>`).join("");
  openModal("📖 " + t("help_title"), L.help + `<h2>${esc(t("element_chart"))}</h2><ul class="element-chart">${chart}</ul>`);
}

function openEnding(e) {
  openModal("🎬 " + t("ending_unlocked"), `<div class="ending">
    <div class="ending-no">${esc(e.hidden ? t("hidden_ending") : t("ending_n", { n: e.no }))}</div>
    <h1 class="ending-big">${esc(e.title)}</h1>
    <p>${esc(e.text)}</p>
    <div class="actions">
      <button class="btn" data-close="1">${esc(t("keep_playing"))}</button>
      <a class="btn primary" href="/">${esc(t("to_title"))}</a>
    </div></div>`);
}

$("modal-body").addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b || b.disabled || busy) return;
  const d = b.dataset;
  if (d.close) return closeModal();
  if (d.shoptab) return openShop(d.shoptab);
  if (d.use) { await api("/api/use", { item: d.use }); return openItems(); }
  if (d.equip) {
    const back = openModal.kind === "equip" ? openEquip : openItems;
    await api("/api/equip", { item: d.equip });
    return back();
  }
  if (d.unequip) { await api("/api/unequip", { slot: d.unequip }); return openEquip(); }
  if (d.cast) { await api("/api/cast", { spell: d.cast }); return openMagic(); }
  if (d.buy) {
    const qty = parseInt($(`qty-${d.buy}`).value, 10) || 1;
    await api("/api/buy", { item: d.buy, qty });
    return openShop("buy");
  }
  if (d.sell) { await api("/api/sell", { item: d.sell, qty: 1 }); return openShop("sell"); }
  if (d.inn) { const r = await api("/api/inn", {}); if (r && !r.error) closeModal(); return; }
  if (d.save) { await api("/api/save", { slot: Number(d.save) }); return openSlots("save"); }
  if (d.load) {
    if (!confirm(t("confirm_load"))) return;
    const r = await api("/api/load", { slot: Number(d.load) });
    if (r && !r.error) {
      closeModal();
      heroDraw.x = S.x; heroDraw.y = S.y;
      showStageTitle();
      $("battle").classList.add("hidden");
      $("dialog").classList.add("hidden");
      if (S.battle) openBattle();
      if (S.dialog) openDialog();
    }
  }
});

$("modal-close").addEventListener("click", closeModal);
$("modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });

const MENUS = { items: openItems, equip: openEquip, magic: openMagic, save: () => openSlots("save"),
                load: () => openSlots("load"), help: openHelp };
document.querySelectorAll("[data-menu]").forEach((b) =>
  b.addEventListener("click", () => {
    if ((!S.battle && !S.dialog) || b.dataset.menu === "help") MENUS[b.dataset.menu]();
  }));

// ------------------------------------------------------------------ input

document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (e.key === "Escape") return closeModal();
  if (!S) return;
  if (S.dialog && !$("dialog").classList.contains("hidden")) {
    const d = S.dialog;
    if (dialogPage < d.pages.length - 1 && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault(); dialogPage++; renderDialogPage();
    } else if (dialogPage === d.pages.length - 1 && /^[1-9]$/.test(e.key) && d.options[e.key - 1]) {
      choose(d.options[e.key - 1].id);
    }
    return;
  }
  if (S.battle && !S.battle.over && !busy) {
    const k = e.key.toLowerCase();
    if (k === "a") act("attack");
    else if (k === "d") act("defend");
    else if (k === "f" && !S.battle.boss) act("flee");
    else if (k === "m") magicCommands();
    else if (k === "i") itemCommands();
    return;
  }
  if (S.battle && S.battle.over && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); closeBattle(); return; }
  if (KEYS[e.key]) {
    e.preventDefault();
    if (canWalk()) {
      heldDir = KEYS[e.key];
      if (!e.repeat && !busy) { lastStep = performance.now(); step(heldDir); }
    }
    return;
  }
  if (!canWalk()) return;
  const k = e.key.toLowerCase();
  if (k === "i") openItems();
  else if (k === "e") openEquip();
  else if (k === "m") openMagic();
  else if (k === "h") openHelp();
});

document.addEventListener("keyup", (e) => { if (KEYS[e.key] === heldDir) heldDir = null; });
window.addEventListener("blur", () => (heldDir = null));

document.querySelectorAll(".dpad button").forEach((b) => {
  const start = (e) => {
    e.preventDefault();
    if (!canWalk()) return;
    heldDir = b.dataset.dir;
    if (!busy) { lastStep = performance.now(); step(heldDir); }
  };
  const stop = () => (heldDir = null);
  b.addEventListener("pointerdown", start);
  b.addEventListener("pointerup", stop);
  b.addEventListener("pointerleave", stop);
});

// ------------------------------------------------------------------ boot

(async function boot() {
  const data = await api("/api/state");
  if (!data || !S) return;
  if (S.battle) openBattle();
  else if (S.dialog) openDialog();
  requestAnimationFrame(loop);
})();
