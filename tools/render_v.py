"""Vertical 1080x1920 clips from EP02 (approved Reel v3 look: gold hook line + white line, big).
Usage: python3 render_v.py CLIP_ID   (A, B, D = screen clips; E = intro face clip)"""
import sys, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
clip = sys.argv[1]
sys.argv = ["x", "/dev/null", "0", "0"]
_src = open("/home/claude/ep2/render.py").read().split("# ---------------------------------------------------------------- build sprites")[0]
exec(_src)
W, H = 1080, 1920
CLIPS = {
 "E": dict(kind="cam", a=0.6, b=50.9, l1="أرقامك موجودة…", l2="لكنها متفرقة!"),
 "A": dict(kind="scr", a=15.3, b=61.2, l1="عندك أكتر من شركة؟", l2="شوف أرقامها كلها في شاشة!"),
 "B": dict(kind="scr", a=120.25, b=173.7, l1="ضغطة واحدة…", l2="وتعرف وضع أي شركة!"),
 "D": dict(kind="scr", a=441.4, b=499.4, l1="تقارير متفرقة وقرار متأخر؟", l2="خلّي الداشبورد يجمعها ليك!"),
}
C = CLIPS[clip]
if C["kind"] == "scr":
    E0, E1 = v2e(C["a"]), v2e(C["b"]); SRC = SCR; caps = [(v2e(a) - E0, v2e(b) - E0, t) for a, b, t in CAPS if b > C["a"] and a < C["b"]]
else:
    E0, E1 = C["a"], C["b"]; SRC = INTRO; caps = [(a - E0, b - E0, t) for a, b, t in INTRO_CAPS if b > E0 and a < E1]
DUR = E1 - E0; END_LEN = 2.6; TOT = DUR + END_LEN

def fit_lines(text, color, maxw=960, start=128, mn=76):
    s = start
    while s > mn:
        im = text_img(text, s, 800, color)
        if im.width <= maxw: return im
        s -= 6
    return text_img(text, mn, 800, color, maxw=maxw)

# ---------- static layers
bg = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(bg, "RGBA")
for x in range(0, W, 84): d.line([(x, 0), (x, H)], fill=(127, 211, 245, 8))
for y in range(0, H, 84): d.line([(0, y), (W, y)], fill=(127, 211, 245, 8))
BGV = cv2.cvtColor(np.array(bg), cv2.COLOR_RGB2BGR)
top = Image.new("RGBA", (W, 900), (0, 0, 0, 0))
lg = logo(130); top.paste(lg, (W - 50 - lg.width, 60), lg)
p = text_img("BIAN | أدوات العمل · الحلقة 02", 30, 800, ICE); pp = rrect(p.width + 50, 58, 29, (41, 171, 226, 46), SKY + (210,), 3)
pp.paste(p, (25, (58 - p.height) // 2 + 2), p); top.paste(pp, (50, 78), pp)
h1 = fit_lines(C["l1"], (247, 197, 72)); h2 = fit_lines(C["l2"], CREAM)
top.paste(h1, ((W - h1.width) // 2, 190), h1); top.paste(h2, ((W - h2.width) // 2, 190 + h1.height - 20), h2)
TOP = Layer(top, 0, 0)
PY0 = 190 + h1.height - 20 + h2.height + 20
PANW, PANH = 1000, (900 if C["kind"] == "scr" else 820)
PANX = (W - PANW) // 2
_m = Image.new("L", (PANW, PANH), 0); ImageDraw.Draw(_m).rounded_rectangle((0, 0, PANW - 1, PANH - 1), 26, fill=255)
VMASK = (np.array(_m, np.float32) / 255.0)[:, :, None]
fr_im = Image.new("RGBA", (PANW + 12, PANH + 12), (0, 0, 0, 0)); ImageDraw.Draw(fr_im).rounded_rectangle((0, 0, PANW + 11, PANH + 11), 30, outline=SKY + (230,), width=4)
VFR = Layer(fr_im, PANX - 6, PY0 - 6)
CAPY = PY0 + PANH + 30
VCAPS = []
for a, b, t in caps:
    im = text_img(t, 50, 800, CREAM, GOLD)
    if im.width > 980:  # wrap into two lines
        words = t.split(); best = None
        for k in range(1, len(words)):
            l1, l2 = " ".join(words[:k]), " ".join(words[k:])
            w1, w2 = text_img(l1, 50, 800).width, text_img(l2, 50, 800).width
            if best is None or max(w1, w2) < best[0]: best = (max(w1, w2), l1, l2)
        i1 = text_img(best[1], 50, 800, CREAM, GOLD, maxw=980); i2 = text_img(best[2], 50, 800, CREAM, GOLD, maxw=980)
        im = Image.new("RGBA", (max(i1.width, i2.width), i1.height + i2.height - 16), (0, 0, 0, 0))
        im.paste(i1, ((im.width - i1.width) // 2, 0), i1); im.paste(i2, ((im.width - i2.width) // 2, i1.height - 16), i2)
    box = rrect(im.width + 50, im.height + 24, 22, (5, 20, 34, 200)); box.paste(im, (25, 12), im)
    VCAPS.append((max(0, a), min(DUR, b), Layer(box, (W - box.width) // 2, CAPY)))
cta = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
c1 = text_img("الحلقة كاملة على", 44, 800, CREAM); c2 = text_img("قناة بيان في يوتيوب", 44, 800, GOLD)
x = (W - c1.width - c2.width - 14) // 2; cta.paste(c2, (x, 30), c2); cta.paste(c1, (x + c2.width + 14, 30), c1)
CTA = Layer(cta, 0, 1700)
def vend():
    im = Image.new("RGBA", (W, H), (5, 26, 43, 238)); dd = ImageDraw.Draw(im)
    lg = logo(300); im.paste(lg, ((W - lg.width) // 2, 520), lg)
    t1 = text_img("شاهد الحلقة كاملة", 70, 800, CREAM); im.paste(t1, ((W - t1.width) // 2, 860), t1)
    t2 = text_img("على قناة بيان في يوتيوب", 60, 800, GOLD); im.paste(t2, ((W - t2.width) // 2, 960), t2)
    t3 = text_img("تابع @biansolutions", 46, 800, ICE); im.paste(t3, ((W - t3.width) // 2, 1090), t3)
    return im
VEND = Layer(vend(), 0, 0)
ZKS = [(v2e(k[0]) - E0,) + tuple(k[1:4]) + ((k[4] if len(k) > 4 else 1.0),) for k in ZK]
def vzoom(e):
    i = 0
    for j, k in enumerate(ZKS):
        if e >= k[0]: i = j
    k = ZKS[i]; prev = ZKS[i - 1] if i > 0 else k
    if e < ZKS[0][0]: return ZKS[0][1:4]
    q = eio((e - k[0]) / k[4]); return tuple(prev[j] + (k[j] - prev[j]) * q for j in (1, 2, 3))

# ---------- render
out = f"/home/claude/ep2/clip_{clip}_v.mp4"
cap = cv2.VideoCapture(SRC); cap.set(cv2.CAP_PROP_POS_FRAMES, round(E0 * FPS))
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
last = None
for n in range(round(TOT * FPS)):
    t = n / FPS
    if t < DUR:
        ok, s = cap.read()
        if ok:
            if C["kind"] == "scr":
                g = cv2.cvtColor(cv2.resize(s[100:950, 100:1800], (170, 85)), cv2.COLOR_BGR2GRAY)
                if g.std() >= 12 or last is None: last = s
            else: last = s
    s = last
    fr = BGV.copy()
    if C["kind"] == "scr":
        cx, cy, z = vzoom(t); z = max(z, 1.45)   # vertical panel: always a bit closer than the wide cut
        cw = BW / z; ch = cw * PANH / PANW
        if ch > BH: ch = BH; cw = ch * PANW / PANH
        x0 = min(max(cx - cw / 2, BX), BX + BW - cw); y0 = min(max(cy - ch / 2, BY), BY + BH - ch)
    else:
        zc = 1.0 + 0.06 * (t / DUR); ch = 1080 / zc; cw = ch * PANW / PANH
        x0 = 960 - cw / 2; y0 = 1080 * 0.40 - ch * 0.40
    sx, sy = PANW / cw, PANH / ch
    M = np.float32([[sx, 0, -x0 * sx], [0, sy, -y0 * sy]])
    panel = cv2.warpAffine(s, M, (PANW, PANH), flags=cv2.INTER_LINEAR)
    roi = fr[PY0:PY0 + PANH, PANX:PANX + PANW].astype(np.float32)
    fr[PY0:PY0 + PANH, PANX:PANX + PANW] = (roi * (1 - VMASK) + panel.astype(np.float32) * VMASK).astype(np.uint8)
    VFR.blend(fr); TOP.blend(fr)
    for a, b, L in VCAPS:
        if a <= t <= b: L.blend(fr, window(t, a, b, 0.2, 0.18))
    CTA.blend(fr, 0.85 + 0.15 * math.sin(t * 3))
    if t >= DUR - 0.2:
        VEND.blend(fr, ease((t - DUR + 0.2) / 0.5))
        if t > TOT - 0.4: fr = (fr.astype(np.float32) * max(0, (TOT - t) / 0.4)).astype(np.uint8)
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
# audio
asrc = "/home/claude/ep2/vo_edit.wav" if C["kind"] == "scr" else "/home/claude/ep2/intro_clean.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-ss", f"{E0:.3f}", "-t", f"{DUR:.3f}", "-i", asrc, "-filter_complex",
    f"[1:a]aresample=48000,pan=mono|c0=c0,afade=t=in:d=0.05,afade=t=out:st={DUR-0.3:.2f}:d=0.3,apad=whole_dur={TOT:.3f},volume=-1.5dB,alimiter=limit=0.89,pan=stereo|c0=c0|c1=c0[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
    f"/home/claude/ep2/BIAN_EP02_clip_{clip}.mp4"], check=True)
Image.fromarray(cv2.cvtColor(BGV, cv2.COLOR_BGR2RGB))
print("DONE", clip, round(TOT, 1))
