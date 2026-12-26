/* 効果音とBGM（効果音は Web Audio の 矩形波（ノイズは そのまま）。曲は FM 音源「月夜の 足場」＝js/fm-songs.js を js/kyu-fm.js で 書き出して ループ。
   書き出せない ブラウザだけ 前の 合成の ループ）
   設定書 v1（大人の 家族）の 4つの 家族：①UI tap/tick/go/place/cut ②よい perfect/grow/milestone ③こまる crash ④大きな ほめ best/end（鳴る 間 曲を 小さく） */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});
  var ctx = null, master = null, bgmGain = null, bgmBus = null;
  var SE_BASE = 0.9;   // 効果音の もとの 大きさ（× 設定の 音量）
  function volOf(k) { var s = HM.store ? HM.store.settings() : null, v = s && s[k] != null ? s[k] : 100; return Math.max(0, Math.min(100, v)) / 100; }
  var bgmTimer = null, bgmStep = 0, bgmNext = 0, bgmWanted = false;

  function ensure() {
    if (ctx) return ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      ctx = new AC();
      // 音の出口：効果音（master）と BGM（bgmBus）を 別の 音量で → リミッター（音割れ止め）→ スピーカー
      var lim = window.KyuFM ? window.KyuFM.limiter(ctx) : null, out = lim ? lim.input : ctx.destination;
      if (lim) lim.output.connect(ctx.destination);
      master = ctx.createGain();
      master.gain.value = SE_BASE * volOf('seVol');
      master.connect(out);
      bgmBus = ctx.createGain();
      bgmBus.gain.value = volOf('bgmVol');
      bgmBus.connect(out);
      bgmGain = ctx.createGain();   // 曲が 書き出せない ブラウザの 合成の ループ
      bgmGain.gain.value = 0.0;
      bgmGain.connect(bgmBus);
    } catch (e) { ctx = null; }
    return ctx;
  }
  // iOS はユーザー操作の中で resume が必要
  // iOS で 電話・アラームなどで 止まった（interrupted）ときも 次の タップで 戻す。消音スイッチでも 鳴るよう playback に
  function unlock() {
    var c = ensure();
    try { if (navigator.audioSession && navigator.audioSession.type !== 'playback') navigator.audioSession.type = 'playback'; } catch (e) { /* noop */ }
    if (c && c.state !== 'running' && !document.hidden) { try { c.resume(); } catch (e) { /* noop */ } }
  }
  ['pointerdown', 'touchend', 'keydown'].forEach(function (ev) {
    window.addEventListener(ev, unlock, { capture: true, passive: true });
  });

  function seOn() { return HM.store ? HM.store.settings().se : true; }
  function bgmOn() { return HM.store ? HM.store.settings().bgm : true; }

  // 効果音は FM の BGM と はっきり ちがう 矩形波に（大きさは 前と 同じくらいに）。合成の ループ（bgmGain）は そのまま
  var SFX_SQ = { sine: 0.42, triangle: 0.5, sawtooth: 0.7, square: 1 };
  function tone(freq, start, dur, type, vol, dest, slideTo) {
    if (dest !== bgmGain) { vol *= SFX_SQ[type || 'sine'] || 1; type = 'square'; }
    var o = ctx.createOscillator();
    var g = ctx.createGain();
    o.type = type || 'sine';
    o.frequency.setValueAtTime(freq, start);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, start + dur);
    g.gain.setValueAtTime(0.0001, start);
    g.gain.exponentialRampToValueAtTime(vol, start + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    o.connect(g); g.connect(dest || master);
    o.start(start); o.stop(start + dur + 0.02);
  }

  /* ノイズ（ガサッ・ドスン用） */
  var noiseBuf = null;
  function noise(start, dur, vol, freq, q, dest) {
    if (!noiseBuf) {
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 0.5, ctx.sampleRate);
      var ch = noiseBuf.getChannelData(0);
      for (var i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
    }
    var s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf;
    f.type = 'bandpass'; f.frequency.value = freq || 1200; f.Q.value = q || 1;
    g.gain.setValueAtTime(vol, start);
    g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    s.connect(f); f.connect(g); g.connect(dest || master);
    s.start(start); s.stop(start + dur + 0.02);
  }
  var SCALE = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28, 31, 33, 36]; // ペンタトニック
  function semi(base, k) { return base * Math.pow(2, k / 12); }

  var SE = {
    tap: function (t) { tone(520, t, 0.05, 'sine', 0.08); },
    tick: function (t) { tone(880, t, 0.08, 'sine', 0.12); },
    go: function (t) { tone(1320, t, 0.2, 'sine', 0.16); },
    /* ① タワー */
    place: function (t) { // ①ずれて置いた：コトン（木の 箱）
      tone(220, t, 0.11, 'triangle', 0.2, null, 140);
      tone(660, t, 0.04, 'sine', 0.04);
      noise(t, 0.05, 0.09, 1100, 2.5);
    },
    perfect: function (t, n) { // パーフェクト：続くほど音が上がる
      var k = SCALE[Math.min(Math.max((n || 1) - 1, 0), SCALE.length - 1)];
      var f = semi(523.25, k);
      tone(f, t, 0.26, 'triangle', 0.17);                       // ②ぴたっ：ローズの ような 和音（続くほど 上がる）
      tone(f * 2.0, t + 0.01, 0.18, 'sine', 0.05);
      tone(f * 1.5, t + 0.06, 0.3, 'sine', 0.06);
      tone(f * 2.52, t + 0.1, 0.34, 'sine', 0.03);
    },
    grow: function (t) { // 幅が回復
      [0, 4, 7, 12].forEach(function (k, i) { tone(semi(784, k), t + i * 0.06, 0.16, 'sine', 0.1); });
    },
    cut: function (t) { noise(t, 0.1, 0.07, 2000, 1.2); tone(330, t, 0.06, 'sine', 0.03, null, 260); },   // ①けずれる
    crash: function (t) { // ③くずれる：低い 1音＋ノイズ
      tone(130, t, 0.45, 'triangle', 0.24, null, 55);
      noise(t, 0.4, 0.16, 380, 0.8);
      noise(t + 0.12, 0.25, 0.05, 1600, 1);
    },
    milestone: function (t) {
      [523, 659, 784, 1047].forEach(function (f, i) { tone(f, t + i * 0.08, 0.22, 'triangle', 0.1); });
    },
    best: function (t) { // ④自己ベスト：Cmaj9 を 上へ（1.2 秒）
      duck(1.6);
      [523, 659, 784, 988, 1175].forEach(function (f, i) { tone(f, t + i * 0.08, 0.4, 'triangle', 0.09); tone(f * 2, t + i * 0.08, 0.16, 'sine', 0.02); });
      tone(262, t, 0.9, 'sine', 0.08);
    },
    /* ② ショップ */
    item: function (t, n) { // 袋に入れる：ポン（ガサッ）
      var f = 620 + ((n || 0) % 5) * 40;
      tone(f, t, 0.07, 'sine', 0.16, null, f * 1.25);
      noise(t, 0.05, 0.05, 3000, 1.5);
    },
    undo: function (t) { tone(600, t, 0.08, 'sine', 0.1, null, 380); },
    register: function (t) { // レジ：ピッ・チーン
      tone(1760, t, 0.06, 'square', 0.05);
      tone(2093, t + 0.12, 0.5, 'sine', 0.16);
      tone(2637, t + 0.12, 0.35, 'sine', 0.06);
      tone(4186, t + 0.13, 0.2, 'sine', 0.03);
      noise(t + 0.1, 0.06, 0.06, 5000, 3);
    },
    bonus: function (t) {
      [1047, 1319, 1568, 2093].forEach(function (f, i) { tone(f, t + i * 0.05, 0.14, 'triangle', 0.08); });
    },
    wrong: function (t) {
      tone(220, t, 0.18, 'square', 0.07, null, 150);
      tone(185, t + 0.16, 0.24, 'square', 0.07, null, 120);
    },
    leave: function (t) { tone(440, t, 0.3, 'triangle', 0.1, null, 220); },
    door: function (t) { tone(1319, t, 0.12, 'sine', 0.09); tone(1047, t + 0.1, 0.18, 'sine', 0.09); },
    /* 共通 */
    end: function (t) { // ④おしまい
      duck(1.4);
      [523, 659, 784, 1047].forEach(function (f, i) { tone(f, t + i * 0.09, 0.3, 'triangle', 0.12); });
    },
    badge: function (t) {
      [1568, 2093, 2637, 3136].forEach(function (f, i) { tone(f, t + i * 0.07, 0.2, 'sine', 0.07); });
    },
    chime: function (t, n) { // ③ 正解：キンコン（つづくほど 少し高く）
      var b = semi(784, Math.min(n || 0, 8));
      tone(b, t, 0.18, 'sine', 0.12); tone(b * 1.26, t + 0.12, 0.3, 'sine', 0.11);
    },
    choo: function (t) { tone(660, t, 0.12, 'square', 0.035); tone(554, t + 0.13, 0.2, 'square', 0.035); }, // ③ 電車：ポッポー
    think: function (t) { tone(700, t, 0.06, 'sine', 0.06); tone(760, t + 0.18, 0.06, 'sine', 0.06); tone(820, t + 0.36, 0.06, 'sine', 0.06); },
    lose: function (t) { [523, 466, 392, 311].forEach(function (f, i) { tone(f, t + i * 0.14, 0.22, 'triangle', 0.1); }); },
    win: function (t) { [523, 659, 784, 1047, 784, 1047, 1319].forEach(function (f, i) { tone(f, t + i * 0.08, 0.22, 'triangle', 0.1); }); },
    puni: function (t, n) { // ④ ぷにっ
      var f = 380 + ((n || 0) % 5) * 30;
      tone(f, t, 0.09, 'sine', 0.16, null, f * 1.9);
    },
    hatch: function (t) { noise(t, 0.08, 0.12, 3000, 1); [659, 784, 988, 1319].forEach(function (f, i) { tone(f, t + 0.1 + i * 0.07, 0.2, 'triangle', 0.1); }); },
    coin: function (t) { tone(988, t, 0.07, 'square', 0.05); tone(1319, t + 0.07, 0.18, 'square', 0.05); },
    yum: function (t) { tone(500, t, 0.08, 'sine', 0.12, null, 700); tone(520, t + 0.14, 0.08, 'sine', 0.12, null, 760); },
    snore: function (t) { tone(180, t, 0.5, 'sine', 0.07, null, 140); },
    stamp: function (t) {
      tone(220, t, 0.12, 'sine', 0.25, null, 110);
      tone(1568, t + 0.1, 0.25, 'sine', 0.06);
    }
  };

  /* 曲：遊んでいる 間＝FM 音源「月夜の 足場」（D♭ 100 BPM・76.8 秒の 切れ目なし ループ。js/fm-songs.js）。
     OfflineAudioContext で 1回だけ 書き出す（読みこみの あと 空いた 時間に。音は 最初の タップの あと）。画面が 変わると 0.5 秒で 消してから */
  var FM_OK = !!(window.KyuFM && window.KyuFM.supported && window.KYU_FM_SONGS);
  var MUS = FM_OK ? window.KyuFM.create({ songs: window.KYU_FM_SONGS, vol: 0.17, ctx: ensure, dest: function () { return bgmBus; }, prerender: ['play'] }) : null;
  var musWant = null, fmFailed = {};
  function musFailed(name) { return !MUS || !!fmFailed[name]; }
  function musWatch(name) {   // 書き出しに 失敗したら 前の 合成の ループに
    if (!MUS || !name || fmFailed[name]) return;
    window.KyuFM.renderCached(window.KYU_FM_SONGS, name).then(null, function () { fmFailed[name] = true; if (bgmWanted && bgmOn()) HM.sound.bgmStart(); });
  }
  function musApply() { if (!MUS) return; musWatch(musWant); MUS.setEnabled(bgmOn() && !fmFailed[musWant]); MUS.setTrack(musWant); }
  var duckT = 0;
  function duck(sec) { if (!MUS) return; MUS.duck(true); clearTimeout(duckT); duckT = setTimeout(function () { MUS.duck(false); }, sec * 1000); }

  HM.sound = {
    music: function () { return MUS ? MUS.info() : null; },
    play: function (name, arg) {
      if (!seOn()) return;
      var c = ensure();
      if (!c || !SE[name]) return;
      try { SE[name](c.currentTime + 0.005, arg); } catch (e) { /* noop */ }
    },
    bgmStart: function () {
      bgmWanted = true;
      musWant = 'play'; musApply();
      if (!bgmOn() || !musFailed('play')) return;   // 曲が 読めないときだけ 今までの 合成の ループ
      var c = ensure();
      if (!c || bgmTimer) return;
      bgmStep = 0;
      bgmNext = c.currentTime + 0.1;
      bgmGain.gain.cancelScheduledValues(c.currentTime);
      bgmGain.gain.setValueAtTime(0.0001, c.currentTime);
      bgmGain.gain.exponentialRampToValueAtTime(1, c.currentTime + 0.6);
      bgmTimer = setInterval(schedule, 60);
      schedule();
    },
    bgmStop: function (keepWanted) {
      if (!keepWanted) { bgmWanted = false; musWant = null; }
      musApply();
      if (bgmTimer) { clearInterval(bgmTimer); bgmTimer = null; }
      if (ctx && bgmGain) {
        bgmGain.gain.cancelScheduledValues(ctx.currentTime);
        bgmGain.gain.setValueAtTime(bgmGain.gain.value || 0.0001, ctx.currentTime);
        bgmGain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.25);
      }
    },
    // 音量（設定の つまみ）を 反映
    volumes: function () {
      if (!ctx) return;
      [[master, SE_BASE * volOf('seVol')], [bgmBus, volOf('bgmVol')]].forEach(function (p) {
        var t = ctx.currentTime; p[0].gain.cancelScheduledValues(t); p[0].gain.setValueAtTime(p[0].gain.value, t); p[0].gain.linearRampToValueAtTime(p[1], t + 0.08);
      });
    },
    vol: function () { return ctx ? { se: master.gain.value, bgm: bgmBus.gain.value } : null; },
    // 設定を変えたとき鳴っている BGM に反映
    refresh: function () {
      HM.sound.volumes();
      musApply();
      if (!bgmOn()) HM.sound.bgmStop(true);
      else if (bgmWanted && !bgmTimer && musFailed('play')) HM.sound.bgmStart();
    },
    isBgmPlaying: function () { return !!bgmTimer || (bgmWanted && bgmOn() && !musFailed('play')); },
    /* opts: { bpm, chords:[[f,f,f]…], pattern:[…], vol } */
    setBgm: function (opts) {
      if (opts.bpm) STEP = 60 / opts.bpm / 2;
      if (opts.chords) CHORDS = opts.chords;
      if (opts.pattern) PATTERN = opts.pattern;
      if (opts.vol) BGM_VOL = opts.vol;
    }
  };
  /* 軽い振動（対応端末だけ。iPhone などは何もしない） */
  HM.vibrate = function (ms) {
    if (!HM.store || !HM.store.settings().vibe) return;
    if (navigator.userActivation && !navigator.userActivation.hasBeenActive) return; // まだ さわっていない ページでは ふるわせない
    if (navigator.vibrate) { try { navigator.vibrate(ms); } catch (e) { /* noop */ } }
  };
  /* BGM：控えめな短いループ（ゲームごとに HM.sound.setBgm で 速さと和音を変えられる） */
  var STEP = 60 / 112 / 2; // 8分音符
  var BGM_VOL = 0.024;
  var CHORDS = [
    [261.63, 329.63, 392.0],  // C
    [220.0, 261.63, 329.63],  // Am
    [174.61, 220.0, 261.63],  // F
    [196.0, 246.94, 293.66]   // G
  ];
  var PATTERN = [0, 1, 2, 1, 2, 1, 0, 2];
  function schedule() {
    if (!ctx) return;
    while (bgmNext < ctx.currentTime + 0.25) {
      var bar = Math.floor(bgmStep / 8) % CHORDS.length;
      var s = bgmStep % 8;
      var ch = CHORDS[bar];
      var f = ch[PATTERN[s]] * 2;
      tone(f, bgmNext, STEP * 0.9, 'triangle', BGM_VOL, bgmGain);
      if (s === 0 || s === 4) tone(ch[0] / 2, bgmNext, STEP * 3.6, 'sine', 0.05, bgmGain);
      bgmNext += STEP;
      bgmStep = (bgmStep + 1) % (8 * CHORDS.length);
    }
  }
  document.addEventListener('visibilitychange', function () {
    if (!ctx) return;
    if (document.hidden) { try { ctx.suspend(); } catch (e) { /* noop */ } }
    else if (ctx.state !== 'running') { try { ctx.resume(); } catch (e) { /* noop */ } }
  });
})();
