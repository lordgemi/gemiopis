"""Looks at a finished video the way a careful editor would: length, sound, black parts, broken frames; and makes one picture with moments from the whole episode."""
import subprocess, re, json, os
def run(*a): r=subprocess.run(a,capture_output=True,text=True); return r.stdout+r.stderr
def video(f,sheet,least=70,most=89.6):
    d=float(json.loads(run("ffprobe","-v","error","-show_entries","format=duration","-of","json",f))["format"]["duration"]); bad=[]
    if not least<=d<=most: bad.append(f"length {d:.1f} s (Facebook stops at 90)")
    v=run("ffmpeg","-hide_banner","-i",f,"-af","volumedetect","-vf","blackdetect=d=0.4:pix_th=0.08","-f","null","-"); m=float(re.search(r"mean_volume: (-?[\d.]+)",v).group(1)); x=float(re.search(r"max_volume: (-?[\d.]+)",v).group(1))
    if not -24<m<-11: bad.append(f"average loudness {m} dB")
    if x>-.1: bad.append("sound clips")
    for a,b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)",v): bad.append(f"black from {float(a):.1f} to {float(b):.1f} s")
    e=run("ffmpeg","-v","error","-i",f,"-f","null","-").strip()
    if e: bad.append("broken frames")
    run("ffmpeg","-v","error","-y","-i",f,"-vf",f"fps={18/d:.4f},scale=216:-1,tile=9x2:padding=4","-frames:v","1","-q:v","4",sheet); return dict(seconds=round(d,1),loudness=m,problems=bad)
