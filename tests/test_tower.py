"""タワースタック（積み上げタワー）の通しテスト（Playwright / python）
使い方:  python3 tests/test_tower.py [--no-shots] [名前の一部]"""
import json
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import (BROKEN, NO_STORAGE, check, new_page, no_overflow, page_errors, pwa_checks,
                     shot, start_server, stored, common_checks)
import helpers
helpers.KEY = "tsumiage-tower.v2"

R = "tsumiage-tower/"
QUIET = {"tutorial": {"tower": True}, "settings": {"se": False, "bgm": False}}


def st(pg):
    return pg.evaluate("__tower.state()")


def drop(pg, dx):
    pg.evaluate("__tower.dropAt(%s)" % json.dumps(dx))


def wait_result(pg):
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=6000)
    pg.wait_for_timeout(550)  # 結果が出た直後の タップは むし（連打よけ）


def test_first_play(browser, base):
    print("[1] お手本 → プレイ（パーフェクト・削れ・幅の回復・速さ）→ 結果・記録・スタンプ・バッジ")
    ctx, pg = new_page(browser, base)
    pg.goto(base + R)
    check("最初の1回は お手本が出る", pg.is_visible("#tut"))
    pg.wait_for_selector("#tut-actions:not([hidden])", timeout=12000)
    check("お手本：パーフェクトを見せる", pg.is_visible("#tut-pf"))
    pg.click("#tut-start")
    check("お手本を見たことを保存", stored(pg)["tutorial"].get("tower") is True)
    check("プレイ画面・0段", pg.is_visible("#scr-play") and st(pg)["floors"] == 0 and pg.inner_text("#floors") == "0")
    C = pg.evaluate("__tower.C")
    s0 = st(pg)
    check("最初のブロックは土台の幅", s0["moverW"] == C["BASE_W"])
    pg.wait_for_timeout(300)
    s1 = st(pg)
    check("ブロックが動いている（60fps のループ）", abs(s1["moverX"] - s0["moverX"]) > 10, (s0["moverX"], s1["moverX"]))
    # パーフェクト（許容 ±4）
    drop(pg, C["PERFECT_PX"])
    s = st(pg)
    check("ずれ 4 は パーフェクト：幅そのまま・れんぞく1", s["floors"] == 1 and s["topW"] == C["BASE_W"] and s["combo"] == 1, s)
    # はみ出しは削れる
    drop(pg, C["PERFECT_PX"] + 1)
    s = st(pg)
    check("ずれ 5 は 削れる（幅 -5）・れんぞく 0", s["topW"] == C["BASE_W"] - 5 and s["combo"] == 0, s)
    drop(pg, -20)
    s = st(pg)
    w_before = s["topW"]
    check("左に はみ出しても 削れる", w_before == C["BASE_W"] - 25, s)
    # 3連続パーフェクトで 幅が少し回復
    drop(pg, 0); drop(pg, -2)
    check("2れんでは まだ 回復しない", st(pg)["topW"] == w_before)
    drop(pg, 3)
    s = st(pg)
    check("3れん パーフェクトで 幅が %d もどる" % C["RECOVER_W"], s["topW"] == w_before + C["RECOVER_W"] and s["combo"] == 3, s)
    check("連続表示 PERFECT ×3", pg.inner_text("#t-combo") == "PERFECT ×3")
    # 速さ
    sp = pg.evaluate("[__tower.speedFor(0), __tower.speedFor(10), __tower.speedFor(19), __tower.speedFor(500)]")
    check("だん数が ふえると 速くなる（上限あり）", sp[0] < sp[1] < sp[2] and sp[3] == C["SPEED_MAX"], sp)
    check("いまの速さ＝だん数の速さ", abs(st(pg)["speed"] - sp[0] - C["SPEED_ADD"] * st(pg)["floors"]) < 0.01)
    # 高さの たとえ（3だん＝9m で 2かいだての いえ こえ）
    pg.wait_for_timeout(100)
    check("高さの たとえ（6段＝18m → 2階建ての家 超え）", "2階建ての家" in pg.inner_text("#banner") and pg.inner_text("#meters") == "18m",
          pg.inner_text("#banner"))
    for _ in range(6):
        drop(pg, 0)
    pg.wait_for_timeout(400)
    shot(pg, "tower-play.png")
    # 重ならない → おしまい
    drop(pg, 500)
    check("重ならなかったら おしまい", st(pg)["over"] is True)
    wait_result(pg)
    floors = 12
    check("結果：12だん・36m", pg.inner_text("#res-num").startswith("12") and "36m" in pg.inner_text("#res-score"), pg.inner_text("#res-score"))
    check("タワー全体の縮小図（PNG）", pg.evaluate("document.querySelector('#whole-img').src.startsWith('data:image/png')")
          and pg.evaluate("document.querySelector('#whole-img').naturalHeight") == 760)
    check("画像を ほぞん（ダウンロードのリンク）", (pg.get_attribute("#save-png", "download") or "").endswith("12f.png")
          and pg.get_attribute("#save-png", "href").startswith("data:image/png"))
    check("高さの たとえ（結果）", "10階建てのビル" in pg.inner_text("#height-cmp") and "次は 奈良の大仏殿" in pg.inner_text("#height-cmp"), pg.inner_text("#height-cmp"))
    check("パーフェクト回数・最大れんぞく", pg.inner_text("#res-perfect").startswith("10") and pg.inner_text("#res-combo").startswith("9"),
          (pg.inner_text("#res-perfect"), pg.inner_text("#res-combo")))
    data = stored(pg)
    m = data["games"]["tower"]["modes"]["normal"]
    check("記録（ベスト・前回・日ごと）が tsumiage-tower.v2 に", m["best"] == floors and m["last"]["combo"] == 9 and m["plays"] == 1 and len(m["daily"]) == 1)
    today = pg.evaluate("HM.today()")
    check("スタンプ", "tower" in data["stamps"].get(today, []))
    check("バッジ：10だん・パーフェクト5れん", set(data["badges"]["tower"].keys()) == {"t10", "p5"}, data.get("badges"))
    check("新しいバッジの表示", pg.locator("#new-badges .badge-item").count() == 2)
    text = pg.inner_text("#share-text")
    check("共有文（段・m・ランク・精度・たとえ・連続・URL）", "12段（36m）" in text and "精度 83%" in text and "ランク D" in text and "10階建てのビル（約30m）超え" in text and "最高 9連続" in text and "/tsumiage-tower/" in text, text)
    check("結果：精度 83%・ランク", pg.inner_text("#res-rate").startswith("83") and pg.inner_text("#res-grade").endswith("D"), pg.inner_text("#res-grade"))
    check("LINE で送る", pg.get_attribute("#share-line", "href").startswith("https://line.me/R/share?text="))
    check("グラフ・前回比較（はじめて）", pg.locator("#res-graph .spark .pt").count() == 1 and "初記録" in pg.inner_text("#res-cmp"))
    pg.wait_for_timeout(500)
    shot(pg, "tower-result-full.png", full=True)
    # もう一回：1タップで すぐ
    box = pg.locator("#again").bounding_box()
    check("もう一回は 画面の下（親指の位置）に大きく", box["y"] + box["height"] <= 844 and box["y"] > 844 * 0.75 and box["height"] >= 60, box)
    pg.click("#again")
    check("もう一回で すぐ 0段から（遊び方なし）", pg.is_visible("#scr-play") and st(pg)["floors"] == 0 and pg.is_hidden("#tut"))
    check("ベストの段数を表示", pg.inner_text("#t-best") == "ベスト 12段")
    for _ in range(13):
        drop(pg, 0)
    pg.wait_for_timeout(100)
    check("ベストを超えると表示", "自己ベスト超え" in pg.inner_text("#banner"), pg.inner_text("#banner"))
    drop(pg, -400)
    wait_result(pg)
    res = pg.inner_text("#scr-result")
    check("2回目：ベスト更新・前回との差", "自己ベスト更新" in res and "▲+1" in pg.inner_text("#res-cmp"), pg.inner_text("#res-cmp"))
    check("10連続パーフェクトの実績", "p10" in stored(pg)["badges"]["tower"])
    pg.click("#res-ready")
    check("タイトル画面に ベスト・前回・プレイ回数", "13段" in pg.inner_text("#best-label") and "13段" in pg.inner_text("#last-label") and "2回" in pg.inner_text("#plays-label"))
    check("実績数（タイトル画面）", pg.inner_text("#badge-mini") == "3/12")
    pg.click("#open-records")
    check("記録画面（ノーマル・ハード・グラフ）", pg.is_visible("#records") and pg.locator("#records .spark").count() == 2 and "13" in pg.inner_text("#records"))
    stt = pg.inner_text("#tower-stats")
    check("通算の統計（段数 25・パーフェクト 23・率 92%・最高 13連）", "25段" in stt.replace("\t", "").replace("\n", "") and "92%" in stt.replace("\t", "").replace("\n", "") and "13連" in stt.replace("\t", "").replace("\n", ""), stt)
    pg.click("#records [data-close]")
    pg.click("#open-badges")
    check("実績一覧（12個・解除 3）", pg.locator("#badges .badge-item").count() == 12 and pg.locator("#badges .badge-item.got").count() == 3)
    pg.click("#badges [data-close]")
    pg.click("#open-stamps")
    check("スタンプカード", pg.locator("#stampcard .cal-cell.stamped").count() == 1)
    pg.click("#stampcard [data-close]")
    common_checks(pg, "タワースタック")
    ctx.close()


def test_wobble_and_sky(browser, base):
    print("[2] 20段以降の ゆらぎ・背景（黄昏→夜→成層圏→宇宙）・高い所の写真")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    pg.evaluate("Math.random = function(){ return 0.1; }")
    for _ in range(18):
        drop(pg, 0)
    pg.wait_for_timeout(2500)
    check("20段より前は 速さが かわらない", st(pg)["mul"] == 1, st(pg))
    for _ in range(4):
        drop(pg, 0)
    pg.wait_for_timeout(2500)
    s = st(pg)
    check("20段から 往復の速さが かわる", s["floors"] >= 20 and abs(s["mul"] - 1) > 0.05, s)
    sky = pg.evaluate("[0, 30, 55, 80].map(function(f){ var s = __tower.skyAt(f); return s.top; })")
    C = pg.evaluate("__tower.C")
    check("背景の色：黄昏・夜・成層圏・宇宙", sky[0] == C["SKY"][0]["top"] and sky[1] == C["SKY"][2]["top"] and sky[2] == C["SKY"][3]["top"] and sky[3] == C["SKY"][4]["top"], sky)
    # 夕焼け
    for _ in range(18):
        drop(pg, 0)
    pg.evaluate("__tower.jumpCam()")
    pg.wait_for_timeout(200)
    pg.evaluate("__tower.freeze(true)")
    shot(pg, "tower-play-night.png")
    pg.evaluate("__tower.freeze(false)")
    for _ in range(50):
        drop(pg, 0)
    pg.wait_for_timeout(300)
    check("80段で 成層圏の先へ（表示）", "成層圏" in pg.inner_text("#banner") or st(pg)["floors"] >= 80)
    drop(pg, 7)
    pg.evaluate("__tower.jumpCam()")
    pg.wait_for_timeout(250)
    pg.evaluate("__tower.freeze(true)")
    shot(pg, "tower-play-space.png")
    px = pg.evaluate("""(function(){ var c=document.getElementById('cv'); var d=c.getContext('2d').getImageData(5,5,1,1).data; return [d[0],d[1],d[2]]; })()""")
    check("高い所は 宇宙の色（暗い）", sum(px) < 120, px)
    pg.evaluate("__tower.freeze(false)")
    drop(pg, 600)
    wait_result(pg)
    pg.wait_for_timeout(300)
    shot(pg, "tower-result.png")
    pg.evaluate("document.querySelector('.tower-whole').scrollIntoView()")
    pg.wait_for_timeout(200)
    shot(pg, "tower-result-tower.png")
    b = stored(pg)["badges"]["tower"]
    check("実績：30・50段・成層圏・精密施工", all(k in b for k in ("t30", "t50", "space", "rate80")), b)
    check("共有文に ピラミッド・ランク S", "ピラミッド" in pg.inner_text("#share-text") and "ランク S" in pg.inner_text("#share-text"), pg.inner_text("#share-text"))
    ctx.close()


def test_input(browser, base):
    print("[3] 入力：タップ・クリック・スペースキー・やめる")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    pg.wait_for_timeout(200)
    pg.tap("#cv", position={"x": 200, "y": 500})
    pg.wait_for_timeout(50)
    f1 = st(pg)["floors"] + (1 if st(pg)["over"] else 0)
    check("画面タップで 落ちる", f1 == 1, st(pg))
    if not st(pg)["over"]:
        pg.tap("#cv", position={"x": 200, "y": 500})
        check("すぐの2度押しは無視（ダブルタップ対策）", st(pg)["floors"] == 1)
        pg.wait_for_timeout(150)
        pg.keyboard.press("Space")
        pg.wait_for_timeout(50)
        s = st(pg)
        check("スペースキーでも 落ちる", s["floors"] == 2 or s["over"], s)
    ctx.close()
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET), touch=False)
    pg.goto(base + R)
    pg.click("#start")
    pg.wait_for_timeout(200)
    pg.mouse.click(200, 500)
    pg.wait_for_timeout(50)
    s = st(pg)
    check("マウスの クリックでも 落ちる（PC）", s["floors"] == 1 or s["over"], s)
    pg.click("#quit")
    check("中断するとタイトル画面（記録しない）", pg.is_visible("#scr-ready") and (stored(pg) or {}).get("games", {}).get("tower", {}).get("modes", {}).get("normal", {}).get("plays", 0) == 0)
    ctx.close()


def test_broken_storage(browser, base):
    print("[4] localStorage が空・壊れている・使えない")
    cases = dict(BROKEN)
    cases["空"] = None
    for name, raw in cases.items():
        ctx, pg = new_page(browser, base, storage=raw)
        pg.goto(base + R)
        if pg.is_visible("#tut"):
            pg.click("#tut-skip")
        pg.click("#start")
        drop(pg, 0); drop(pg, 3); drop(pg, 999)
        wait_result(pg)
        d = stored(pg)
        check("記録が %s でも 遊べて 保存できる" % name, pg.inner_text("#res-num").startswith("2") and d["games"]["tower"]["modes"]["normal"]["best"] == 2)
        ctx.close()
    ctx, pg = new_page(browser, base, init=NO_STORAGE)
    pg.goto(base + R)
    pg.click("#tut-skip")
    pg.click("#start")
    drop(pg, 0); drop(pg, 999)
    wait_result(pg)
    check("localStorage が使えなくても 遊べる", pg.inner_text("#res-num").startswith("1"))
    ctx.close()


def test_widths(browser, base):
    print("[5] 幅 320 / 390 / 430：はみ出さない")
    for w, h in ((320, 568), (390, 844), (430, 932)):
        ctx, pg = new_page(browser, base, width=w, height=h, storage=json.dumps(QUIET))
        pg.goto(base + R)
        ok_ready = no_overflow(pg)
        pg.click("#start")
        pg.wait_for_timeout(100)
        cw = pg.evaluate("document.getElementById('cv').getBoundingClientRect().width")
        ok_play = no_overflow(pg) and abs(cw - w) < 1
        quit_box = pg.locator("#quit").bounding_box()
        for _ in range(5):
            drop(pg, 6)
        drop(pg, 999)
        wait_result(pg)
        ok_res = no_overflow(pg)
        check("幅 %d：はじめ・プレイ・結果で はみ出さない" % w, ok_ready and ok_play and ok_res and quit_box["x"] >= 0, (ok_ready, ok_play, ok_res, cw))
        ctx.close()


def test_settings_pwa(browser, base):
    print("[6] 設定（効果音・BGM・色の見分けサポート・振動）・ホーム画面用")
    ctx, pg = new_page(browser, base, storage=json.dumps({"tutorial": {"tower": True}}),
                      init="window.__vib=[]; navigator.vibrate=function(p){ window.__vib.push(p); return true; };")
    pg.goto(base + R)
    pg.click("#start")
    pg.wait_for_timeout(300)
    check("BGM が鳴る（設定 ON）", pg.evaluate("HM.sound.isBgmPlaying()"))
    drop(pg, 0)
    check("振動（対応端末）", pg.evaluate("window.__vib.length") >= 1)
    pg.click("#quit")
    check("やめると BGM が止まる", not pg.evaluate("HM.sound.isBgmPlaying()"))
    pg.click("#open-settings")
    for k in ("se", "bgm", "cvd", "vibe"):
        pg.click('[data-setting="%s"]' % k)
    s = stored(pg)["settings"]
    check("設定を保存（効果音 OFF・BGM OFF・色 ON・振動 OFF）", s == {"se": False, "bgm": False, "cvd": True, "vibe": False, "seVol": 100, "bgmVol": 100}, s)   # 音量（FM の BGM と 同時に 追加）は ふだん 100
    check("色の見分けサポート：html.cvd", pg.evaluate("document.documentElement.classList.contains('cvd')"))
    pg.click("#settings [data-close]")
    pg.evaluate("window.__vib=[]")
    pg.click("#start")
    drop(pg, 0)
    check("振動 OFF なら 振動しない・BGM OFF", pg.evaluate("window.__vib.length") == 0 and not pg.evaluate("HM.sound.isBgmPlaying()"))
    ctx.close()
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET), init="delete Navigator.prototype.vibrate;")
    pg.goto(base + R)
    pg.click("#start")
    drop(pg, 0)
    check("振動できない端末（iPhone など）でも エラーなし", st(pg)["floors"] == 1)
    pwa_checks(pg, R)
    check("トップへのリンクがない", pg.locator("#home-link").count() == 0 and pg.locator("#home-btn").count() == 0)
    ctx.close()


def test_thin_quit_guard(browser, base):
    print("[7] 細い ブロック・くずれた後の やめる・結果の 直後の 連打")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    C = pg.evaluate("__tower.C")
    drop(pg, C["BASE_W"] - 3)      # 幅 3 だけ のこる
    s = st(pg)
    check("幅 3 の ブロック", abs(s["topW"] - 3) < 1e-6 and not s["over"], s)
    drop(pg, 3.5)                   # ずれ 3.5（許容 4 いない）だが 重なっていない
    s = st(pg)
    check("細いブロック：重なっていなければ パーフェクトにならず終了", s["over"] and s["perfects"] == 0, s)
    ctx.close()
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    drop(pg, C["BASE_W"] - 0.5)     # 重なり 0.5（見えない ほど せまい）
    check("見えない ほど せまい 重なりは おしまい", st(pg)["over"])
    ctx.close()
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    pg.goto(base + R)
    pg.click("#start")
    for _ in range(3):
        drop(pg, 0)
    drop(pg, 999)
    pg.click("#quit")              # くずれる 演出中に やめる
    pg.wait_for_timeout(1500)
    d = stored(pg)["games"]["tower"]["modes"]["normal"]
    check("崩れた後に中断しても 記録・スタンプは残る（1回だけ）", d["plays"] == 1 and d["best"] == 3 and pg.is_visible("#scr-ready")
          and "tower" in stored(pg)["stamps"][pg.evaluate("HM.today()")], d)
    # 結果の 直後の タップは むし
    pg.click("#start")
    drop(pg, 0); drop(pg, 999)
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=6000)
    pg.evaluate("document.querySelector('#again').click()")
    check("結果が 出た 直後の タップでは もう一回 しない（連打よけ）", pg.is_visible("#scr-result"))
    pg.wait_for_timeout(550)
    pg.click("#again")
    check("すこし たてば もう一回 できる", pg.is_visible("#scr-play"))
    ctx.close()


def test_migrate_hard(browser, base):
    print("[8] hima.v1 からの引き継ぎ・ハードモード")
    today = "2026-12-12"
    legacy = {"v": 1, "settings": {"se": False, "bgm": False, "cvd": True, "vibe": True}, "tutorial": {"tower": True, "shop": True},
              "games": {"tower": {"modes": {"normal": {"best": 21, "last": {"score": 9, "d": today, "combo": 3}, "plays": 4,
                                                        "daily": {today: 21}, "history": [{"score": 21, "d": today}, {"score": 9, "d": today}]}}, "extra": {}},
                        "shop": {"modes": {"normal": {"best": 5000, "plays": 2}}}},
              "stamps": {today: ["tower", "shop"], "2026-12-10": ["shop"]}, "badges": {"tower": {"t10": today}, "shop": {"first": today}}}
    ctx, pg = new_page(browser, base, legacy=json.dumps(legacy))
    pg.goto(base + R)
    check("引き継ぎ：遊び方は出ない", pg.is_hidden("#tut"))
    check("引き継ぎ：ベスト 21段・前回 9段・4回", "21段" in pg.inner_text("#best-label") and "9段" in pg.inner_text("#last-label") and "4回" in pg.inner_text("#plays-label"))
    d = stored(pg)
    check("引き継ぎ：このゲームの分だけ（記録・実績・スタンプ・設定）", list(d["games"].keys()) == ["tower"] and d["badges"] == {"tower": {"t10": today}}
          and d["stamps"] == {today: ["tower"]} and d["settings"]["cvd"] is True and d["from"] == "hima.v1", d)
    check("hima.v1 は消さない（ほかのゲームの分が残る）", stored(pg, "hima.v1")["games"]["shop"]["modes"]["normal"]["best"] == 5000)
    check("実績 1/12", pg.inner_text("#badge-mini") == "1/12")
    shot(pg, "tower-start.png")
    # 2回目の読み込みでは 引き継ぎ直さない
    pg.evaluate("localStorage.setItem('hima.v1', JSON.stringify({games:{tower:{modes:{normal:{best:99}}}}}))")
    pg.reload()
    check("引き継ぎは1回だけ（以後は tsumiage-tower.v2）", "21段" in pg.inner_text("#best-label"))
    # ハード
    pg.click('[data-mode="hard"]')
    check("ハードを選ぶ（保存・表示）", stored(pg)["games"]["tower"]["extra"]["mode"] == "hard" and pg.get_attribute('[data-mode="hard"]', "aria-pressed") == "true"
          and "ハード" in pg.inner_text("#best-label") and "—" in pg.inner_text("#best-label"))
    pg.click("#start")
    C = pg.evaluate("__tower.C")
    s0 = st(pg)
    check("ハードは最初から速い", s0["speed"] > C["SPEED0"] + 40, s0)
    drop(pg, 3)
    check("ハードは ずれ3でパーフェクトにならない（±2.5）", st(pg)["perfects"] == 0 and st(pg)["topW"] == C["BASE_W"] - 3)
    drop(pg, 2)
    check("ハード：ずれ2はパーフェクト", st(pg)["perfects"] == 1)
    check("HUD に HARD", "HARD" in pg.inner_text("#t-best"))
    drop(pg, 999)
    wait_result(pg)
    d = stored(pg)["games"]["tower"]["modes"]
    check("ハードの記録は別（ハード 2段・ノーマル 21段のまま）", d["hard"]["best"] == 2 and d["normal"]["best"] == 21)
    check("結果にモード名", "ハード" in pg.inner_text("#res-score"))
    ctx.close()


def main():
    srv, base = start_server()
    t0 = time.time()
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    tests = [test_first_play, test_wobble_and_sky, test_input, test_broken_storage, test_widths, test_settings_pwa, test_thin_quit_guard, test_migrate_hard]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for t in tests:
            if only and not any(o in t.__name__ for o in only):
                continue
            t(browser, base)
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
