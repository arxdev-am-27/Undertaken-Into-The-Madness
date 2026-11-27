#!/bin/bash
# The prologue cast, detached: the women's exports (after the dress-export fix), then the lineup turntable video, copied to the
# owner's cloud folder. Resumable pieces; log in art/pipeline/logs/cast_run.log.
cd "$(dirname "$0")/.."
LOG=../pipeline/logs/cast_run.log
cast_v2/run_stages.sh "3" margit elisabet dora
for n in halmos racz imre matthias elisabet margit dora; do
  [ -f ../exports/chr_${n}_v2.glb ] || { echo "$(date '+%F %T') ERROR lineup: chr_${n}_v2.glb missing" >> $LOG; exit 1; }
done
rm -rf review/prologue_lineup_frames
FR=review/prologue_lineup_frames
echo "$(date '+%F %T') start lineup render" >> $LOG
LINEUP=halmos,racz,imre,matthias,elisabet,margit,dora LINEUP_FRAMES=$FR nice -n 10 ~/.local/bin/blender -b --online-mode --python render_lineup.py > ../pipeline/logs/lineup.out 2>&1
python3 - <<'PY'
import json
from PIL import Image, ImageDraw, ImageFont
import glob, os
FR = 'review/prologue_lineup_frames'
labels = json.load(open(f'{FR}/labels.json'))
NICE = {"halmos": "Halmos", "racz": "Capt. Rácz", "imre": "Imre", "matthias": "Dr. Matthias\nKovary", "elisabet": "Elisabet\nKovary", "margit": "Margit", "dora": "Dóra"}
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', 18)
except OSError:
    font = ImageFont.load_default()
os.makedirs(f'{FR}/labelled', exist_ok=True)
for f in sorted(glob.glob(f'{FR}/[0-9]*.png')):
    im = Image.open(f).convert('RGB')
    d = ImageDraw.Draw(im)
    for l in labels:
        t = NICE.get(l['name'], l['name'])
        w = d.textlength(t, font=font)
        d.text((l['x'] - w / 2, min(l['y'] + 8, 690)), t, fill=(230, 222, 205), font=font)
    im.save(f'{FR}/labelled/' + os.path.basename(f))
PY
ffmpeg -y -loglevel error -framerate 24 -i $FR/labelled/%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p review/prologue_cast_lineup.mp4
cp review/prologue_cast_lineup.mp4 /mnt/arx_primary/users/Anderson_Marcano/prologue_cast_lineup.mp4
echo "{\"step\": \"lineup_video\", \"file\": \"art/blender/review/prologue_cast_lineup.mp4\", \"cast\": \"halmos,racz,imre,matthias,elisabet,margit,dora\", \"engine\": \"EEVEE CPU 16 samples 1280x720, idle clip, 360 turn 11 s\"}" >> ../pipeline/logs/prologue.jsonl
echo "$(date '+%F %T') PROLOGUE BATCH DONE" >> $LOG
