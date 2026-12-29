#!/usr/bin/env python3
"""cut.py <masters dir> <cut.json> <out dir> : the pieces of a telling and their list l.txt. Same cut as _trabajo_cuentos/cuento.py on the Mac:
every shot once in the story and at most once more in the song."""
import json,os,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
M,C,W=sys.argv[1:4]; FPS=24; pz=json.load(open(C)); nn=sum(p['k'][0] in 'NL' for p in pz); os.makedirs(W,exist_ok=True)
for z in (pz[:nn],pz[nn:]): assert len({p['n'] for p in z})==len(z),'a shot is repeated'
def do(i):
    p=pz[i]; d=p['nf']/FPS; fi=1.5 if i==0 else .6 if i==nn else 0; fo=min(3.,d*.8) if i==nn-1 else min(4.,d*.8) if i==len(pz)-1 else 0
    vf=[f"setpts=(PTS-STARTPTS)*{max(1,d/p['ln']):.6f}",f'fps={FPS}:round=near','setsar=1','tpad=stop_mode=clone:stop_duration=0.4']
    if fi: vf.append(f'fade=t=in:st=0:d={fi}')
    if fo: vf.append(f'fade=t=out:st={d-fo:.3f}:d={fo:.3f}')
    o=f'{W}/{i:03d}.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-ss',f"{p['s']:.3f}",'-t',f"{p['ln']+.03:.3f}",'-i',f"{M}/{p['n']}.mp4",'-vf',','.join(vf),'-frames:v',str(p['nf']),'-an','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-r',str(FPS),'-threads','1','-video_track_timescale','12288',o],check=True)
    n=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',o])); assert n==p['nf'],(i,p,n)
with ThreadPoolExecutor(os.cpu_count()) as ex: list(ex.map(do,range(len(pz))))
open(f'{W}/l.txt','w').write(''.join(f"file '{i:03d}.mp4'\n" for i in range(len(pz)))); print(len(pz),'pieces',nn,'in the story',sum(p['nf'] for p in pz)/FPS,'s')
