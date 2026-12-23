# 曲の 作り方（タワースタック「夜の 積み木」 C・80 BPM・60.0 秒・ローファイ）
元：/home/claude/ui-refresh/audio-src/（ここは 写し。サンプル素材なし）
    python3 polish4_tracks.py tower
    ffmpeg -i out/tower.wav -ac 1 -c:a aac -b:a 56k -movflags +faststart ../../audio/play.m4a
