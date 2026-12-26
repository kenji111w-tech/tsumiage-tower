#!/usr/bin/env python3
"""タワースタック：BGM を FM 音源に（js/kyu-fm.js・js/fm-songs.js）の 確かめ。 python3 tests/test_fm.py
  1  エンジン（KyuFM v1・KYUPPO WORKS の 写しと 同じ）・曲 1つ「月夜の 足場」・1周 60〜90 秒・m4a は なし
  2  タップの 前は 音を 出さない（AudioContext を 作らない）。曲は 前もって 書き出すだけ（OfflineAudioContext）
  3  遊ぶ 間：切れ目なく ループ（loop・バッファの 長さ＝ループの 長さ・128 サンプルの 倍数）・ピーク ≤ -1 dBFS
  4  音量：BGM と 効果音が 別（設定の つまみ・端末に 保存・読みなおしても 同じ）。BGM オフでも 効果音は 鳴る
  5  おわると 曲を 0.5 秒で 小さくして 止める
  6  ループの つなぎ目：1周の 書き出し と 2周 つづけて 書き出したもの の まん中が 同じ
  7  同時に 鳴る FM の 声は 6 まで（上限を 3 に すると 3 まで）
  8  効果音は 矩形波（ノイズは そのまま）
  9  書き出せない ブラウザ（OfflineAudioContext なし）は 前の 合成の ループ
  10 ページの エラー 0"""
import functools, http.server, json, os, re, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw as KIT
KIT.install()
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
KEY = 'tsumiage-tower.v2'
SONGS = ['play']
res = []
def ok(c, name, d=''):
    res.append(bool(c)); print(('  OK  ' if c else '  NG  ') + name + (('  … ' + str(d)[:400]) if d and not c else ''), flush=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=REPO)); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]

def seed(extra=None):
    st = {'se': True, 'bgm': True, 'cvd': False, 'vibe': False}; st.update(extra or {})
    d = json.dumps({'v': 2, 'tutorial': {'tower': True}, 'settings': st})
    return "if(!sessionStorage.getItem('__s')){ localStorage.setItem(%s, %s); sessionStorage.setItem('__s','1'); }" % (json.dumps(KEY), json.dumps(d))
SPY = """(()=>{ window.__acNew = 0; for (const k of ['AudioContext','webkitAudioContext']) { const A = window[k]; if (!A) continue;
  window[k] = new Proxy(A, { construct(t, a) { const c = Reflect.construct(t, a); window.__acNew++; window.__ac = c; return c; } }); }
  window.__ramps = []; const R = AudioParam.prototype.linearRampToValueAtTime;
  AudioParam.prototype.linearRampToValueAtTime = function (v, t) { if (window.__ac) window.__ramps.push([v, t - window.__ac.currentTime]); return R.call(this, v, t); }; })();"""
SE_NAMES = re.findall(r'^\s{4}(\w+): function \(t', open(os.path.join(REPO, 'js/sound.js'), encoding='utf-8').read(), re.M)

def page(b, init):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True)
    ctx.add_init_script(init)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function('window.HM && HM.sound && window.__tower', timeout=15000)
    return ctx, pg, errs

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = page(b, seed() + SPY)
    print('[1] エンジン・曲')
    eng = open(os.path.join(REPO, 'js/kyu-fm.js'), encoding='utf-8').read()
    master = '/home/claude/brand/fm/kyu-fm.js'
    ok(not os.path.exists(master) or open(master, encoding='utf-8').read() == eng, 'js/kyu-fm.js は KYUPPO WORKS の 写しと 同じ（音色の つまみは そのまま）')
    ok(not os.path.exists(os.path.join(REPO, 'audio')) and not os.path.exists(os.path.join(REPO, 'js/kyu-music.js')), 'm4a の 曲と kyu-music.js は もう ない')
    r = pg.evaluate("""()=>({ v: KyuFM.version, ids: Object.keys(KYU_FM_SONGS), maxV: KyuFM.CONFIG.maxVoices,
      len: Object.fromEntries(Object.entries(KYU_FM_SONGS).map(([k,s])=>[k, s.bars*(s.beats||4)*60/s.bpm])) })""")
    ok(r['v'] == 1 and r['ids'] == SONGS and r['maxV'] == 6, 'KyuFM v1・曲 %d つ・声 6' % len(SONGS), r)
    ok(all(60 <= x <= 90 for x in r['len'].values()), 'どの 曲も 1周 60〜90 秒', r['len'])

    print('[2] タップの 前')
    pg.wait_for_function("KyuFM.cache.play && (KyuFM.cache.play.then(r=>{window.__pre=r.stats}), window.__pre)", timeout=20000)
    r = pg.evaluate("()=>({ ac: window.__acNew, m: HM.sound.music() })")
    ok(r['ac'] == 0 and not r['m']['unlocked'] and r['m']['playing'] is None, 'タップの 前は AudioContext を 作らない（音を 出さない）', r)
    ok(pg.evaluate('window.__pre.sec') > 60, '曲は 前もって 書き出しておく（音は 出さない）')

    print('[3] 遊ぶ 間')
    pg.click('#start'); pg.wait_for_function("HM.sound.music().playing === 'play'", timeout=15000)
    r = pg.evaluate("""async ()=>{ const m = HM.sound.music(), R = await KyuFM.cache.play, d = R.buffer.getChannelData(0); let pk = 0; for (let i = 0; i < d.length; i++) pk = Math.max(pk, Math.abs(d[i]));
      return { loop: m.loop, dur: R.buffer.duration, frames: R.buffer.length, peakDb: 20 * Math.log10(pk), stats: m.stats, ac: window.__acNew }; }""")
    ok(r['loop']['loop'] and abs(r['loop']['end'] - r['dur']) < 1e-9 and r['frames'] % 128 == 0 and 60 <= r['dur'] <= 90, 'バッファを そのまま 切れ目なく ループ（128 サンプルの 倍数）', r)
    ok(r['peakDb'] <= -1 and r['stats']['maxVoices'] <= 6, 'ピーク ≤ -1 dBFS・声 ≤ 6', r)
    ok(r['ac'] == 1, 'AudioContext は 1つ（効果音と 同じ）', r)

    print('[4] 音量')
    pg.evaluate("HM.store.setVolume('bgmVol', 30); HM.sound.volumes()"); pg.wait_for_timeout(250)
    v1 = pg.evaluate('HM.sound.vol()')
    pg.evaluate("HM.store.setVolume('seVol', 50); HM.sound.volumes(); HM.sound.play('tap')"); pg.wait_for_timeout(250)
    v2 = pg.evaluate('HM.sound.vol()')
    ok(abs(v1['bgm'] - 0.3) < 0.01 and abs(v1['se'] - 0.9) < 0.01, 'BGM の 音量だけ 変わる', v1)
    ok(abs(v2['se'] - 0.45) < 0.01 and abs(v2['bgm'] - 0.3) < 0.01, '効果音の 音量だけ 変わる', v2)
    st = pg.evaluate('JSON.parse(localStorage.getItem(%s)).settings' % json.dumps(KEY))
    ok(st.get('bgmVol') == 30 and st.get('seVol') == 50, '端末に 保存', st)
    pg.evaluate("HM.store.settings().bgm = false; HM.sound.refresh()"); pg.wait_for_timeout(200)
    played = pg.evaluate("(()=>{ const c = window.__acNew; let n = 0; const O = window.__ac.createOscillator.bind(window.__ac); window.__ac.createOscillator = () => { n++; return O(); }; HM.sound.play('tap'); window.__ac.createOscillator = O; return n; })()")
    ok(not pg.evaluate('HM.sound.music().enabled') and played > 0, 'BGM オフ：曲は 止まる・効果音は 鳴る', played)
    pg.evaluate("HM.store.settings().bgm = true; HM.sound.refresh()")
    pg.wait_for_function("HM.sound.music().playing === 'play'", timeout=5000)

    print('[8] 効果音は 矩形波')
    r = pg.evaluate("""(names)=>{ const P = OscillatorNode.prototype, d = Object.getOwnPropertyDescriptor(P, 'type'), seen = [];
      Object.defineProperty(P, 'type', { configurable: true, get() { return d.get.call(this); }, set(v) { seen.push(v); d.set.call(this, v); } });
      try { names.forEach(n => HM.sound.play(n, 3)); } finally { Object.defineProperty(P, 'type', d); } return seen; }""", SE_NAMES)
    ok(len(SE_NAMES) > 15 and len(r) > 20 and set(r) == {'square'}, '効果音（%d 種）の 音色は ぜんぶ square' % len(SE_NAMES), sorted(set(r)))

    print('[5] おわると 0.5 秒で 小さくして 止める')
    pg.evaluate('window.__ramps = []; __tower.dropAt(400)'); pg.wait_for_selector('#scr-result:not([hidden])', timeout=8000)
    r = pg.evaluate("({ m: HM.sound.music(), ramps: window.__ramps })")
    fades = [x for x in r['ramps'] if x[0] == 0 and 0.4 < x[1] < 0.6]
    ok(r['m']['want'] is None and r['m']['playing'] is None and fades, '前の 曲を 0.5 秒で 消す', r)

    print('[6・7] ループの つなぎ目・声の 数')
    r = pg.evaluate("""async ()=>{ const out = {};
      for (const id of Object.keys(KYU_FM_SONGS)) { const S = KYU_FM_SONGS[id], q = KyuFM.sequence(S), al = KyuFM.allocate(q.events, q.len); out[id] = { max: KyuFM.maxOverlap(al.notes, -1e9, 1e9) };
        const B = S.bars, dbl = v => Array.isArray(v) && v.length === B ? v.concat(v) : v, S2 = Object.assign({}, S, { bars: 2 * B });
        ['chords','mel','counter','bass','pad','arp','drums'].forEach(k => { if (S[k] !== undefined) S2[k] = dbl(S[k]); }); if (S.crashAt) S2.crashAt = S.crashAt.concat(S.crashAt.map(x => x + B));
        const a = await KyuFM.render(S, { fixedNoise: true }), n = a.buffer.length, c = await KyuFM.render(S2, { fixedNoise: true, loopFrames: 2 * n }), d = a.buffer.getChannelData(0), e = c.buffer.getChannelData(0);
        let m = 0; for (let j = -3000; j < 3000; j++) m = Math.max(m, Math.abs(d[(j + n) % n] - e[n + j])); out[id].seam = m; }
      const keep = KyuFM.CONFIG.maxVoices; KyuFM.CONFIG.maxVoices = 3; const q = KyuFM.sequence(KYU_FM_SONGS[Object.keys(KYU_FM_SONGS)[0]]); out.cap3 = KyuFM.maxOverlap(KyuFM.allocate(q.events, q.len).notes, -1e9, 1e9); KyuFM.CONFIG.maxVoices = keep;
      return out; }""")
    ok(all(r[k]['max'] <= 6 for k in SONGS), 'FM の 声は どの 曲も 同時に 6 まで', r)
    ok(r['cap3'] <= 3, '上限を 3 に すると 3 まで（うばう しくみ）', r['cap3'])
    ok(all(r[k]['seam'] < 1e-3 for k in SONGS), 'ループの つなぎ目 = 2周 つづけて 鳴らした ときと 同じ（切れ目なし）', r)
    ok(not errs, 'ページの エラー 0', errs); ctx.close()

    print('[4b] 読みなおしても 音量は 同じ')
    ctx, pg, errs = page(b, seed({'bgmVol': 40, 'seVol': 70}) + SPY)
    r = pg.evaluate("""()=>({ ui: Array.from(document.querySelectorAll('[data-vol]')).map(e => [e.getAttribute('data-vol'), e.value]) })""")
    pg.click('#start'); pg.wait_for_function("HM.sound.music().playing === 'play'", timeout=15000); pg.wait_for_timeout(150)
    v = pg.evaluate('HM.sound.vol()')
    ok(dict(r['ui']) == {'bgmVol': '40', 'seVol': '70'} and abs(v['bgm'] - 0.4) < 0.01 and abs(v['se'] - 0.63) < 0.01, '設定の つまみと 音量が 保存した 値', (r, v))
    ok(not errs, 'ページの エラー 0', errs); ctx.close()

    print('[9] 書き出せない ブラウザ')
    ctx, pg, errs = page(b, seed() + 'window.OfflineAudioContext = undefined; window.webkitOfflineAudioContext = undefined;')
    pg.click('#start'); pg.wait_for_timeout(600)
    ok(pg.evaluate('HM.sound.music()') is None and pg.evaluate('HM.sound.isBgmPlaying()'), '前の 合成の ループで 鳴る')
    ok(not errs, 'ページの エラー 0', errs); ctx.close()
    b.close()
print('%d 件中 %d 件 OK' % (len(res), sum(res)))
sys.exit(0 if all(res) else 1)
