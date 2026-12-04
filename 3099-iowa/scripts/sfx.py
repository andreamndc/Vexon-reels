import numpy as np, wave, sys, importlib.util
sys.argv=['x','dummy']  # avoid render module argv use
SR=44100; T=33.0; N=int(T*SR); out=np.zeros(N); rng=np.random.default_rng(1)
spec=importlib.util.spec_from_file_location('r','render_iowa.py')
src=open('render_iowa.py').read(); i=src.index('CUES = ['); j=src.index(']',src.index("(26.9, 'pop')"))+1
CUES=eval(src[i+7:j])
def pop():
    n=int(0.09*SR); t=np.arange(n)/SR; f=900*np.exp(-t/0.02)+350
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/0.025)*0.35
def whoosh():
    n=int(0.4*SR); t=np.arange(n)/SR; x=rng.normal(0,1,n)
    y=np.zeros(n); s=0; 
    for k in range(n):
        c=np.exp(-2*np.pi*(400+3000*np.sin(np.pi*k/n))/SR); s=(1-c)*x[k]+c*s; y[k]=s
    return y*np.sin(np.pi*t/t[-1])**2*0.5
P,Wh=pop(),whoosh()
for tc,k in CUES:
    s=P if k=='pop' else Wh; st=int((tc-(0.18 if k=='whoosh' else 0))*SR); out[st:st+len(s)]+=s[:N-st]
out/=max(1e-9,np.abs(out).max())*1.4
w=wave.open('work/sfx.wav','w');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((out*32767).astype(np.int16).tobytes())
print(len(CUES),'cues')
