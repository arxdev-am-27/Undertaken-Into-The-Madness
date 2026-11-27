"""Appends one step of the art pipeline to a JSONL log, in Rembrandt's job-log shape ({ts, event, ...}), so the run can
be replayed or retrieved as an example later. Usage: plog.py <log> <event> key=value ... (values parsed as JSON when they can be)."""
import json
import sys
import time

log, event, *pairs = sys.argv[1:]
record = {'ts': round(time.time(), 3), 'event': event}
for pair in pairs:
    key, _, value = pair.partition('=')
    try:
        record[key] = json.loads(value)
    except ValueError:
        record[key] = value
with open(log, 'a', encoding='utf-8') as f:
    f.write(json.dumps(record, ensure_ascii=False) + '\n')
