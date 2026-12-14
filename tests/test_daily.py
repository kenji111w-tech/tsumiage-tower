"""今日の1回・結果を画像で保存の確かめ（Playwright / python）
使い方:  python3 tests/test_daily.py
  D1 日本時間の日付・同じ日付なら どの端末でも 同じ乱数の並び（別のブラウザでも）・日付で かわる
  D2 タイトルに「今日の1回」→ 今日の乱数で遊ぶ（ゆらぎは Math.random を使わない）・ノーマルのルール（ハードを選んでいても）
  D3 結果：「今日の1回」の印・画像の保存（ダウンロード）・ふつうの記録にも入る。保存キーは tsumiage-tower.daily
  D4 1日1回：開き直すと「今日の記録」・押しても始まらない・始めてやめた日も もう始まらない・次の日は また遊べる
  D5 結果の画像 720x960 PNG（キュッポのしるし入り）。ふつうのプレイの結果にも 保存ボタン
  D6 タイトルのボタンと 右下の刻印が 重ならない（320x568 / 375x667 / 390x844）
写真：/home/claude/ui-refresh/shots/daily-tsumiage-tower.png（390x844 のタイトル）・daily-tsumiage-tower-card.png（画像）"""
import base64
import json
import os
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright
from helpers import check, new_page, start_server, stored
import helpers

helpers.KEY = "tsumiage-tower.v2"
R = "tsumiage-tower/"
GAME = "tsumiage-tower"
DKEY = "tsumiage-tower.daily"
QUIET = {"tutorial": {"tower": True}, "settings": {"se": False, "bgm": False}}
OUT = pathlib.Path(os.environ.get("DAILY_SHOTS", "/home/claude/ui-refresh/shots"))


def end_play(pg):
    """1回を 終わらせる（大きく はずして くずす）"""
    pg.evaluate("__tower.dropAt(999)")
    pg.wait_for_selector("#scr-result:not([hidden])", timeout=8000)
    pg.wait_for_timeout(600)


def dget(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem(%s)||'null')" % json.dumps(DKEY))


def test_seed(browser, base):
    print("[D1] 日付と 乱数の並び")
    seqs = []
    for w, h in ((390, 844), (320, 568)):
        ctx, pg = new_page(browser, base, w, h, storage=json.dumps(QUIET))
        pg.goto(base + R)
        r = pg.evaluate("""(()=>{const K=KyuDaily,G=__tower.G;const seq=d=>{const r=K.rng(G.dailySeed(d));return [0,1,2,3,4].map(()=>r().toFixed(8)).join(',')};
          return {a:K.jstDate(Date.UTC(2026,11,13,14,59)), b:K.jstDate(Date.UTC(2026,11,13,15,0)), s14:seq('2026-12-14'), s15:seq('2026-12-15')}})()""")
        seqs.append(r)
        ctx.close()
    check("D1 日本時間の日付（UTC 14:59→前の日・15:00→次の日）", seqs[0]["a"] == "2026-12-13" and seqs[0]["b"] == "2026-12-14", seqs[0])
    check("D1 同じ日付なら 別のブラウザでも 同じ並び", seqs[0]["s14"] == seqs[1]["s14"] and seqs[0]["s15"] == seqs[1]["s15"])
    check("D1 日付で かわる", seqs[0]["s14"] != seqs[0]["s15"])


def test_daily(browser, base):
    print("[D2〜D5] 今日の1回を 遊ぶ")
    ctx, pg = new_page(browser, base, storage=json.dumps(QUIET))
    ctx.set_default_timeout(8000)
    pg.goto(base + R)
    pg.wait_for_timeout(400)
    pg.click('[data-mode="hard"]')
    check("D2 タイトルに 今日の1回（1日1回）", pg.is_visible("#daily-start") and "1日1回" in pg.inner_text("#daily-sub"), pg.inner_text("#daily-start"))
    pg.screenshot(path=str(OUT / ("daily-%s.png" % GAME)))
    today = pg.evaluate("KyuDaily.jstDate()")
    # 乱数を 数える（今日の1回の間 Math.random は 使わない）
    pg.evaluate("""window.__mr=0; window.__ms=[]; const MR=Math.random; Math.random=function(){const st=String(new Error().stack); if(st.indexOf('UtilityScript')<0){window.__mr++; window.__ms.push(st.split('\\n').slice(1,4).join('|'));} return MR();};""")
    pg.click("#daily-start")
    pg.wait_for_timeout(200)
    s = pg.evaluate("__tower.state()")
    C = pg.evaluate("__tower.C")
    check("D2 ノーマルの ルール（ハードを選んでいても・最初の速さ）", s and abs(s["speed"] - C["SPEED0"]) < 1e-6 and "HARD" not in pg.inner_text("#t-best"), s)
    d0 = dget(pg)
    check("D4 始めた時点で 今日の1回を使った印", d0 and d0["date"] == today and d0["started"] and not d0["done"], d0)
    pg.evaluate("""(()=>{const G=__tower.G; window.__dr=0; const r=G.daily.rng; G.daily.rng=function(){window.__dr++; return r();};})()""")
    for i in range(C["WOBBLE_FROM"] + 4 if "WOBBLE_FROM" in C else 24):
        pg.evaluate("__tower.dropAt(0)")
    pg.wait_for_timeout(2500)
    used = pg.evaluate("[window.__dr, window.__mr, window.__ms]")
    check("D2 ゆらぎは 今日の乱数（Math.random は 使わない）", used[0] > 0 and used[1] == 0, used)
    end_play(pg)
    tag = pg.inner_text("#res-score .modetag")
    check("D3 結果に「今日の1回」", "今日の1回" in tag, tag)
    check("D3 もう一回は ふつうに", "ふつう" in pg.inner_text("#again"))
    d1 = dget(pg)
    sc = stored(pg)["games"]["tower"]["modes"]["normal"]
    check("D3 今日の記録（done・点）・ふつうの記録にも入る", d1["done"] and d1["score"] == sc["best"] and sc["best"] > 0, (d1, sc.get("best")))
    keys = pg.evaluate("Object.keys(localStorage)")
    check("D3 保存キーは tsumiage-tower. で始まる", all(k.startswith("tsumiage-tower.") or k == "hima.v1" or k.startswith("kyuppo") for k in keys), keys)
    info = pg.evaluate("(()=>{const c=__tower.G.makeCard();const g=c.getContext('2d');const px=g.getImageData(142,856,1,1).data;return {w:c.width,h:c.height,url:c.toDataURL('image/png'),mark:[px[0],px[1],px[2]]}})()")
    open(OUT / ("daily-%s-card.png" % GAME), "wb").write(base64.b64decode(info["url"].split(",")[1]))
    check("D5 結果の画像 720x960 の PNG（キュッポのしるし入り）", info["w"] == 720 and info["h"] == 960 and len(info["url"]) > 20000 and info["mark"][0] > 200 and info["mark"][2] < 120,
          (info["w"], info["h"], len(info["url"]), info["mark"]))
    pg.locator("#res-card").scroll_into_view_if_needed()
    with pg.expect_download() as dl:
        pg.click("#res-card")
    check("D5 「結果を画像で保存」→ PNG（共有が使えないときは ダウンロード）", dl.value.suggested_filename == "%s-%s-%d.png" % (GAME, today, d1["score"]), dl.value.suggested_filename)
    pg.click("#res-ready")
    pg.wait_for_timeout(200)
    check("D4 タイトルに 今日の記録・うすく", "今日の記録" in pg.inner_text("#daily-sub") and pg.evaluate("document.getElementById('daily-start').classList.contains('done')"), pg.inner_text("#daily-sub"))
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#daily-start"); pg.wait_for_timeout(300)
    check("D4 開き直して 押しても 始まらない", pg.is_visible("#scr-ready") and not pg.is_visible("#scr-play") and dget(pg) == d1)
    # 始めて やめた日
    pg.evaluate("localStorage.setItem(%s, JSON.stringify({date:KyuDaily.jstDate(),started:true,done:false,score:0}))" % json.dumps(DKEY))
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#daily-start"); pg.wait_for_timeout(300)
    check("D4 始めて やめた日も もう始まらない", pg.is_visible("#scr-ready") and "もう遊んだ" in pg.inner_text("#daily-sub"), pg.inner_text("#daily-sub"))
    pg.evaluate("localStorage.setItem(%s, JSON.stringify({date:'2000-01-01',started:true,done:true,score:5}))" % json.dumps(DKEY))
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("#daily-start"); pg.wait_for_timeout(300)
    check("D4 前の日の記録なら 今日は また遊べる", pg.is_visible("#scr-play"))
    # ふつうのプレイにも 画像
    pg.click("#quit"); pg.wait_for_timeout(200)
    pg.click("#start"); pg.wait_for_timeout(200)
    check("D5 ふつうのプレイは 今日の1回ではない", not pg.evaluate("!!__tower.G.daily"))
    end_play(pg)
    check("D5 ふつうの結果にも 画像の保存", pg.is_visible("#res-card") and "今日の1回" not in pg.inner_text("#res-score .modetag"))
    ctx.close()


def test_stamp(browser, base):
    print("[D6] 刻印と重ならない")
    for w, h in ((320, 568), (375, 667), (390, 844)):
        ctx, pg = new_page(browser, base, w, h, storage=json.dumps(QUIET))
        pg.goto(base + R)
        pg.wait_for_timeout(800)
        r = pg.evaluate("""(()=>{const R=e=>e&&e.getClientRects().length?e.getBoundingClientRect():null;
          const s=R(document.querySelector('.kyb-stamp'));const out=[];
          for(const e of document.querySelectorAll('#scr-ready button, #scr-ready a')){const b=R(e);if(!b)continue;
            if(s&&!(s.right<=b.left||s.left>=b.right||s.bottom<=b.top+scrollY*0||s.top>=b.bottom)) out.push(e.id||e.textContent.trim().slice(0,8));}
          const d=R(document.getElementById('daily-start'));
          return {out, stamp:!!s, dailyIn: d && d.bottom <= innerHeight}})()""")
        check("D6 %dx%d：刻印と ボタンが 重ならない" % (w, h), not r["out"], r)
        check("D6 %dx%d：今日の1回が 最初の画面に入る" % (w, h), r["dailyIn"], r)
        ctx.close()


def main():
    srv, base = start_server()
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for t in (test_seed, test_daily, test_stamp):
            t(browser, base)
        browser.close()
    srv.shutdown()
    sys.exit(helpers.summary(t0))


if __name__ == "__main__":
    main()
