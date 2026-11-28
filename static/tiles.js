// Procedural pixel-art tiles drawn on <canvas>, one palette per stage theme.
// No image files needed: every tile is a few rectangles plus a deterministic
// "noise" so grass and sand don't look flat.
// Written with AI assistance (Claude).

const TILE = 32;

const THEMES = {
  plains:  { ground: "#6abe30", ground2: "#5aa526", road: "#d9b98a", road2: "#c9a674", rock: "#7d7d86", rock2: "#5b5b63",
             tree: "#2f8a3a", tree2: "#1f6a2a", trunk: "#6b4423", water: "#3b7dd8", water2: "#6aa8f0", treeKind: "round" },
  forest:  { ground: "#3f8f3a", ground2: "#357a31", road: "#b89a6a", road2: "#a3865a", rock: "#6b6b72", rock2: "#4d4d55",
             tree: "#1f5e2a", tree2: "#164a20", trunk: "#4e3018", water: "#2f6fa8", water2: "#4f8fc8", treeKind: "pine" },
  cave:    { ground: "#4a4452", ground2: "#413b49", road: "#6a6170", road2: "#5e5664", rock: "#2a2530", rock2: "#1b1720",
             tree: "#55505c", tree2: "#3d3943", trunk: "#2a2530", water: "#1f3f66", water2: "#2f5f8f", treeKind: "pillar" },
  desert:  { ground: "#e6c27a", ground2: "#dbb46a", road: "#f2dca8", road2: "#e8cf94", rock: "#a5714a", rock2: "#7d5233",
             tree: "#3e8e41", tree2: "#2e6e31", trunk: "#3e8e41", water: "#2f9fd8", water2: "#6fcff0", treeKind: "cactus" },
  snow:    { ground: "#eef4f8", ground2: "#dde8ef", road: "#c9d6df", road2: "#b9c8d3", rock: "#8d99a6", rock2: "#6b7682",
             tree: "#2e6b5a", tree2: "#1f4f42", trunk: "#5a3a22", water: "#9fd3f0", water2: "#d0ecfa", treeKind: "snowpine" },
  swamp:   { ground: "#556b2f", ground2: "#4a5e28", road: "#7a6a4a", road2: "#6a5c40", rock: "#4b4b3a", rock2: "#35352a",
             tree: "#4a3b2a", tree2: "#33281c", trunk: "#4a3b2a", water: "#3e4a2a", water2: "#5c6b38", treeKind: "dead" },
  volcano: { ground: "#5a3a32", ground2: "#4e322b", road: "#7a5a4a", road2: "#6a4c3e", rock: "#2b1d1a", rock2: "#1a1110",
             tree: "#2b1d1a", tree2: "#1a1110", trunk: "#2b1d1a", water: "#ff5a1f", water2: "#ffb000", treeKind: "pillar" },
  castle:  { ground: "#3a3348", ground2: "#332d40", road: "#5a2a3a", road2: "#4a2230", rock: "#1e1a28", rock2: "#2c2638",
             tree: "#2c2638", tree2: "#1e1a28", trunk: "#1e1a28", water: "#3a0d4a", water2: "#7a1d8a", treeKind: "pillar" },
};

function hash(x, y, s = 0) {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = (h ^ (h >>> 13)) * 1274126177;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

function px(ctx, color, x, y, w, h) {
  ctx.fillStyle = color;
  ctx.fillRect(x, y, w, h);
}

function speckle(ctx, P, color, x, y, gx, gy, n, seed) {
  for (let i = 0; i < n; i++) {
    const rx = Math.floor(hash(gx, gy, seed + i) * 30);
    const ry = Math.floor(hash(gy, gx, seed + i * 7) * 30);
    px(ctx, color, x + rx, y + ry, 2, 2);
  }
}

function drawGround(ctx, P, x, y, gx, gy) {
  px(ctx, P.ground, x, y, TILE, TILE);
  speckle(ctx, P, P.ground2, x, y, gx, gy, 6, 1);
}

function drawRoad(ctx, P, x, y, gx, gy) {
  px(ctx, P.road, x, y, TILE, TILE);
  speckle(ctx, P, P.road2, x, y, gx, gy, 4, 2);
}

function drawRock(ctx, P, x, y, gx, gy, theme) {
  if (theme === "castle") {               // brick wall
    px(ctx, P.rock, x, y, TILE, TILE);
    for (let r = 0; r < 4; r++) {
      const off = r % 2 ? 8 : 0;
      for (let c = -1; c < 3; c++) {
        px(ctx, P.rock2, x + c * 16 + off + 1, y + r * 8 + 1, 14, 6);
      }
    }
    return;
  }
  drawGround(ctx, P, x, y, gx, gy);
  px(ctx, P.rock2, x + 2, y + 6, 28, 24);
  px(ctx, P.rock, x + 4, y + 4, 24, 22);
  px(ctx, P.rock2, x + 10, y + 10, 6, 4);
  px(ctx, P.rock2, x + 18, y + 16, 6, 4);
  px(ctx, "rgba(255,255,255,.15)", x + 6, y + 6, 10, 3);
}

function drawTree(ctx, P, x, y, gx, gy, theme) {
  drawGround(ctx, P, x, y, gx, gy);
  switch (P.treeKind) {
    case "pine":
    case "snowpine":
      px(ctx, P.trunk, x + 14, y + 24, 4, 7);
      for (let i = 0; i < 4; i++) {
        const w = 8 + i * 6;
        px(ctx, i % 2 ? P.tree2 : P.tree, x + 16 - w / 2, y + 2 + i * 6, w, 7);
      }
      if (P.treeKind === "snowpine") { px(ctx, "#fff", x + 13, y + 2, 6, 3); px(ctx, "#fff", x + 8, y + 14, 6, 2); }
      break;
    case "cactus":
      px(ctx, P.tree2, x + 13, y + 4, 7, 26);
      px(ctx, P.tree, x + 14, y + 4, 5, 26);
      px(ctx, P.tree, x + 6, y + 10, 4, 10); px(ctx, P.tree, x + 6, y + 18, 8, 3);
      px(ctx, P.tree, x + 23, y + 8, 4, 8);  px(ctx, P.tree, x + 19, y + 14, 8, 3);
      break;
    case "dead":
      px(ctx, P.trunk, x + 14, y + 8, 4, 22);
      px(ctx, P.trunk, x + 8, y + 10, 6, 3); px(ctx, P.trunk, x + 6, y + 6, 3, 5);
      px(ctx, P.trunk, x + 18, y + 14, 7, 3); px(ctx, P.trunk, x + 23, y + 9, 3, 6);
      break;
    case "pillar":
      px(ctx, P.tree2, x + 6, y + 2, 20, 28);
      px(ctx, P.tree, x + 8, y + 2, 14, 28);
      px(ctx, P.tree2, x + 4, y + 2, 24, 4); px(ctx, P.tree2, x + 4, y + 26, 24, 4);
      break;
    default: // round
      px(ctx, P.trunk, x + 13, y + 20, 6, 10);
      px(ctx, P.tree2, x + 4, y + 4, 24, 18);
      px(ctx, P.tree, x + 6, y + 2, 20, 18);
      px(ctx, "rgba(255,255,255,.18)", x + 9, y + 5, 6, 4);
  }
}

function drawWater(ctx, P, x, y, gx, gy, t) {
  px(ctx, P.water, x, y, TILE, TILE);
  const phase = Math.floor(t / 400 + hash(gx, gy) * 4) % 4;
  for (let i = 0; i < 3; i++) {
    const wx = x + ((i * 11 + phase * 3) % 26);
    px(ctx, P.water2, wx, y + 6 + i * 9, 8, 2);
  }
}

function drawHouse(ctx, P, x, y, gx, gy, roof, sign) {
  drawRoad(ctx, P, x, y, gx, gy);
  px(ctx, "#1b1530", x + 2, y + 2, 28, 28);
  px(ctx, roof, x + 3, y + 3, 26, 11);
  px(ctx, "rgba(0,0,0,.25)", x + 3, y + 11, 26, 3);
  px(ctx, "#e8d8b8", x + 4, y + 14, 24, 15);
  px(ctx, "#6b4423", x + 13, y + 19, 7, 10);
  if (sign) {
    px(ctx, "#1b1530", x + 1, y + 13, 15, 15);
    px(ctx, "#f4c430", x + 2, y + 14, 13, 13);
    ctx.fillStyle = "#1b1530";
    ctx.font = "bold 12px sans-serif";
    ctx.fillText(sign, x + 2.5, y + 25);
  } else {
    px(ctx, "#6ab0e8", x + 22, y + 17, 5, 5);
  }
}

function drawChest(ctx, P, x, y, gx, gy) {
  drawGround(ctx, P, x, y, gx, gy);
  px(ctx, "#1b1530", x + 5, y + 9, 22, 18);
  px(ctx, "#a0522d", x + 6, y + 10, 20, 16);
  px(ctx, "#7a3b1d", x + 6, y + 16, 20, 2);
  px(ctx, "#f4c430", x + 14, y + 15, 4, 5);
  px(ctx, "#f4c430", x + 6, y + 10, 2, 16); px(ctx, "#f4c430", x + 24, y + 10, 2, 16);
}

function drawStairs(ctx, P, x, y, gx, gy, up) {
  drawRoad(ctx, P, x, y, gx, gy);
  px(ctx, "#1b1530", x + 3, y + 3, 26, 26);
  for (let i = 0; i < 4; i++) {
    const shade = up ? 140 + i * 25 : 200 - i * 40;
    px(ctx, `rgb(${shade},${shade},${shade + 20})`, x + 5, y + 5 + i * 6, 22, 5);
  }
  ctx.fillStyle = up ? "#3ddc84" : "#f4c430";
  ctx.font = "bold 12px sans-serif";
  ctx.fillText(up ? "▲" : "▼", x + 10, y + 21);
}

function drawTile(ctx, ch, gx, gy, theme, t, images) {
  const P = THEMES[theme] || THEMES.plains;
  const x = gx * TILE, y = gy * TILE;
  switch (ch) {
    case "#": return drawRock(ctx, P, x, y, gx, gy, theme);
    case "T": return drawTree(ctx, P, x, y, gx, gy, theme);
    case "~": return drawWater(ctx, P, x, y, gx, gy, t);
    case "H": return drawHouse(ctx, P, x, y, gx, gy, gx % 2 ? "#b8402e" : "#3a6ea5");
    case "S": return drawHouse(ctx, P, x, y, gx, gy, "#2e8b57", "店");
    case "I": return drawHouse(ctx, P, x, y, gx, gy, "#8e44ad", "宿");
    case "C": return drawChest(ctx, P, x, y, gx, gy);
    case ">": return drawStairs(ctx, P, x, y, gx, gy, false);
    case "<": return drawStairs(ctx, P, x, y, gx, gy, true);
    case ",": return drawRoad(ctx, P, x, y, gx, gy);
    case "N": {
      drawRoad(ctx, P, x, y, gx, gy);
      if (images.npc && images.npc.complete) ctx.drawImage(images.npc, x, y - 2, TILE, TILE);
      return;
    }
    case "B": {
      drawRoad(ctx, P, x, y, gx, gy);
      if (images.boss && images.boss.complete) {
        const bob = Math.sin(t / 300) * 2;
        ctx.drawImage(images.boss, x - 4, y - 6 + bob, 40, 40);
      }
      return;
    }
    default: return drawGround(ctx, P, x, y, gx, gy);
  }
}
