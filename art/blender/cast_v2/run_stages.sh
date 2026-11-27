#!/bin/bash
# Runs v2 cast stages detached (survives disconnects): cast_v2/run_stages.sh "<stages>" name...   stages: any of 1 2 3
# Log: art/pipeline/logs/cast_run.log. Example: setsid nohup cast_v2/run_stages.sh "2 3" imre racz &
cd "$(dirname "$0")/.."
LOG=../pipeline/logs/cast_run.log
STAGES=$1; shift
for n in "$@"; do
  for s in $STAGES; do
    case $s in 1) S=build_human_v2.py;; 2) S=build_human_v2_outfit.py;; d) S=build_human_v2_dress.py;; 3) S=build_human_v2_export.py;; esac
    t=$(date +%s); echo "$(date '+%F %T') start $n stage $s" >> $LOG
    nice -n 10 ~/.local/bin/blender -b --online-mode --python $S -- $n > ../pipeline/logs/${n}_stage$s.out 2>&1
    rc=$?; echo "$(date '+%F %T') done $n stage $s rc=$rc $(( $(date +%s) - t )) s" >> $LOG
    grep -q Traceback ../pipeline/logs/${n}_stage$s.out && { echo "$(date '+%F %T') ERROR $n stage $s" >> $LOG; break; }
  done
done
echo "$(date '+%F %T') batch finished: $*" >> $LOG
