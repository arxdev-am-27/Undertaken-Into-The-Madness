#!/bin/bash
# Scene 3 preview, detached: frames (resumable), temporary soundtrack, mp4, copy to the owner's cloud folder.
cd "$(dirname "$0")"
LOG=../pipeline/logs/film_run.log
FR=renders/scene03_preview
OUT=renders/undertaken_prologue_scene03_preview.mp4
echo "$(date '+%F %T') start scene03 preview frames" >> $LOG
nice -n 10 ~/.local/bin/blender -b --python scene03.py -- preview > ../pipeline/logs/scene03_preview.out 2>&1
grep -q "PREVIEW DONE" ../pipeline/logs/scene03_preview.out || { echo "$(date '+%F %T') ERROR scene03 frames" >> $LOG; exit 1; }
python3 scene03_mix.py $FR $OUT >> ../pipeline/logs/scene03_preview.out 2>&1 || { echo "$(date '+%F %T') ERROR scene03 mix" >> $LOG; exit 1; }
cp $OUT /mnt/arx_primary/users/Anderson_Marcano/undertaken_prologue_scene03_preview.mp4
echo '{"step": "scene03_preview_video", "file": "art/film/renders/undertaken_prologue_scene03_preview.mp4", "engine": "cycles cpu 16spp oidn 640x360 upscaled 720p", "audio": "piper voices + ffmpeg synthesised sfx"}' >> ../pipeline/logs/prologue.jsonl
echo "$(date '+%F %T') SCENE03 PREVIEW DONE" >> $LOG
