/* ① 積み上げタワー
 * 世界の座標は 横 360 を基準にした単位（画面の幅に合わせて拡大縮小）。y は地面から上向き。 */
(function () {
  'use strict';
  var HM = window.HM, $ = HM.$;

  /* ---------- 仮決めの数字（ここだけ変えれば 調整できる） ---------- */
  var C = {
    WORLD_W: 360,        // 横の基準の幅
    BLOCK_H: 26,         // ブロックの高さ
    BASE_W: 200,         // 土台・最初のブロックの幅
    PERFECT_PX: 4,       // パーフェクトと みなす ずれ（基準の幅で ±4。ただし 下の ブロックと 重なって いるときだけ）
    MIN_W: 1,            // 重なりが これより せまいと 見えないので おしまい
    RECOVER_EVERY: 3,    // パーフェクトが 3回つづくごとに
    RECOVER_W: 14,       // 幅が これだけ もどる（土台の幅まで）
    SPEED0: 150,         // 1だん目の 速さ（単位/秒）
    SPEED_ADD: 7,        // 1だん ごとに 速く
    SPEED_MAX: 430,      // いちばん 速いとき
    WOBBLE_FROM: 20,     // 20だんから 往復の速さが ときどき かわる
    WOBBLE_CHANCE: 0.4,  // はしで 折り返すとき かわる 確率
    WOBBLE_MIN: 0.7, WOBBLE_MAX: 1.45,
    TAP_GUARD_MS: 120,   // つづけて 120ミリ秒 以内の タップは むし
    METERS_PER_FLOOR: 3, // 1だん＝3m
    SKY: [               // 背景：だん数 → 空の色（上・下）
      { f: 0, top: [96, 170, 238], bot: [206, 234, 255] },    // 空
      { f: 14, top: [86, 160, 236], bot: [190, 226, 255] },   // 空（すこし こく）
      { f: 30, top: [238, 120, 92], bot: [255, 206, 136] },   // 夕焼け
      { f: 55, top: [26, 34, 82], bot: [80, 64, 124] },       // 夜
      { f: 80, top: [4, 4, 16], bot: [22, 18, 58] }           // 宇宙
    ],
    SPACE_FLOOR: 80,
    MILESTONES: [        // 高さの たとえ（m）。名前は 高さの くらべっこ だけに使う
      { m: 8, name: '2かいだての いえ', e: '🏠' },
      { m: 30, name: '10かいだての ビル', e: '🏢' },
      { m: 49, name: '奈良の大仏殿', e: '🏛️' },
      { m: 93, name: '自由の女神', e: '🗽' },
      { m: 139, name: 'クフ王の ピラミッド', e: '🔺' },
      { m: 300, name: 'あべのハルカス', e: '🏙️' },
      { m: 333, name: '東京タワー', e: '🗼' },
      { m: 634, name: '東京スカイツリー', e: '🌟' }
    ]
  };

  var G = HM.shell({
    id: 'tower', no: '①', title: '積み上げタワー', unit: 'だん',
    catch: 'タップで とめて、ぴったり つもう',
    hero: heroSVG(),
    tutorial: tutorial,
    onTutorialStop: function () { },
    onStart: start,
    badgeOK: function (id, rec, plays) {
      switch (id) {
        case 't10': return rec.score >= 10;
        case 't30': return rec.score >= 30;
        case 't50': return rec.score >= 50;
        case 'p5': return rec.combo >= 5;
        case 'p10': return rec.combo >= 10;
        case 'space': return rec.score >= C.SPACE_FLOOR;
        case 'tokyo': return rec.score * C.METERS_PER_FLOOR > 333;
        case 'plays10': return plays >= 10;
      }
      return false;
    }
  });
  HM.sound.setBgm({ bpm: 96, vol: 0.02, chords: [[261.63, 329.63, 392.0], [293.66, 349.23, 440.0], [246.94, 329.63, 392.0], [261.63, 329.63, 440.0]], pattern: [0, 2, 1, 2, 0, 2, 1, 2] });

  function heroSVG() {
    var s = '<svg viewBox="0 0 300 170" aria-hidden="true"><defs><linearGradient id="hs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2a6a"/><stop offset=".55" stop-color="#f08a60"/><stop offset="1" stop-color="#ffd59a"/></linearGradient></defs>' +
      '<rect width="300" height="170" rx="14" fill="url(#hs)"/>';
    var w = [120, 112, 112, 104, 98, 98, 90, 84];
    for (var i = 0; i < w.length; i++) {
      var y = 150 - (i + 1) * 15, x = 150 - w[i] / 2 + (i % 3 - 1) * 2;
      s += '<rect x="' + x + '" y="' + y + '" width="' + w[i] + '" height="15" rx="3" fill="hsl(' + (200 + i * 12) + ',70%,62%)" stroke="#1a1a2a" stroke-width="2"/>';
    }
    s += '<rect x="196" y="18" width="84" height="15" rx="3" fill="#ffe08a" stroke="#1a1a2a" stroke-width="2"/><path d="M188 25l-10-6v12z" fill="#fff"/>' +
      '<rect x="0" y="150" width="300" height="20" fill="#3a7d44"/><text x="18" y="30" font-size="16" font-weight="800" fill="#fff">★ パーフェクト！</text></svg>';
    return s;
  }

  /* ---------- 状態 ---------- */
  var cv = $('#cv'), ctx = cv.getContext('2d');
  var S = null;            // 1プレイの状態
  var raf = 0, lastT = 0, scale = 1, viewH = 600, dpr = 1;
  var bestAtStart = 0;

  function hueOf(i) { return (205 + i * 9) % 360; }
  function speedFor(floor) { return Math.min(C.SPEED_MAX, C.SPEED0 + C.SPEED_ADD * floor); }

  function newMover() {
    var top = S.blocks[S.blocks.length - 1];
    var fromLeft = S.blocks.length % 2 === 1;
    var w = top.w;
    S.mover = {
      x: fromLeft ? -w * 0.6 : C.WORLD_W - w * 0.4, w: w, dir: fromLeft ? 1 : -1,
      speed: speedFor(S.blocks.length - 1), mul: 1
    };
  }

  function start() {
    bestAtStart = HM.store.modeStats('tower', 'normal').best || 0;
    S = {
      blocks: [{ x: (C.WORLD_W - C.BASE_W) / 2, w: C.BASE_W, perfect: false }], // [0]=土台
      debris: [], fx: [], cam: 0, combo: 0, maxCombo: 0, perfects: 0, over: false, overT: 0,
      passedBest: false, milestone: -1, lastMs: null, t: 0, alive: true
    };
    newMover();
    G.show('scr-play');
    resize();
    paintHud();
    $('#banner').className = 't-banner';
    $('#hint').hidden = false;
    HM.sound.bgmStart();
    lastT = performance.now();
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(loop);
  }

  function floors() { return S ? S.blocks.length - 1 : 0; }

  function paintHud() {
    var f = floors();
    $('#floors').textContent = f;
    $('#meters').textContent = (f * C.METERS_PER_FLOOR) + 'm';
    $('#t-best').textContent = bestAtStart ? 'ベスト ' + bestAtStart + 'だん' : '';
    $('#t-combo').textContent = S.combo >= 2 ? '★×' + S.combo : '';
  }

  function banner(text, cls) {
    var b = $('#banner');
    b.textContent = text;
    b.className = 't-banner';
    void b.offsetWidth;
    b.className = 't-banner show ' + (cls || '');
  }

  /* ---------- タップで 落とす ---------- */
  var lastDrop = 0;
  function drop(force) {
    if (!S || S.over || !S.alive) return;
    var now = performance.now();
    if (!force && now - lastDrop < C.TAP_GUARD_MS) return; // 2度おし（ダブルタップ）で 落とさない
    lastDrop = now;
    $('#hint').hidden = true;
    var top = S.blocks[S.blocks.length - 1], m = S.mover;
    var dx = m.x - top.x;
    var level = S.blocks.length;
    if (Math.abs(dx) <= C.PERFECT_PX && Math.abs(dx) < top.w) { // 細い ブロックでは 重なって いないのに パーフェクトに ならないように
      // パーフェクト
      S.combo++; S.perfects++;
      S.maxCombo = Math.max(S.maxCombo, S.combo);
      var nb = { x: top.x, w: top.w, perfect: true };
      var grew = false;
      if (S.combo % C.RECOVER_EVERY === 0 && nb.w < C.BASE_W) {
        var add = Math.min(C.RECOVER_W, C.BASE_W - nb.w);
        nb.x -= add / 2; nb.w += add; grew = true;
      }
      S.blocks.push(nb);
      HM.sound.play('perfect', S.combo);
      if (grew) setTimeout(function () { HM.sound.play('grow'); }, 120);
      HM.vibrate(15);
      S.fx.push({ kind: 'ring', level: level, x: nb.x, w: nb.w, t: 0 });
      S.fx = S.fx.filter(function (x) { return x.kind !== 'text'; });
      S.fx.push({ kind: 'text', level: level, text: grew ? 'はばが もどった！' : (S.combo >= 2 ? 'パーフェクト！×' + S.combo : 'パーフェクト！'), t: 0, big: true });
    } else {
      var overlap = top.w - Math.abs(dx);
      S.combo = 0;
      if (overlap < C.MIN_W) { // 重ならない（見えないほど せまい）→ おしまい
        S.debris.push({ x: m.x, y: level * C.BLOCK_H, w: m.w, vy: 0, vx: m.dir * 30, rot: 0, vr: m.dir * 1.6, hue: hueOf(level) });
        gameOver();
        return;
      }
      var nx = Math.max(m.x, top.x);
      var cutX = dx > 0 ? top.x + top.w : m.x, cutW = m.w - overlap;
      S.blocks.push({ x: nx, w: overlap, perfect: false });
      S.debris.push({ x: cutX, y: level * C.BLOCK_H, w: cutW, vy: 0, vx: (dx > 0 ? 1 : -1) * 40, rot: 0, vr: (dx > 0 ? 1 : -1) * 2.2, hue: hueOf(level) });
      HM.sound.play('place');
      HM.sound.play('cut');
      HM.vibrate(8);
    }
    afterPlace();
    newMover();
    paintHud();
  }

  function afterPlace() {
    var f = floors(), meters = f * C.METERS_PER_FLOOR;
    // 高さの たとえ
    for (var i = C.MILESTONES.length - 1; i >= 0; i--) {
      if (meters > C.MILESTONES[i].m && i > S.milestone) {
        S.milestone = i;
        banner(C.MILESTONES[i].e + ' ' + msLabel(C.MILESTONES[i]) + ' こえ！', 'ms');
        HM.sound.play('milestone');
        break;
      }
    }
    if (f === C.SPACE_FLOOR) { banner('🚀 うちゅうに とどいた！', 'ms'); HM.sound.play('milestone'); }
    // ベストの線を こえた
    if (!S.passedBest && bestAtStart > 0 && f > bestAtStart) {
      S.passedBest = true;
      banner('さいこう きろく こえ！', 'best');
      HM.sound.play('best');
      HM.vibrate([20, 30, 20]);
    }
  }

  function gameOver() {
    S.over = true; S.overT = 0;
    HM.sound.play('crash');
    HM.vibrate(80);
    HM.sound.bgmStop();
    $('#banner').className = 't-banner';
  }

  /* ---------- ループ ---------- */
  function loop(now) {
    if (!S || !S.alive) return;
    var dt = Math.min(0.05, Math.max(0, (now - lastT) / 1000));
    lastT = now;
    step(dt);
    draw();
    if (S.over && S.overT > 1.1) { finish(); return; }
    raf = requestAnimationFrame(loop);
  }

  function step(dt) {
    S.t += dt;
    var m = S.mover;
    if (!S.over) {
      m.x += m.dir * m.speed * m.mul * dt;
      var minX = -m.w * 0.6, maxX = C.WORLD_W - m.w * 0.4;
      if ((m.x > maxX && m.dir > 0) || (m.x < minX && m.dir < 0)) {
        m.dir *= -1;
        m.x = Math.max(minX, Math.min(maxX, m.x));
        if (floors() >= C.WOBBLE_FROM && Math.random() < C.WOBBLE_CHANCE) {
          m.mul = C.WOBBLE_MIN + Math.random() * (C.WOBBLE_MAX - C.WOBBLE_MIN);
        }
      }
    } else S.overT += dt;
    // カメラ：うごく ブロックが 画面の 4割くらいの 高さに来るように
    var want = Math.max(0, (S.blocks.length + 1) * C.BLOCK_H - viewH * 0.62);
    S.cam += (want - S.cam) * Math.min(1, dt * 5);
    // 落ちる かけら
    S.debris.forEach(function (d) { d.vy -= 1400 * dt; d.y += d.vy * dt; d.x += d.vx * dt; d.rot += d.vr * dt; });
    S.debris = S.debris.filter(function (d) { return d.y > S.cam - 400; });
    S.fx.forEach(function (f) { f.t += dt; });
    S.fx = S.fx.filter(function (f) { return f.t < 1.1; });
  }

  /* ---------- 描画 ---------- */
  function resize() {
    var r = cv.getBoundingClientRect();
    dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = Math.max(1, Math.round(r.width * dpr));
    cv.height = Math.max(1, Math.round(r.height * dpr));
    scale = r.width / C.WORLD_W;
    viewH = r.height / scale;
  }
  window.addEventListener('resize', function () { if (S && !$('#scr-play').hidden) { resize(); draw(); } });

  function mix(a, b, t) { return [0, 1, 2].map(function (i) { return Math.round(a[i] + (b[i] - a[i]) * t); }); }
  function skyAt(f) {
    var k = C.SKY;
    if (f <= k[0].f) return k[0];
    for (var i = 1; i < k.length; i++) {
      if (f < k[i].f) {
        var t = (f - k[i - 1].f) / (k[i].f - k[i - 1].f);
        t = t * t * (3 - 2 * t);
        return { top: mix(k[i - 1].top, k[i].top, t), bot: mix(k[i - 1].bot, k[i].bot, t) };
      }
    }
    return k[k.length - 1];
  }
  function rgb(c) { return 'rgb(' + c[0] + ',' + c[1] + ',' + c[2] + ')'; }
  function sy(y) { return viewH - (y - S.cam); } // 世界 y → 画面 y（単位）

  function drawBlock(c, x, y, w, i, perfect, cvd) {
    var hue = hueOf(i), h = C.BLOCK_H;
    c.fillStyle = 'hsl(' + hue + ',68%,60%)';
    c.fillRect(x, y - h, w, h);
    c.fillStyle = 'hsl(' + hue + ',75%,72%)';
    c.fillRect(x, y - h, w, 5);
    c.fillStyle = 'hsl(' + hue + ',55%,45%)';
    c.fillRect(x, y - 4, w, 4);
    c.strokeStyle = 'rgba(20,20,40,.85)';
    c.lineWidth = 1.5;
    c.strokeRect(x + 0.75, y - h + 0.75, w - 1.5, h - 1.5);
    if (perfect && w > 16) { // パーフェクトの しるし（色に たよらない）
      c.fillStyle = 'rgba(255,255,255,.95)';
      c.font = '900 14px sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText('★', x + w / 2, y - h / 2 + 1);
    }
    if (cvd && i % 5 === 0 && i > 0 && w > 26) {
      c.fillStyle = '#111'; c.font = '800 12px sans-serif'; c.textAlign = 'left'; c.textBaseline = 'middle';
      c.fillText(String(i), x + 4, y - h / 2 + 1);
    }
  }

  function drawSky(c, W, H, camFloor, viewFloors, starSeed) {
    var top = skyAt(camFloor + viewFloors * 0.4), bot = skyAt(camFloor);
    var g = c.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, rgb(top.top));
    g.addColorStop(1, rgb(bot.bot));
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    // 星（夜から）
    var starA = Math.max(0, Math.min(1, (camFloor - 42) / 30));
    if (starA > 0) {
      var r = HM.rng(starSeed || 7);
      c.fillStyle = 'rgba(255,250,220,' + starA.toFixed(2) + ')';
      for (var i = 0; i < 70; i++) {
        var sx = r() * W, syy = r() * H, sz = r() < 0.15 ? 2.2 : 1.2;
        c.fillRect(sx, syy, sz, sz);
      }
    }
  }

  function draw() {
    var c = ctx, W = C.WORLD_W, H = viewH;
    c.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
    var camFloor = S.cam / C.BLOCK_H;
    drawSky(c, W, H, camFloor, H / C.BLOCK_H, 11);
    // 雲（空のあいだ）
    if (camFloor < 40) {
      c.fillStyle = 'rgba(255,255,255,' + (0.7 * Math.max(0, 1 - camFloor / 40)).toFixed(2) + ')';
      [[40, 260], [250, 520], [120, 820], [290, 1150]].forEach(function (p) {
        var y = sy(p[1]);
        if (y < -30 || y > H + 30) return;
        c.beginPath();
        c.ellipse(p[0], y, 34, 12, 0, 0, Math.PI * 2);
        c.ellipse(p[0] + 22, y - 8, 22, 12, 0, 0, Math.PI * 2);
        c.fill();
      });
    }
    // 地面
    var gy = sy(0);
    if (gy < H + 5) {
      c.fillStyle = '#3a7d44'; c.fillRect(0, gy, W, H - gy + 5);
      c.fillStyle = '#6c8fb0';
      [[10, 46, 50], [64, 30, 30], [270, 52, 34], [310, 40, 44]].forEach(function (b) { c.fillRect(b[0], gy - b[2], b[1], b[2]); });
    }
    // ベストの線
    if (bestAtStart > 0) {
      var by = sy((bestAtStart + 1) * C.BLOCK_H);
      if (by > -20 && by < H + 20) {
        c.save();
        c.strokeStyle = S.passedBest ? '#ffd23f' : '#fff';
        c.lineWidth = 2; c.setLineDash([8, 6]);
        c.beginPath(); c.moveTo(0, by); c.lineTo(W, by); c.stroke();
        c.setLineDash([]);
        var label = 'さいこう ' + bestAtStart + 'だん';
        c.font = '800 13px sans-serif'; c.textAlign = 'left'; c.textBaseline = 'bottom';
        var tw = c.measureText(label).width;
        c.fillStyle = 'rgba(20,20,40,.75)'; c.fillRect(6, by - 20, tw + 10, 18);
        c.fillStyle = S.passedBest ? '#ffd23f' : '#fff'; c.fillText(label, 11, by - 4);
        c.restore();
      }
    }
    var cvd = document.documentElement.classList.contains('cvd');
    // タワー
    var first = Math.max(0, Math.floor((S.cam - 30) / C.BLOCK_H));
    for (var i = first; i < S.blocks.length; i++) {
      var b = S.blocks[i];
      var y = sy(i * C.BLOCK_H);
      if (y - C.BLOCK_H > H) continue;
      if (i === 0) { c.fillStyle = '#5b4636'; c.fillRect(b.x, y - C.BLOCK_H, b.w, C.BLOCK_H); c.strokeStyle = '#2b1d14'; c.strokeRect(b.x, y - C.BLOCK_H, b.w, C.BLOCK_H); continue; }
      drawBlock(c, b.x, y, b.w, i, b.perfect, cvd);
    }
    // うごく ブロック
    if (!S.over) {
      var m = S.mover, lv = S.blocks.length;
      drawBlock(c, m.x, sy(lv * C.BLOCK_H), m.w, lv, false, cvd);
    }
    // かけら
    S.debris.forEach(function (d) {
      c.save();
      c.translate(d.x + d.w / 2, sy(d.y) - C.BLOCK_H / 2);
      c.rotate(d.rot);
      c.fillStyle = 'hsl(' + d.hue + ',60%,55%)';
      c.fillRect(-d.w / 2, -C.BLOCK_H / 2, d.w, C.BLOCK_H);
      c.strokeStyle = 'rgba(20,20,40,.8)'; c.lineWidth = 1.5;
      c.strokeRect(-d.w / 2, -C.BLOCK_H / 2, d.w, C.BLOCK_H);
      c.restore();
    });
    // こうか
    S.fx.forEach(function (f) {
      var y = sy(f.level * C.BLOCK_H);
      if (f.kind === 'ring') {
        var p = f.t / 0.5;
        if (p > 1) return;
        c.strokeStyle = 'rgba(255,255,255,' + (1 - p).toFixed(2) + ')';
        c.lineWidth = 3;
        var e = 4 + p * 16;
        c.strokeRect(f.x - e, y - C.BLOCK_H - e, f.w + e * 2, C.BLOCK_H + e * 2);
      } else if (f.kind === 'text') {
        var a = Math.max(0, 1 - f.t / 1.1);
        c.font = '900 22px sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
        c.lineWidth = 5; c.strokeStyle = 'rgba(20,20,40,' + a.toFixed(2) + ')';
        c.fillStyle = 'rgba(255,240,150,' + a.toFixed(2) + ')';
        var ty = y - C.BLOCK_H - 22 - f.t * 30;
        c.strokeText(f.text, W / 2, ty); c.fillText(f.text, W / 2, ty);
      }
    });
  }

  /* ---------- 入力 ---------- */
  $('#scr-play').addEventListener('pointerdown', function (e) {
    if (e.target.closest('#quit')) return;
    e.preventDefault();
    drop();
  });
  document.addEventListener('keydown', function (e) {
    if ((e.code === 'Space' || e.key === 'Enter') && S && S.alive && !$('#scr-play').hidden) { e.preventDefault(); drop(); }
  });
  $('#quit').addEventListener('click', function () {
    if (S && S.over && S.alive) { finish(true); } // くずれた あとに やめた：記録・スタンプは のこす
    if (S) S.alive = false;
    cancelAnimationFrame(raf);
    HM.sound.bgmStop();
    G.paintReady();
    G.show('scr-ready');
  });

  /* ---------- 高さの たとえ ---------- */
  function compare(f) {
    var m = f * C.METERS_PER_FLOOR, passed = null, next = null;
    C.MILESTONES.forEach(function (x) { if (m > x.m) passed = x; else if (!next) next = x; });
    return { m: m, passed: passed, next: next };
  }
  function msLabel(x) { return x.name + '（約' + x.m + 'm）'; }

  /* ---------- タワー全体の 縮小図（結果・画像保存） ---------- */
  function renderWhole(blocks, best, w, h) {
    var out = document.createElement('canvas');
    out.width = w; out.height = h;
    var c = out.getContext('2d');
    var n = blocks.length;
    var worldH = Math.max(n + 3, 14) * C.BLOCK_H;
    var sc = Math.min(h / worldH, w / C.WORLD_W);
    var sx = Math.min(w / C.WORLD_W, sc * 2.2); // 高いタワーは 横を すこし 太く えがく（細い線に ならないように）
    // 背景：高さに合わせた 空
    var g = c.createLinearGradient(0, 0, 0, h);
    var stops = 6;
    for (var k = 0; k <= stops; k++) {
      var f = (1 - k / stops) * (worldH / C.BLOCK_H) * (h / (worldH * sc));
      var s = skyAt(f);
      g.addColorStop(k / stops, rgb(mix(s.top, s.bot, 0.5)));
    }
    c.fillStyle = g; c.fillRect(0, 0, w, h);
    var topF = (h / sc) / C.BLOCK_H;
    if (topF > 50) {
      var r = HM.rng(5);
      c.fillStyle = 'rgba(255,250,220,.9)';
      var limit = h * Math.min(1, 1 - 50 / topF);
      for (var i = 0; i < 60; i++) c.fillRect(r() * w, r() * limit, 1.6, 1.6);
    }
    var ox = (w - C.WORLD_W * sx) / 2;
    c.setTransform(sx, 0, 0, sc, ox, 0);
    var Hh = h / sc;
    var gy = Hh - C.BLOCK_H * 0.4;
    c.fillStyle = '#3a7d44'; c.fillRect(-ox / sx, gy, w / sx, Hh);
    for (var j = 0; j < n; j++) {
      var b = blocks[j], y = gy - j * C.BLOCK_H;
      if (j === 0) { c.fillStyle = '#5b4636'; c.fillRect(b.x, y - C.BLOCK_H, b.w, C.BLOCK_H); continue; }
      drawBlock(c, b.x, y, b.w, j, b.perfect && sc > 0.6, false);
    }
    if (best > 0) {
      var by = gy - (best + 1) * C.BLOCK_H;
      c.strokeStyle = '#fff'; c.lineWidth = 2 / sc; c.setLineDash([8 / sx, 6 / sx]);
      c.beginPath(); c.moveTo(-ox / sx, by); c.lineTo(w / sx, by); c.stroke(); c.setLineDash([]);
    }
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.font = '800 ' + Math.round(w / 18) + 'px sans-serif'; c.textAlign = 'left'; c.textBaseline = 'top';
    var label = (n - 1) + 'だん・' + ((n - 1) * C.METERS_PER_FLOOR) + 'm';
    c.lineWidth = 4; c.strokeStyle = 'rgba(20,20,40,.8)'; c.strokeText(label, 10, 10);
    c.fillStyle = '#fff'; c.fillText(label, 10, 10);
    c.font = '700 ' + Math.round(w / 26) + 'px sans-serif'; c.textAlign = 'right'; c.textBaseline = 'bottom';
    c.strokeText('ちょいあそび 積み上げタワー', w - 8, h - 6); c.fillText('ちょいあそび 積み上げタワー', w - 8, h - 6);
    return out;
  }

  function finish(silent) {
    if (S.recorded) return;
    S.recorded = true;
    S.alive = false;
    cancelAnimationFrame(raf);
    var f = floors(), cmpH = compare(f);
    var blocks = S.blocks.slice();
    var rec = { score: f, combo: S.maxCombo, perfect: S.perfects, m: cmpH.m };
    if (silent !== true) HM.sound.play('end');
    var heightLine = cmpH.passed ? cmpH.passed.e + ' ' + msLabel(cmpH.passed) + ' こえ！' : '';
    var nextLine = cmpH.next ? 'つぎは ' + msLabel(cmpH.next) + '：あと ' + (cmpH.next.m - cmpH.m + 1) + 'm' : 'いちばん 高い たてものも こえた！';
    var extra = '<div class="panel tower-whole"><h3>できた タワー</h3><div class="whole-box"><img id="whole-img" alt="できた タワーの 全体図"></div>' +
      '<p class="height-cmp" id="height-cmp">' + HM.esc(heightLine || 'たかさ ' + cmpH.m + 'm') + '<br><small>' + HM.esc(nextLine) + '</small></p>' +
      '<a class="btn small" id="save-png" download="tower.png">画像を ほぞん</a></div>';
    var share = ['🏗️ ' + f + 'だん（' + cmpH.m + 'm）'];
    if (cmpH.passed) share.push(cmpH.passed.e + ' ' + cmpH.passed.name + '（約' + cmpH.passed.m + 'm）こえ！');
    if (f >= C.SPACE_FLOOR) share.push('🚀 うちゅうまで とどいた');
    if (S.maxCombo >= 2) share.push('★ パーフェクト ' + S.maxCombo + 'れんぞく');
    G.finish({
      rec: rec, silent: silent === true,
      subHTML: '<div class="sub-m">' + cmpH.m + 'm</div>',
      extraHTML: extra,
      stats: [[S.perfects + '<small>回</small>', 'パーフェクト', 'res-perfect'], [S.maxCombo + '<small>れん</small>', '★れんぞく', 'res-combo'], [speedLabel(f), 'さいごの 速さ', 'res-speed']],
      shareLines: share,
      afterShow: function () {
        var cnv = renderWhole(blocks, bestAtStart, 600, 760);
        var url = '';
        try { url = cnv.toDataURL('image/png'); } catch (e) { url = ''; }
        $('#whole-img').src = url;
        var a = $('#save-png');
        a.href = url;
        a.setAttribute('download', 'tower-' + HM.today() + '-' + f + 'dan.png');
        a.addEventListener('click', function () { HM.sound.play('tap'); });
      }
    });
  }
  function speedLabel(f) {
    var lv = Math.round((speedFor(f) - C.SPEED0) / (C.SPEED_MAX - C.SPEED0) * 9) + 1;
    return 'Lv.' + lv;
  }

  /* ---------- お手本 ---------- */
  function tutorial(G2, stage) {
    stage.innerHTML = '<div class="tut-tower" id="tut-tower">' +
      '<div class="tb base" style="left:70px;width:140px;bottom:0"></div>' +
      '<div class="tb b1" id="tb1" style="left:70px;width:140px;bottom:30px"></div>' +
      '<div class="tb mv" id="tbm" style="left:0;width:140px;bottom:60px"></div>' +
      '<div class="tb cut" id="tbc" hidden></div>' +
      '<div class="tut-pf" id="tut-pf" hidden>★ パーフェクト！</div></div>';
    var hand = G2.tutHand();
    var mv = $('#tbm');
    G2.tutCap('ブロックが <em>左右に うごく</em> よ');
    mv.style.transition = 'left .9s linear';
    G2.tutAt(100, function () { mv.style.left = '140px'; });
    G2.tutAt(1000, function () { mv.style.left = '20px'; });
    G2.tutAt(1900, function () {
      G2.tutCap('<em>タップ</em>で とめる。はみ出した ところは けずれて おちる');
      mv.style.left = '100px';
      G2.moveHand(hand, 160, 40);
    });
    G2.tutAt(2800, function () {
      G2.tap(hand);
      HM.sound.play('place');
      mv.style.transition = 'none';
      mv.style.left = '100px'; mv.style.width = '110px';
      var cut = $('#tbc');
      cut.hidden = false;
      cut.style.cssText = 'left:210px;width:30px;bottom:60px;transition:transform 1s ease-in, opacity 1s;';
      setTimeout(function () { cut.style.transform = 'translate(20px,120px) rotate(40deg)'; cut.style.opacity = '0'; }, 30);
    });
    G2.tutAt(4000, function () {
      G2.tutCap('<em>ぴったり</em> だと パーフェクト！ 3回 つづくと 幅が すこし もどる');
      var b2 = document.createElement('div');
      b2.className = 'tb mv'; b2.style.cssText = 'left:10px;width:110px;bottom:90px;transition:left .8s linear';
      $('#tut-tower').appendChild(b2);
      setTimeout(function () { b2.style.left = '100px'; }, 30);
      G2.tutAt(900, function () {
        G2.tap(hand);
        HM.sound.play('perfect', 1);
        b2.textContent = '★';
        $('#tut-pf').hidden = false;
      });
    });
    G2.tutAt(6000, function () {
      G2.tutCap('ずれて 重ならなかったら おしまい。<em>なんだん</em> つめるかな？');
      G2.tutDone();
    });
  }

  /* ---------- テスト用の窓口（遊びには使わない） ---------- */
  window.__tower = {
    C: C,
    state: function () {
      if (!S) return null;
      var top = S.blocks[S.blocks.length - 1];
      return { floors: floors(), moverX: S.mover.x, moverW: S.mover.w, speed: S.mover.speed, mul: S.mover.mul, topX: top.x, topW: top.w,
        combo: S.combo, maxCombo: S.maxCombo, over: S.over, alive: S.alive, cam: S.cam, perfects: S.perfects };
    },
    /* ずれ dx で 置く（テスト・写真用） */
    dropAt: function (dx) {
      if (!S || S.over) return;
      var top = S.blocks[S.blocks.length - 1];
      S.mover.x = top.x + dx;
      drop(true);
    },
    speedFor: speedFor,
    compare: compare,
    skyAt: skyAt,
    jumpCam: function () { if (S) S.cam = Math.max(0, (S.blocks.length + 1) * C.BLOCK_H - viewH * 0.62); },
    freeze: function (on) { if (S) { if (on) { S.alive = false; S.fx = S.fx.filter(function (f) { return f.kind === 'text'; }); cancelAnimationFrame(raf); draw(); } else { S.alive = true; lastT = performance.now(); raf = requestAnimationFrame(loop); } } }
  };

  G.firstTutorial();
})();
