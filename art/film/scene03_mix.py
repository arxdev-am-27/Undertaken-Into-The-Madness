"""Temporary soundtrack for the Scene 3 preview, from the cue sheet the scene writes: Piper voices, a rising sea hiss
that swallows Rácz's second line, the china crash that cuts it, carriage rumble and room tone. Synthesised with
ffmpeg noise sources (no licensed audio), then muxed with the frames.

  python3 scene03_mix.py <frames dir> <out.mp4>
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, 'audio', 'scene03')
frames, out = sys.argv[1], sys.argv[2]
cue = json.load(open(os.path.join(frames, 'cues.json')))
fps = cue['fps']
sec = lambda f: (f - 1) / fps  # noqa: E731
total = cue['frames'] / fps

inputs, chains, mix = [], [], []
for i, line in enumerate(cue['lines']):
    inputs += ['-i', os.path.join(VOICE, line['file'])]
    ms = int(sec(line['frame']) * 1000)
    chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={line.get('gain', 1.0)},adelay={ms}|{ms}[v{i}]")
    mix.append(f'[v{i}]')


def noise(label, colour, start, end, volume, filters=''):
    d = end - start
    ms = int(start * 1000)
    chains.append(f"anoisesrc=d={d:.3f}:c={colour}:r=48000:a=1,aformat=channel_layouts=stereo{filters},volume={volume},"
                  f"adelay={ms}|{ms}[{label}]")
    mix.append(f'[{label}]')


h = cue['hiss']
rise = sec(h['peak']) - sec(h['from'])
noise('hiss', 'pink', sec(h['from']), sec(h['cut']), 1.6, f',highpass=f=250,lowpass=f=6000,afade=t=in:d={rise:.2f}:curve=qsin')
noise('crash', 'white', sec(cue['crash']), sec(cue['crash']) + .9, 3.5,
      ',bandpass=f=3500:w=3000,afade=t=out:st=0.03:d=0.85:curve=exp')
noise('clink', 'white', sec(cue['crash']) + .12, sec(cue['crash']) + .5, 2.0,
      ',highpass=f=5000,afade=t=out:st=0.01:d=0.35:curve=exp')
c = cue['carriage']
noise('carriage', 'brown', sec(c['from']), sec(c['to']), .35,
      ',lowpass=f=220,tremolo=f=2.6:d=0.7,afade=t=in:d=1.5,afade=t=out:st=4.5:d=3')
for name, (a, b) in cue['room_tone'].items():
    noise(f'room_{name}', 'brown', sec(a), sec(b), .06 if name == 'library' else .04, ',lowpass=f=300')
fade = sec(cue['fade_out'][0])
chains.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0,atrim=0:{total:.3f},"
              f"afade=t=out:st={fade:.2f}:d={total - fade:.2f},alimiter=limit=.9[aout]")

wav = os.path.join(frames, 'mix.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', ';'.join(chains), '-map', '[aout]', wav],
               check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(frames, '%04d.png'), '-i', wav,
                '-vf', f'scale=1280:720:flags=lanczos,fade=t=out:st={fade:.2f}:d={total - fade:.2f}',
                '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', out],
               check=True)
print('MIX DONE', out)
