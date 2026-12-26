#!/usr/bin/env python3
"""タワースタック 磨き（設定書 v1・大人）の テスト。 python3 tests/test_polish.py
FM 音源の 曲「月夜の 足場」（遊ぶ 間だけ・BGM の スイッチ・やめると 止まる）・ファンファーレで 小さく・iOS の もどし・大人の 色"""
import functools, http.server, json, os, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw as KIT
KIT.install()
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
res = []
def ok(c, name, d=''):
    res.append(bool(c)); print(('  OK  ' if c else '  NG  ') + name + (('  … ' + str(d)) if d and not c else ''), flush=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=REPO)); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
ok(not os.path.exists(os.path.join(REPO, 'audio')) and os.path.exists(os.path.join(REPO, 'js/fm-songs.js')), '曲は FM 音源（js/fm-songs.js）・m4a は なし')
src = open(os.path.join(REPO, 'js/sound.js')).read()
ok("audioSession" in src and "state !== 'running'" in src and 'capture: true' in src, 'iOS：playback・interrupted も 次の タップで もどす')
SEED = json.dumps({'v': 2, 'tutorial': {'tower': True}, 'settings': {'se': True, 'bgm': True, 'cvd': False, 'vibe': False}})
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True)
    ctx.add_init_script("if(!sessionStorage.getItem('__s')){ localStorage.setItem('tsumiage-tower.v2', %s); sessionStorage.setItem('__s','1'); }" % json.dumps(SEED))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(400)
    ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--kyu-bg').trim()") == '#14121C', '大人の 夜の 色（#14121C）')
    m = pg.evaluate('HM.sound.music()')
    ok(m and not m.get('want'), 'タイトルでは 曲なし（前と 同じ）', m)
    pg.click('#start'); pg.wait_for_function("HM.sound.music().playing === 'play'", timeout=15000)
    m = pg.evaluate('HM.sound.music()')
    ok(m.get('want') == 'play' and m.get('playing') == 'play' and m.get('enabled') and abs(m.get('target') - 0.17) < 1e-6, '遊ぶ 間：FM の 曲が 鳴る（合成の ループは 鳴らさない）', m)
    ok(pg.evaluate('HM.sound.isBgmPlaying()'), 'isBgmPlaying')
    pg.evaluate("HM.sound.play('best')"); ok(pg.evaluate('HM.sound.music().ducked'), '自己ベストの ファンファーレ中は 曲を 小さく')
    pg.evaluate("HM.store.settings().bgm = false; HM.sound.refresh()")
    ok(not pg.evaluate('HM.sound.music().enabled') and not pg.evaluate('HM.sound.isBgmPlaying()'), 'BGM オフで 曲が 止まる')
    pg.evaluate("HM.store.settings().bgm = true; HM.sound.refresh()")
    pg.evaluate('__tower.dropAt(400)'); pg.wait_for_selector('#scr-result:not([hidden])', timeout=8000)
    ok(pg.evaluate('HM.sound.music().want') is None and not pg.evaluate('HM.sound.isBgmPlaying()'), 'おわると 曲が 止まる')
    ctx.close(); b.close()
ok(not errs, 'ページエラー 0', errs)
print('%d 件中 %d 件 OK' % (len(res), sum(res)))
sys.exit(0 if all(res) else 1)
