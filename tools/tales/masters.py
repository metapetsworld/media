#!/usr/bin/env python3
"""masters.py <clips dir> <out dir> <shard> <shards> : every shot at 72 pictures a second, with optical flow, so that slow motion never repeats a picture.
Same method as _trabajo_cuentos/maestro.py on the Mac."""
import cv2,sys,os,glob,subprocess,numpy as np
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
C,D,I,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); W,HH=1920,1080
def uno(f):
    cv2.setNumThreads(1); l=os.path.basename(f)[:-4]; out=f'{D}/{l}.mp4'; tmp=f'{D}/{l}.tmp.mp4'
    q=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{HH}','-r','72','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-g','24','-threads','1','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    c=cv2.VideoCapture(f); dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(HH,dtype=np.float32)); K=2
    pr=pg=None; n=0
    while True:
        r,im=c.read()
        if not r: break
        assert im.shape[:2]==(HH,W),(l,im.shape); g=cv2.cvtColor(cv2.resize(im,(W//K,HH//K),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        if pr is not None:
            df=float(np.abs(g.astype(np.int16)-pg).mean())
            if df<.12: q.stdin.write(pr.tobytes()*3)
            elif df>38: q.stdin.write(pr.tobytes()*2+im.tobytes())
            else:
                F=dis.calc(pg,g,None); B=dis.calc(g,pg,None); F=cv2.resize(F,(W,HH))*K; B=cv2.resize(B,(W,HH))*K; q.stdin.write(pr.tobytes())
                for t in (1/3,2/3):
                    a0=-(1-t)*t*F+t*t*B; b0=(1-t)**2*F-t*(1-t)*B
                    A=cv2.remap(pr,gx+a0[...,0],gy+a0[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); X=cv2.remap(im,gx+b0[...,0],gy+b0[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
                    e=cv2.GaussianBlur(np.abs(A-X).max(2),(0,0),3); k=np.clip((e-18)/30,0,1)[...,None]; near=A if t<.5 else X
                    q.stdin.write(np.clip((A*(1-t)+X*t)*(1-k)+near*k,0,255).astype(np.uint8).tobytes())
        pr,pg=im,g; n+=1
    q.stdin.write(pr.tobytes()*3); q.stdin.close(); assert q.wait()==0; os.replace(tmp,out); return l,n
os.makedirs(D,exist_ok=True)
with ProcessPoolExecutor(os.cpu_count(),mp_context=mp.get_context("fork")) as ex:
    for x in ex.map(uno,sorted(glob.glob(f'{C}/*.mp4'))[I::N]): print(*x,flush=True)
