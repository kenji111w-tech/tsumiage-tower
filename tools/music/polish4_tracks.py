# ひらめきラボ・いろかさね・タワースタック の オリジナル曲（作曲・編曲・音づくり：このファイルと synth.py・ippun_tracks.py の 楽器で。サンプル素材なし）
# 使い方：python3 polish4_tracks.py [lab iro tower]   → out/<name>.wav
#   lab   ＝「ひらめきの 小部屋」 D メジャー 92 BPM 24小節（62.6 秒）  ひらめきラボ（脳トレ：しずかな 集中）
#            エレピの 和音・マレットの アルペジオ（考えごと）・セレスタの ふし・小節の おわりに ベルの「ぴん」（ひらめき）
#   iro   ＝「いろの しずく」     F メジャー 96 BPM 24小節（60.0 秒）  いろかさね（やさしく・カラフル）
#            ハープの 分散和音・セレスタ／マリンバの ふし・ピチカートの ベース・しずくの「ぽつん」
#   tower ＝「夜の 積み木」       C メジャー 80 BPM 20小節（60.0 秒）  タワースタック（大人：ローファイ）
#            ローズの 和音・ウッドベース・ほこりっぽい ドラム（はねる 8分）・ピアノの ふし・レコードの ちりちり
# どれも 前奏なしで 頭から切れ目なくループ（曲の余韻を ループの頭に重ねる）
import sys, os, time
import numpy as np
from synth import Song, midi, master, write_wav, SR, lp, hp, bp, RNG
from tracks import chord, OUT
import ippun_tracks as IP   # piano・upright・sax を synth.INSTS に 足す


def low(c, top='E3'):
    root, tones = chord(c, 3)
    if root > midi(top):
        root -= 12; tones = [t - 12 for t in tones]
    return root, tones


def beats(text):
    return sum(float(tok.split('/')[1]) for tok in text.split())


def lab():
    S = Song(92, 24 * 4)
    prog = ['Dmaj7', 'Bm7', 'Gmaj7', 'Asus4', 'Dmaj7', 'F#m7', 'Gmaj7', 'A7',
            'Em7', 'F#m7', 'Gmaj7', 'Dmaj7', 'Em7', 'F#m7', 'Gmaj7', 'Asus4',
            'Bm7', 'Gmaj7', 'Dmaj7', 'Aadd9', 'Bm7', 'Gmaj7', 'Em7', 'A7']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        voic = sorted(set(t + 12 for t in tones[1:]))
        for m in voic:
            S.note('ep', 'ep', b0, 2.2, m, 0.4)
            S.note('ep', 'ep', b0 + 2.5, 1.2, m, 0.26)
        S.note('bass', 'pickbass', b0, 2.6, root - 12, 0.7)
        S.note('bass', 'pickbass', b0 + 3, 0.9, root - 12 + 7, 0.42)
        for m in tones[:3]:
            S.note('pad', 'pad', b0, 4.0, m + 12, 0.42)
        # 考えごとの アルペジオ（上がって 少し もどる）
        up = sorted(t + 24 for t in tones[:4])
        if len(up) < 4: up.append(up[0] + 12)
        pat = [up[0], up[2], up[1], up[3], up[2], up[1], up[3] + (12 if sec == 2 else 0), up[2]]
        for k, m in enumerate(pat):
            if sec == 0 and k % 2: continue
            S.note('mal', 'mallet', b0 + k * 0.5, 0.5, m, 0.36 if k % 2 == 0 else 0.26)
        if sec >= 1:   # 時計の きざみ（しずか）
            for k in range(8):
                S.hit('tk', 'tick', b0 + k * 0.5, 0.55 if k % 2 == 0 else 0.3)
            S.hit('drm', 'softkick', b0, 0.5); S.hit('drm', 'rim', b0 + 3, 0.32)
        if bar % 8 == 7:   # ひらめきの「ぴん」
            S.line('bell', 'glock', b0 + 3, 'A6/.25 D7/.75', 0.32)
    B = ('B5/1.5 A5/.5 G5/1 E5/1 A5/1.5 F#5/.5 E5/1 C#6/1 D6/2 B5/1 G5/1 F#5/3 r/1 '
         'B5/1.5 A5/.5 G5/1 B5/1 C#6/1.5 A5/.5 F#5/1 E5/1 D5/1 F#5/1 B5/1 A5/1 A5/3 r/1')
    C = ('F#5/1 B5/1 D6/1.5 C#6/.5 B5/2 F#5/2 A5/1 D6/1 F#6/1.5 E6/.5 E6/3 r/1 '
         'D6/1 C#6/1 B5/1 F#5/1 G5/1 B5/1 D6/2 E6/1.5 D6/.5 B5/1 G5/1 A5/2 C#6/1 E6/1')
    for t in (B, C): assert beats(t) == 32, beats(t)
    S.line('lead', 'celesta', 32, B, 0.55, legato=0.95)
    S.line('lead2', 'ep', 32, B, 0.22, transpose=-12, legato=0.9)
    S.line('lead', 'mallet', 64, C, 0.7, legato=0.95)
    S.line('lead2', 'celesta', 64, C, 0.3, legato=0.95)
    x = S.mix({'ep': 0.75, 'bass': 0.65, 'pad': 0.45, 'mal': 0.95, 'tk': 1.1, 'drm': 0.7, 'bell': 0.8, 'lead': 1.1, 'lead2': 0.7},
              {'ep': 0.35, 'bass': 0.05, 'pad': 0.5, 'mal': 0.45, 'tk': 0.15, 'drm': 0.15, 'bell': 0.6, 'lead': 0.5, 'lead2': 0.4},
              rev_time=3.0, rev_gain=0.45)
    return master(x, drive=1.2), 0.0


def iro():
    S = Song(96, 24 * 4)
    prog = ['F', 'C', 'Dm', 'Bb', 'F', 'Am', 'Bb', 'C',
            'Bbmaj7', 'Am7', 'Gm7', 'C', 'Bbmaj7', 'Am7', 'Dm', 'C7',
            'Dm', 'Am', 'Bb', 'F', 'Gm7', 'Am7', 'Bb', 'C7']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        for bt, off, v in ((0, 0, 0.85), (1.5, 7, 0.45), (2, 0, 0.6), (3, 12, 0.45)):
            S.note('bass', 'pizz', b0 + bt, 0.5, root - 12 + off + (12 if root < midi('C3') else 0), v)
        # ハープの 分散和音（16分を ゆっくり 上へ）
        up = sorted(t + 12 for t in tones[:3]) + sorted(t + 24 for t in tones[:3])
        for k, m in enumerate(up):
            S.note('harp', 'harp', b0 + k * 0.25, 1.4, m, 0.42 - k * 0.03)
        for k, m in enumerate(up[::-1][:4]):
            S.note('harp', 'harp', b0 + 2 + k * 0.5, 1.0, m, 0.26)
        for m in tones[:3]:
            S.note('pad', 'strings', b0, 4.0, m + 12, 0.2, bright=0.25, att=0.5)
        if sec >= 1:
            for k in range(8):
                S.hit('shk', 'shaker', b0 + k * 0.5, 0.36 if k % 2 else 0.18)
            S.hit('drm', 'softkick', b0, 0.55); S.hit('drm', 'rim', b0 + 2, 0.26)
        if bar % 2 == 1:   # いろの しずく
            S.hit('drop', 'bubble', b0 + 3.5, 0.42)
    A = ('C5/1 F5/1 A5/1.5 G5/.5 G5/2 E5/1 C5/1 D5/1 F5/1 A5/1 D6/1 D6/3 r/1 '
         'C6/1 A5/1 F5/1.5 A5/.5 E5/2 C5/2 D5/1 F5/1 Bb5/1 A5/1 G5/3 r/1')
    B = ('D6/1.5 C6/.5 A5/2 C6/1.5 A5/.5 E5/2 G5/1 A5/1 Bb5/1 D6/1 C6/2 r/2 '
         'D6/1.5 C6/.5 A5/2 C6/1 E6/1 C6/2 A5/1 F5/1 D5/1 F5/1 E5/2 G5/1 Bb5/1')
    C = ('A5/1 D6/1 F6/1 E6/1 E6/2 C6/2 D6/1 Bb5/1 F5/1 D6/1 C6/2 A5/2 '
         'Bb5/1 D6/1 G6/1 F6/1 E6/2 C6/1 A5/1 Bb5/1 A5/1 G5/1 F5/1 G5/2 C6/2')
    for t in (A, B, C): assert beats(t) == 32, beats(t)
    S.line('lead', 'celesta', 0, A, 0.6, legato=0.95)
    S.line('lead', 'marimba', 32, B, 0.62, legato=0.9)
    S.line('lead2', 'whistle', 32, B, 0.22, legato=0.9)
    S.line('lead', 'celesta', 64, C, 0.62, legato=0.95)
    S.line('glk', 'glock', 64, C, 0.18, transpose=12)
    x = S.mix({'bass': 0.6, 'harp': 0.75, 'pad': 0.4, 'shk': 0.8, 'drm': 0.55, 'drop': 0.6, 'lead': 1.0, 'lead2': 0.6, 'glk': 0.6},
              {'bass': 0.08, 'harp': 0.45, 'pad': 0.5, 'shk': 0.1, 'drm': 0.12, 'drop': 0.5, 'lead': 0.45, 'lead2': 0.4, 'glk': 0.5},
              rev_time=2.6, rev_gain=0.42)
    return master(x, drive=1.25), 0.0


def tower():
    S = Song(80, 20 * 4)
    prog = ['Fmaj7', 'Em7', 'Dm9', 'Cmaj7', 'Fmaj7', 'Em7', 'Dm9', 'Cmaj7',
            'Am9', 'Dm9', 'G7', 'Cmaj7', 'Fmaj7', 'Em7', 'Am9', 'G7',
            'Fmaj7', 'Em7', 'Dm9', 'G7']
    sw = IP.swing_pos
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 4
        v, root = IP.shell(c)
        for m in v:   # ローズ：1拍目と 2拍目の うら
            S.note('ep', 'ep', b0, 1.6, m, 0.42)
            S.note('ep', 'ep', b0 + sw(2.5, 0.62), 1.1, m, 0.3)
        r = root - 12 if root > midi('Bb2') + 12 else root
        while r > midi('Bb2'): r -= 12
        S.note('bass', 'upright', b0, 1.4, r, 0.85)
        S.note('bass', 'upright', b0 + sw(1.5, 0.62), 0.5, r + 7, 0.5)
        S.note('bass', 'upright', b0 + 2.5 + 0.12, 1.2, r + 12 if bar % 2 else r + 10, 0.6)
        if sec >= 1 or bar >= 2:   # ほこりっぽい ドラム（はねる 8分）
            S.hit('drm', 'softkick', b0, 0.95); S.hit('drm', 'softkick', b0 + sw(1.5, 0.62), 0.55)
            S.add('drm', b0 + 1, IP.brush_tap(0.9) + 0); S.hit('drm', 'rim', b0 + 1, 0.4)
            S.add('drm', b0 + 3, IP.brush_tap(1.0)); S.hit('drm', 'rim', b0 + 3, 0.45)
            for k in range(8):
                S.add('hat', b0 + sw(k * 0.5, 0.62), IP.foot_hat(0.7 if k % 2 == 0 else 0.42))
    M1 = 'r/1 A5/.5 C6/.5 E6/1 C6/1 B5/1.5 G5/.5 E5/2 r/.5 F5/.5 A5/.5 C6/.5 E6/1.5 D6/.5 C6/1 B5/.5 G5/.5 E5/2'
    M2 = ('E5/.5 G5/.5 B5/1 C6/1 B5/1 A5/1.5 F5/.5 C6/2 B5/.5 D6/.5 F6/1 E6/.5 D6/.5 B5/1 G5/2 E5/2 '
          'A5/.5 C6/.5 E6/1.5 D6/.5 C6/1 B5/1 G5/1 D5/2 E5/.5 G5/.5 C6/1 B5/1 A5/1 B5/2 D6/1 r/1')
    assert beats(M1) == 16 and beats(M2) == 32, (beats(M1), beats(M2))
    IP.sline(S, 'pno', 'piano', 16, M1, 0.6, amt=0.62)
    IP.sline(S, 'pno', 'piano', 32, M2, 0.62, amt=0.62)
    IP.sline(S, 'pno', 'piano', 64, M1, 0.5, amt=0.62, transpose=-12)
    IP.sline(S, 'pno2', 'ep', 64, M1, 0.3, amt=0.62)
    # レコードの ちりちり（ずっと 同じ 細かさ → ループの つなぎ目が わからない）
    n = S.n + S.tail + SR * 3
    cr = lp(hp(RNG.standard_normal(n), 1500), 6000) * 0.012
    pops = RNG.random(n) < 7.0 / SR
    cr[pops] += RNG.choice([-1, 1], pops.sum()) * RNG.uniform(0.15, 0.5, pops.sum())
    S.bus('vinyl')[:] += lp(cr, 7000)
    x = S.mix({'ep': 0.8, 'bass': 0.75, 'drm': 0.75, 'hat': 0.5, 'pno': 1.0, 'pno2': 0.6, 'vinyl': 0.35},
              {'ep': 0.3, 'bass': 0.04, 'drm': 0.1, 'hat': 0.05, 'pno': 0.35, 'pno2': 0.4, 'vinyl': 0.0},
              rev_time=2.0, rev_gain=0.32)
    x = lp(x, 5200)   # テープの まるさ
    return master(x, drive=1.7), 0.0


TRACKS = {'lab': lab, 'iro': iro, 'tower': tower}

if __name__ == '__main__':
    for name in sys.argv[1:] or TRACKS:
        t0 = time.time()
        x, intro = TRACKS[name]()
        write_wav(os.path.join(OUT, name + '.wav'), x)
        print(name, '%.3fs' % (len(x) / SR), 'rms %.3f' % np.sqrt(np.mean(x ** 2)), 'render %.1fs' % (time.time() - t0), flush=True)
