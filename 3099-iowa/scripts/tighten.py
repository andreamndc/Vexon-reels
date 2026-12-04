import wave, numpy as np, json
w=wave.open('vo48k.wav'); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
hop=int(sr*0.01); n=len(x)//hop
rms=np.array([np.sqrt(np.mean(x[i*hop:(i+1)*hop]**2)) for i in range(n)])
db=20*np.log10(rms+1e-9); thr=-36
sp=db>thr
# gaps of silence
gaps=[];i=0
while i<n:
    if not sp[i]:
        j=i
        while j<n and not sp[j]: j+=1
        gaps.append((i*0.01,j*0.01)); i=j
    else: i+=1
KEEP=0.26; LEAD=0.08
cuts=[]
for a,b in gaps:
    if a==0: cuts.append((0,max(0,b-LEAD))); continue
    if b>=n*0.01-0.01: cuts.append((min(a+0.15,n*0.01),n*0.01)); continue
    if b-a>KEEP+0.05: m=(a+b)/2; cuts.append((a+KEEP/2+0.03,b-KEEP/2+0.03))
print('thr',thr); print('cuts',[(round(a,2),round(b,2)) for a,b in cuts])
segs=[];t=0
for a,b in cuts:
    if a>t: segs.append((t,a))
    t=b
if t<n*0.01: segs.append((t,n*0.01))
fade=int(sr*0.008); out=[]
for a,b in segs:
    s=x[int(a*sr):int(b*sr)].copy(); f=min(fade,len(s)//2)
    s[:f]*=np.linspace(0,1,f); s[-f:]*=np.linspace(1,0,f); out.append(s)
y=np.concatenate(out)
def remap(t):
    acc=0
    for a,b in segs:
        if t<a: return acc
        if t<=b: return acc+t-a
        acc+=b-a
    return acc
ww=json.load(open('words.json'))
nw=[(wd,round(remap(s),2),round(remap(e),2)) for wd,s,e in ww]
json.dump(nw,open('words_tight.json','w'))
o=wave.open('vo_tight.wav','w'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes((np.clip(y,-1,1)*32767).astype(np.int16).tobytes())
print('orig',n*0.01,'new',len(y)/sr)
for q in nw: print(q)
