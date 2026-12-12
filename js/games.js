/* このゲームの情報・実績（バッジ）の一覧。このゲームだけで完結する。 */
(function () {
  'use strict';
  var HM = (window.HM = window.HM || {});

  HM.TITLE = 'タワースタック';
  HM.GAMES = [
    { id: 'tower', no: '', title: 'タワースタック', repo: 'tsumiage-tower', unit: '段',
      modes: [{ id: 'normal', label: 'ノーマル' }, { id: 'hard', label: 'ハード' }], modeKey: 'mode' }
  ];

  /* 実績。mark は色にたよらない しるし（文字） */
  HM.BADGES = {
    tower: [
      { id: 't10', mark: '10', name: '10段', desc: '1回で10段積む' },
      { id: 't30', mark: '30', name: '30段', desc: '1回で30段積む' },
      { id: 't50', mark: '50', name: '50段', desc: '1回で50段積む' },
      { id: 't100', mark: '100', name: '100段', desc: '1回で100段積む' },
      { id: 'p5', mark: 'P5', name: '5連続パーフェクト', desc: 'パーフェクトを5回続ける' },
      { id: 'p10', mark: 'P10', name: '10連続パーフェクト', desc: 'パーフェクトを10回続ける' },
      { id: 'p20', mark: 'P20', name: '20連続パーフェクト', desc: 'パーフェクトを20回続ける' },
      { id: 'rate80', mark: '%', name: '精密施工', desc: '30段以上でパーフェクト率80%以上' },
      { id: 'space', mark: '宙', name: '成層圏の先へ', desc: '80段（240m）に到達' },
      { id: 'tokyo', mark: '塔', name: '東京タワー超え', desc: '333m（112段）を超える' },
      { id: 'hard30', mark: 'H', name: 'ハードで30段', desc: 'ハードで1回30段積む' },
      { id: 'plays10', mark: '回', name: '常連', desc: '通算10回プレイ' }
    ]
  };
  HM.badgeTotal = function (id) {
    var n = 0;
    for (var g in HM.BADGES) if (!id || g === id) n += HM.BADGES[g].length;
    return n;
  };
  /* 定義にある実績だけ数える（古い・壊れた記録があっても数がずれない） */
  HM.badgeGot = function (id) {
    var n = 0;
    for (var g in HM.BADGES) {
      if (id && g !== id) continue;
      var got = HM.store.badges(g);
      HM.BADGES[g].forEach(function (b) { if (got[b.id]) n++; });
    }
    return n;
  };
  HM.modesOf = function (g) { return g.modes || [{ id: 'normal', label: '' }]; };
  HM.gameById = function (id) {
    for (var i = 0; i < HM.GAMES.length; i++) if (HM.GAMES[i].id === id) return HM.GAMES[i];
    return null;
  };
})();
