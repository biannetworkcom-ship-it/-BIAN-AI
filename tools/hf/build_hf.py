#!/usr/bin/env python3
"""BIAN HyperFrames Reel builder (approved style, Jan 2027).
Usage: python3 build_hf.py posts/DATE.json OUTDIR
Writes OUTDIR/index.html (+assets, sfx.wav). Render with: cd OUTDIR && npx hyperframes render -o out.mp4 -q delivery -w 2
Structure: hook (number from frame 1) -> one scene per content slide (bullets one by one) -> CTA with follow chips (like/share/follow) -> 3D logo outro.
Audio: original synthesized pad + SFX only (no third-party music: library tracks caused a YouTube Content ID block)."""
import json, sys, os, shutil, html, re
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
HERE=os.path.dirname(os.path.abspath(__file__)); TOOLS=os.path.dirname(HERE)
post=json.load(open(sys.argv[1])); OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
for f in ['intro.mp4','outro.jpg','gsap.min.js']: shutil.copy(os.path.join(HERE,f),OUT)
shutil.copy(os.path.join(TOOLS,'logo.png'),OUT)
os.makedirs(os.path.join(OUT,'fonts'),exist_ok=True)
for f in os.listdir(os.path.join(TOOLS,'fonts')):
    if f.startswith('cairo-') and f.endswith('.woff2'): shutil.copy(os.path.join(TOOLS,'fonts',f),os.path.join(OUT,'fonts'))
NUMRE=re.compile(r'([−\-+]?\$?\d[\d,.]*%?(?:\s?[×x+=]\s?\$?\d[\d,.]*%?)*|Power BI|Excel|KPIs?|OCR|POS|ERP|AI)')
def T(s):
    s=html.escape(s or '')
    return NUMRE.sub(lambda m:f'<span class="num">{m.group(1)}</span>',s).replace('\n','<br>')
slides=post['slides']; hook=[s for s in slides if s['kind']=='hook'][0]
contents=[s for s in slides if s['kind']=='content']; cta=[s for s in slides if s['kind']=='cta'][0]
proof=hook.get('proof') or {}
tone={'red':'var(--red)','gold':'var(--gold)','green':'var(--green)'}.get(proof.get('tone','red'),'var(--red)')
scenes=[]; js=[]; ev={'whoosh':[],'pop':[],'hit':[],'chord':[]}
t=0.0
# hook
HD=3.6
scenes.append(f'''<div id="H" class="scene clip" data-start="0" data-duration="{HD}" data-track-index="0"><img class="logo" src="logo.png" alt="">
<div class="pill">{T(hook.get('kicker',''))}</div><h1 id="h-title">{T(hook.get('title',''))}</h1>
<div id="h-card" class="glass"><div id="h-num" class="num" style="color:{tone}">{T(proof.get('value',''))}</div><div id="h-lbl">{T(proof.get('label',''))}</div></div>
<div class="note" style="top:1440px">{T(proof.get('note',''))}</div></div>''')
js.append('tl.fromTo("#h-num",{scale:1},{scale:1.06,duration:0.8,ease:"sine.inOut",yoyo:true,repeat:3},0.2).to("#H",{opacity:0,duration:0.3,ease:IN},3.3);')
ev['hit'].append(0.3); t=3.4
for k,c in enumerate(contents):
    body=c.get('body',[])[:4]; dur=1.4+1.5*len(body)+1.6
    rows=''.join(f'<div class="row glass" id="c{k}r{i}"><div class="n">{i+1}</div><div class="tx">{T(b)}</div></div>' for i,b in enumerate(body))
    scenes.append(f'''<div id="C{k}" class="scene clip" data-start="{t:.2f}" data-duration="{dur+0.2:.2f}" data-track-index="{k+1}"><img class="logo" src="logo.png" alt="">
<div class="pill">{T(c.get('kicker',''))}</div><h2 class="c-title">{T(c.get('title',''))}</h2><div class="rows">{rows}</div></div>''')
    js.append(f'tl.fromTo("#C{k}",{{opacity:0}},{{opacity:1,duration:0.3}},{t:.2f}).fromTo("#C{k} .c-title",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.6,ease:E}},{t+0.1:.2f});')
    for i in range(len(body)):
        tt=t+1.2+i*1.5; js.append(f'tl.fromTo("#c{k}r{i}",{{x:-160,opacity:0}},{{x:0,opacity:1,duration:0.6,ease:E}},{tt:.2f});'); ev['pop'].append(tt)
    js.append(f'tl.to("#C{k}",{{opacity:0,duration:0.3,ease:IN}},{t+dur-0.15:.2f});'); ev['whoosh'].append(t); t+=dur
btn_green = post.get('cta_type')=='واتساب' or 'واتساب' in cta.get('button','')
ICON={'like':'<svg viewBox="0 0 24 24" width="54" height="54"><path d="M12 21s-7.5-4.6-9.5-9.2C1.2 8.6 3.3 5 6.8 5c2 0 3.5 1.1 5.2 3 1.7-1.9 3.2-3 5.2-3 3.5 0 5.6 3.6 4.3 6.8C19.5 16.4 12 21 12 21z" fill="#FF6B6B"/></svg>',
'share':'<svg viewBox="0 0 24 24" width="54" height="54"><path d="M13 5v4C7 9.5 4 13.5 3 19c2.5-3.5 5.5-5 10-5v4l8-6.5z" fill="#29ABE2"/></svg>',
'follow':'<svg viewBox="0 0 24 24" width="54" height="54"><circle cx="12" cy="12" r="10" fill="#FFC857"/><path d="M12 7v10M7 12h10" stroke="#07243A" stroke-width="2.6" stroke-linecap="round"/></svg>'}
chips=''.join(f'<div class="chip" id="ch{i}">{ICON[k]}<span>{v}</span></div>' for i,(k,v) in enumerate([('like','لايك'),('share','شير'),('follow','متابعة')]))
CD=7.4
scenes.append(f'''<div id="A" class="scene clip" data-start="{t:.2f}" data-duration="{CD+0.2}" data-track-index="8"><img id="a-logo" src="logo.png" alt="">
<h2 id="a-title">{T(cta.get('title',''))}</h2><div id="a-body">{T(' '.join(cta.get('body',[])))}</div>
<div id="a-btn" style="background:{'#25D366;color:#06301a' if btn_green else 'var(--gold);color:var(--navy)'}">{T(cta.get('button','احجز استشارتك'))}</div>
<div id="a-fh">تابعونا</div><div id="a-chips">{chips}</div>
<div id="a-handles"><span class="num">@biansolutions · @bian_business_ltd · bianbusiness.com</span></div></div>''')
js.append(f'tl.fromTo("#A",{{opacity:0}},{{opacity:1,duration:0.3}},{t:.2f}).fromTo("#a-logo",{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:0.8,ease:"back.out(1.6)"}},{t+0.1:.2f}).fromTo("#a-title",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.6,ease:E}},{t+0.4:.2f}).fromTo("#a-body",{{opacity:0}},{{opacity:1,duration:0.5}},{t+0.8:.2f}).fromTo("#a-btn",{{scale:0.8,opacity:0}},{{scale:1,opacity:1,duration:0.6,ease:"back.out(1.8)"}},{t+1.2:.2f}).fromTo("#a-fh",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.5,ease:E}},{t+2.4:.2f})')
for i in range(3):
    js[-1]+=f'.fromTo("#ch{i}",{{scale:0.5,opacity:0}},{{scale:1,opacity:1,duration:0.5,ease:"back.out(2)"}},{t+2.9+i*0.45:.2f})'; ev['pop'].append(t+2.9+i*0.45)
js[-1]+=f'.fromTo("#a-handles",{{opacity:0}},{{opacity:1,duration:0.5}},{t+4.4:.2f}).to("#a-btn",{{scale:1.04,duration:0.5,yoyo:true,repeat:3,ease:"sine.inOut"}},{t+4.6:.2f}).to("#A",{{opacity:0,duration:0.3,ease:IN}},{t+CD-0.1:.2f});'
ev['whoosh'].append(t); ev['chord'].append((t+0.5,2.5,392.0,0.13)); t+=CD
MASK='mix-blend-mode:lighten;-webkit-mask-image:radial-gradient(ellipse 58% 64% at 50% 50%,#000 50%,transparent 100%);mask-image:radial-gradient(ellipse 58% 64% at 50% 50%,#000 50%,transparent 100%)'
scenes.append(f'<video id="intro" class="clip" src="intro.mp4" muted data-start="{t:.2f}" data-duration="5.0" data-track-index="10" style="position:absolute;top:510px;left:0;width:1080px;height:900px;{MASK}"></video>')
scenes.append(f'<img id="outro" class="clip" src="outro.jpg" alt="" data-start="{t+4.95:.2f}" data-duration="2.15" data-track-index="11" style="position:absolute;top:510px;left:0;width:1080px;height:900px;{MASK}">')
js.append(f'tl.fromTo("#intro",{{opacity:0}},{{opacity:1,duration:0.3}},{t:.2f});'); ev['whoosh'].append(t); ev['chord'].append((t+0.7,4.0,261.63,0.2))
TOT=round(t+7.1,2)
js.append(f'tl.to("#root",{{opacity:0,duration:0.7,ease:IN}},{TOT-0.7:.2f});')
CSS=open(os.path.join(HERE,'style.css')).read()
doc=f'''<!doctype html><html lang="ar" dir="rtl" data-resolution="portrait"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOT}" data-width="1080" data-height="1920"><div class="hex"></div>
<audio id="sfx" class="clip" src="sfx.wav" data-start="0" data-duration="{TOT}" data-track-index="20" data-volume="1"></audio>
{''.join(scenes)}<div id="prog" class="clip" data-start="0" data-duration="{TOT}" data-track-index="12"></div></div>
<script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});const E="power3.out",IN="power1.in";
tl.fromTo("#prog",{{scaleX:0}},{{scaleX:1,duration:{TOT},ease:"none"}},0);
{chr(10).join(js)}
window.__timelines["main"]=tl;tl.seek(0);</script></body></html>'''
open(os.path.join(OUT,'index.html'),'w').write(doc)
json.dump({"id":"bian-reel","name":"bian-reel"},open(os.path.join(OUT,'meta.json'),'w'))
# ---- original audio (pad + sfx)
SR=48000; out=np.zeros(int(SR*TOT)); rng=np.random.default_rng(7)
def place(sig,tt,g):
    i=int(tt*SR); n=min(len(sig),len(out)-i)
    if n>0: out[i:i+n]+=sig[:n]*g
def whoosh(d=0.6):
    n=int(SR*d); x=rng.standard_normal(n); tt=np.linspace(0,1,n); y=np.zeros(n); seg=int(SR*0.02)
    for k in range(0,n,seg):
        f=300+3200*np.sin(np.pi*tt[k]); sos=butter(2,[max(80,f*0.6),min(SR/2-100,f*1.4)],btype='band',fs=SR,output='sos'); y[k:k+seg]=sosfilt(sos,x[k:k+seg])
    return y*np.sin(np.pi*tt)**1.5/np.max(np.abs(y))
def pop(f=880,d=0.12):
    tt=np.arange(int(SR*d))/SR; return np.sin(2*np.pi*f*tt*(1+0.3*np.exp(-tt*40)))*np.exp(-tt*35)
def hit(d=1.2):
    tt=np.arange(int(SR*d))/SR; return np.sin(2*np.pi*55*tt)*np.exp(-tt*4)+0.4*np.sin(2*np.pi*110*tt)*np.exp(-tt*6)
def chord(d=3.0,root=261.63):
    tt=np.arange(int(SR*d))/SR; y=sum(np.sin(2*np.pi*root*r*tt)*a for r,a in [(1,1),(1.25,.7),(1.5,.6),(2,.4)]); return y*np.minimum(1,tt/0.05)*np.exp(-tt*1.2)/2.7
def pad(t0,d,fr,g):
    n=int(SR*d); tt=np.arange(n)/SR; env=np.minimum(1,tt/1.2)*np.minimum(1,(d-tt)/1.2)
    place(sum(np.sin(2*np.pi*f*tt)+0.3*np.sin(2*np.pi*2*f*tt) for f in fr)/len(fr)*env,t0,g)
prog=[[220.0,261.63,329.63],[174.61,220.0,261.63],[261.63,329.63,392.0],[196.0,246.94,293.66]]
for k in range(int(TOT//4)+1): pad(k*4.0,4.6,prog[k%4],0.045)
for x in ev['whoosh']: place(whoosh(),max(0,x-0.1),0.11)
for i,x in enumerate(ev['pop']): place(pop(660+(i%5)*110),x,0.06)
for x in ev['hit']: place(hit(),x,0.2)
for (x,d,r,g) in ev['chord']: place(chord(d,r),x,g)
fade=np.ones(len(out)); n=int(SR*1.5); fade[-n:]=np.linspace(1,0,n); out*=fade
out=out/np.max(np.abs(out))*0.8; sf.write(os.path.join(OUT,'sfx.wav'),np.stack([out,out],1),SR)
print(f"HF_BUILT {OUT} duration={TOT}s scenes={len(contents)}")
