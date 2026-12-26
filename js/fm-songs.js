/* タワースタック：FM 音源の曲（KYUPPO WORKS kyu-fm.js 用）。新しく作ったオリジナル（既存の曲のメロディ・進行は使っていない）
   書き方は /home/claude/brand/fm/README.md の「曲のデータ」。1周 1分〜1分半で 切れ目なく ループ。
   play：月夜の 足場（あしば）  D♭ メジャー 100 BPM・32小節＝76.8 秒 … 落ちついた 夜の 集中（遊んでいる 間）
         前奏 4（ベルと ベースだけ）・A 8・B 8（少し 高く ひらける）・A' 8・むすび 4（前奏へ もどる） */
(function (root) {
  'use strict';
  function fill(x, n) { var o = []; for (var i = 0; i < n; i++) o.push(x); return o; }   // 同じものを n 小節

  var SONGS = {};
  var A = ['Dbmaj7', 'Bbm7', 'Gbmaj7', 'Ab', 'Fm7', 'Bbm7', 'Ebm7', 'Ab7'];
  var AM = [
    'F5 - - Eb5 Db5 - Ab4 -', 'Bb4 - Db5 - F5 - Eb5 -', 'Db5 - - Bb4 Gb4 - Bb4 Db5', 'C5 - - - Eb5 - . .',
    'Ab5 - - F5 Eb5 - C5 -', 'Db5 - F5 - Bb5 - Ab5 F5', 'Gb5 - F5 Eb5 Bb4 - Db5 Eb5', 'C5 - - - - - . .'];
  SONGS.play = {
    name: '月夜の 足場', bpm: 100, bars: 32,
    chords: [].concat(
      ['Dbmaj7', 'Bbm7', 'Gbmaj7', 'Ab7'],
      A,
      ['Gbmaj7', 'Ab', 'Fm7', 'Bbm7', 'Ebm7', 'Fm7', 'Gb', 'Absus4,Ab'],
      ['Dbmaj7', 'Bbm7', 'Gbmaj7', 'Ab', 'Fm7', 'Bbm7', 'Ebm7', 'Db'],
      ['Dbmaj7', 'Bbm7', 'Gbmaj7', 'Ab7']),
    mel: [].concat(
      fill(null, 4),
      AM,
      ['Bb5 - - Ab5 Gb5 - F5 -', 'Eb5 - F5 Ab5 C6 - - -', 'Ab5 - F5 - C5 - Eb5 F5', 'Db6 - - C6 Bb5 - F5 -',
       'Gb5 - Bb5 - Db6 - Eb6 Db6', 'C6 - Ab5 - F5 - Ab5 -', 'Bb5 - - Ab5 Gb5 - Eb5 Db5', 'Eb5 - - - Ab4 - C5 Eb5'],
      AM.slice(0, 6), ['Gb5 - F5 Eb5 C5 - Eb5 -', 'Db5 - - - - - . .'],
      fill(null, 4)),
    counter: [].concat(
      ['. . F5 - Ab5 - C6 -', 'Db6 - - - . . . .', '. . Bb5 - Db6 - F6 -', 'Eb6 - - - C6 - . .'],
      fill(null, 8),
      ['. . . . . . Db6 -', '. . . . . . C6 -', '. . . . . . Ab5 -', '. . . . . . F5 -', null, '. . . . . . C6 -', '. . . . . . Db6 -', null],
      fill(null, 8),
      ['. . Ab5 - F5 - Db5 -', 'Db6 - - - . . . .', '. . Bb5 - Gb5 - Db5 -', 'C6 - - - Eb6 - . .']),
    counterPart: 'bell',
    bass: [].concat(
      fill('R-------R-----5-', 4),
      fill('R-----R-5---O-5-', 8),
      fill('R---R-5-R---5-O-', 8),
      fill('R-----R-5---O-5-', 8),
      fill('R-------R-----5-', 4)),
    pad: [].concat(fill('p-------p-------', 4), fill('p-------p-------', 8), fill('P-------P-------', 8), fill('p-------p-------', 8), fill('p---------------', 4)),
    arp: [].concat(fill('0...1...2...3...', 4), fill('0.......2.......', 8), fill('0...1...2...1...', 8), fill('0.......2.......', 8), fill('0...1...2...3...', 4)),
    drums: [].concat(
      fill('k.......h.......', 4),
      fill('k.h.s.h.h.k.s.h.', 8),
      fill('k.h.s.hkh.k.s.ho', 8),
      fill('k.h.s.h.h.k.s.h.', 8),
      fill('k.......s.......', 4)),
    // 4小節ごとの 最後の小節（区切りだけ フィル）：前奏の おわり・A の おわり・B の おわり・A' の おわり
    fill: ['k.......s...s.s.', 'k.h.s.h.h.k.s.h.', 'k.h.s.h.k.k.s.t.', 'k.h.s.hkh.k.s.ho', 'k.h.s.hkk.t.t.T.', 'k.h.s.h.h.k.s.h.', 'k.h.s.h.k.k.t.t.', 'k.......s.......'], fillEvery: 4,
    crashAt: [4, 12, 20],
    bassOct: 36, arpOct: 72, padCenter: 62
  };

  root.KYU_FM_SONGS = SONGS;
})(typeof window !== 'undefined' ? window : this);
