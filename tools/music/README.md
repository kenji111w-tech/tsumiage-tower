# 曲の 作り方（タワースタック「夜の 積み木」 C・80 BPM・60.0 秒・ローファイ）

> **いまの BGM は FM 音源**（`js/fm-songs.js` の 曲を `js/kyu-fm.js` で 書き出して ループ。見本は `python3 tools/fm/render_preview.py`）。m4a の 曲は 消した。このフォルダは 前の m4a の 作り方の 記録。

    python3 polish4_tracks.py tower
    ffmpeg -i out/tower.wav -ac 1 -c:a aac -b:a 56k -movflags +faststart ../../audio/play.m4a
