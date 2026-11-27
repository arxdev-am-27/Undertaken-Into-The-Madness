#!/bin/bash
# Follows the face-projection head landmarks from Toby's head (cast_v2/tobias.py) to another cast member's spec, by
# vertex (landmarks_follow.py), into cast_v2/<name>_model.json. CPU only, ~20 s.  Usage: cast_v2/follow.sh <name>
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"
NAME="$1"
TMP="$HERE/../textures/${NAME}_v2"
mkdir -p "$TMP"
~/.local/bin/blender -b --python-expr "
import sys, json; sys.path[:0] = ['$HERE', '$HERE/cast_v2']
import tobias, $NAME as c
json.dump(tobias.SPEC, open('$TMP/follow_old.json', 'w'))
json.dump(c.SPEC, open('$TMP/follow_new.json', 'w'))
json.dump({'front': tobias.MODEL_FRONT, 'side': tobias.MODEL_SIDE}, open('$TMP/follow_marks.json', 'w'))
" > /dev/null
~/.local/bin/blender -b --online-mode --python "$HERE/landmarks_follow.py" -- "$TMP/follow_old.json" "$TMP/follow_new.json" \
  "$TMP/follow_marks.json" "$HERE/cast_v2/${NAME}_model.json" 2>&1 | grep -E "FOLLOW|Error" | cut -c1-200
