"""Offline mono voice stems and full mixes. Run from root with PYTHONPATH=src:."""
import json
import subprocess
from pathlib import Path
import numpy as np
from voice import SR, takes, rustle
from score import score,duck
from verify import levels,silence

# Cues where fingers actually move a flap, not the entire spoken sentence.
CONTACTS=[
'3 4 5 6 7 9 10 11','3 4 6 7 8 9 10 11 12 13','2 3 4 5 6 8 10 11',
'3 4 5 7 9 10','3 4 6 7 8 9 10 11 12','3 4 5 6 8 10 11 12 13',
'3 4 6 7 9 11','3 4 5 6 7 8 9 10 11 12 13','3 5 6 7 8 9 10 11 12 13 14',
'2 4 5 6 7 8 9 10 11 12 13 14','2 3 4 5 6 7 8 10 11 12',
'3 4 5 6 7 8 10 11 12 13','2 3 5 6 7 8 9 11 12 13','2 3 4 5 7 8 9 10 11 12',
'2 4 5 8 9 10','3 4 5 6 7 8 9 10','3 4 5 6 8 9 10',
'2 3 4 5 6 8 9 10 11','3 4 5 6 8 9 10 11 12','2 3 4 5 6 7 8 9 10 11 12 13']
def measure(path):
    result=subprocess.run(['ffmpeg','-nostats','-i',str(path),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
    stats=json.loads(result[result.rindex('{'):result.rindex('}')+1])
    return float(stats['input_i']),float(stats['input_tp'])

def encode(track,path,fx='anull'):
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',fx,'-ar',str(SR),'-sample_fmt','s16',str(path)],input=track.astype('<f4').tobytes(),check=True)

def build(script,dest):
    data=json.loads(script.read_text())
    i=data['matrix_id']
    rec=list(takes(data))
    dur=data['duration']
    stem=np.zeros(dur*SR)
    foley=np.zeros_like(stem)
    rng=np.random.default_rng(i)
    for j,(s,e,line,a) in enumerate(rec):
        edge=rec[j+1][0] if j+1<len(rec) else dur
        assert e+.09<=edge and a.std()>1e-5
        start=round(s*SR)
        stem[start:start+len(a)]=a*(.095/a.std())
        if str(j+1) in CONTACTS[i-1].split():
            rustle(foley,s+.25*(edge-s),.43*(edge-s),.032,rng)
            rustle(foley,s+.77*(edge-s),.17,.044,rng,4)
    stem*=.88/abs(stem).max()
    folder=dest/f'{i:03}'
    folder.mkdir(exist_ok=True,parents=True)
    vo=folder/f'VO-{i:03}.flac'
    am=folder/f'AM-{i:03}.flac'
    encode(stem,vo)
    # Even number of beats through cadence, including odd-duration lessons.
    bed=score(dur+dur%2,SR)
    if dur%2:
        bed=np.interp(np.linspace(0,len(bed)-1,len(stem)),np.arange(len(bed)),bed)
    mix=.36*np.tanh((stem+foley+bed*duck(rec,len(stem),SR))/.36)
    encode(mix,am)
    loud,_=measure(am)
    gain=-13.65-loud
    for _ in range(3):
        encode(mix,am,f'aresample=48000,volume={gain}dB,alimiter=limit=0.69:level=false:latency=true:attack=5:release=35')
        loud,peak=measure(am)
        if abs(loud+14)<.75:break
        gain+=-14-loud
    levels(peak,loud)
    wave=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(am),'-f','f32le','-']),dtype='<f4')
    assert len(wave)==len(stem)
    corr=min(float(np.corrcoef(wave[round(s*SR):round(s*SR)+len(a)],a)[0,1]) for s,_,_,a in rec)
    assert corr>.78,corr
    return dict(id=i,seconds=dur,cues=len(rec),LUFS=loud,dBTP=peak,quiet_s=silence(wave),min_correlation=round(corr,4))

if __name__=='__main__':
    rows=[]
    for path in sorted(Path('docs/scripts').glob('*.json')):
        row=build(path,Path('out/kit'))
        print(row,flush=True)
        rows.append(row)
        Path('out/audio.json').write_text(json.dumps(rows,indent=2))
