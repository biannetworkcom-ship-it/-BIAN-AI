"""BIAN EP03 «تجربتي مع SkyDive» compositor.
Usage: python3 sky.py EDL_MODULE OUT_BASENAME   (e.g. python3 sky.py edl_sample sample)
Builds the voice track from the EDL, renders frames with OpenCV and pipes them to ffmpeg, then muxes."""
import sys, json, math, subprocess, importlib
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "/home/claude/media-repo/tools")
from build import font, width, runs, seg_len, logo

W, H, FPS = 1920, 1080, 30
NAVY = (7, 36, 58); SKY = (41, 171, 226); ICE = (127, 211, 245); CREAM = (246, 250, 252)
MUTED = (169, 196, 214); GOLD = (255, 200, 87); GREEN = (79, 209, 165); RED = (255, 107, 107)
OFF = 80.75                       # phone time = screen time + OFF
SERIES = "أدوات العمل · الحلقة 03"
AUD = {"in": "in_c.wav", "cl": "cl_c.wav", "ph": "ph_c.wav", "ad": "ad_c.wav"}
VID = {"in": "intro.mp4", "cl": "closing.mp4", "sc": "screen.mp4", "ts": "ten_sites.mp4", "ad": "adel.mp4"}

# ------------------------------------------------------------------ drawing helpers
def text_img(text, size, weight=800, color=CREAM, num_color=None, maxw=None):
    f = font(weight, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w = int(width(d0, text, f)) + 8; h = int(size * 1.75)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 4
    for ar, t in runs(text):
        col = color
        if num_color and not ar and any(c.isdigit() for c in t): col = num_color
        d.text((x, int(size * 0.18)), t, font=(f.ar if ar else f.lat), fill=col, direction=("rtl" if ar else "ltr"))
        x += seg_len(f, ar, t)
    if maxw and im.width > maxw:
        r = maxw / im.width; im = im.resize((maxw, int(im.height * r)), Image.LANCZOS)
    return im

def wrap_img(text, size, weight, color, maxw, num_color=None, gap=-14, align="center"):
    words = text.split(); lines = []; cur = []
    for wd in words:
        trial = " ".join(cur + [wd])
        if cur and text_img(trial, size, weight).width > maxw: lines.append(" ".join(cur)); cur = [wd]
        else: cur.append(wd)
    if cur: lines.append(" ".join(cur))
    ims = [text_img(l, size, weight, color, num_color, maxw=maxw) for l in lines]
    w = max(i.width for i in ims); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims:
        x = (w - i.width) // 2 if align == "center" else w - i.width
        out.paste(i, (x, y), i); y += i.height + gap
    return out

def rrect(w, h, r, fill, outline=None, ow=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=ow)
    return im

def shadow(im, blur=18, alpha=150, off=10):
    pad = blur * 2
    s = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad + off), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    blk = Image.new("RGBA", im.size, (0, 0, 0, 255)); blk.putalpha(a)
    s.paste(blk, (pad, pad + off), blk); s = s.filter(ImageFilter.GaussianBlur(blur)); s.paste(im, (pad, pad), im)
    return s, pad

class Layer:
    def __init__(self, im, x, y):
        a = np.array(im.convert("RGBA")); self.x, self.y = int(x), int(y)
        self.rgb = cv2.cvtColor(a[:, :, :3], cv2.COLOR_RGB2BGR).astype(np.float32)
        self.a = a[:, :, 3:4].astype(np.float32) / 255.0
        self.w, self.h = a.shape[1], a.shape[0]
    def blend(self, frame, op=1.0, dy=0, dx=0):
        if op <= 0.01: return
        y0 = self.y + int(dy); x0 = self.x + int(dx); h, w = self.a.shape[:2]
        ya, yb = max(0, y0), min(H, y0 + h); xa, xb = max(0, x0), min(W, x0 + w)
        if ya >= yb or xa >= xb: return
        sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
        roi = frame[ya:yb, xa:xb].astype(np.float32); al = self.a[sl] * op
        frame[ya:yb, xa:xb] = (roi * (1 - al) + self.rgb[sl] * al).astype(np.uint8)

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def eio(x): x = min(1, max(0, x)); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def window(t, a, b, fi=0.35, fo=0.3):
    if t < a or t > b: return 0.0
    return min(ease((t - a) / fi), ease((b - t) / fo))

# ------------------------------------------------------------------ static layers
def make_bg():
    im = Image.new("RGB", (W, H), NAVY)
    glow = Image.new("RGB", (W, H), (0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((900, -500, 2300, 600), fill=(14, 70, 104)); g.ellipse((-600, 500, 800, 1500), fill=(10, 56, 86))
    glow = glow.filter(ImageFilter.GaussianBlur(200))
    im = Image.fromarray(np.clip(np.array(im, np.int16) + np.array(glow, np.int16), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W, 84): d.line([(x, 0), (x, H)], fill=(127, 211, 245, 8))
    for y in range(0, H, 84): d.line([(0, y), (W, y)], fill=(127, 211, 245, 8))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
BG = make_bg()

# panel (screen / guest) geometry
PW, PH = 1530, 850; PX, PY = (W - PW) // 2, 100
_m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(_m).rounded_rectangle((0, 0, PW - 1, PH - 1), 22, fill=255)
PMASK = (np.array(_m, np.float32) / 255.0)[:, :, None]
_pf = Image.new("RGBA", (PW + 16, PH + 16), (0, 0, 0, 0))
ImageDraw.Draw(_pf).rounded_rectangle((0, 0, PW + 15, PH + 15), 26, outline=SKY + (230,), width=4)
PFRAME = Layer(_pf, PX - 8, PY - 8)
CAP_Y = 968
# camera letterbox band (hides the teleprompter app badge that wanders over the corners)
LB0, LB1 = 180, 900
_lb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(_lb)
dl.line([(0, LB0 - 2), (W, LB0 - 2)], fill=SKY + (200,), width=3); dl.line([(0, LB1 + 1), (W, LB1 + 1)], fill=SKY + (200,), width=3)
LBLINES = Layer(_lb, 0, 0)

def header(y=6, hh=88):
    im = Image.new("RGBA", (W, hh), (0, 0, 0, 0))
    lg = logo(108); im.paste(lg, (W - 60 - lg.width, (hh - lg.height) // 2), lg)
    t = text_img(SERIES, 28, 600, MUTED); im.paste(t, (W - 60 - lg.width - 26 - t.width, (hh - t.height) // 2 + 4), t)
    return Layer(im, 0, y)
HDR_P = header(6, 88)          # panel layouts
HDR_C = header(46, 88)         # letterbox top bar

def pill(text, size=30, fill=(41, 171, 226, 46), col=CREAM, out=SKY + (200,)):
    t = text_img(text, size, 800, col)
    p = rrect(t.width + 56, int(size * 1.9), int(size * 0.95), fill, out, 2)
    p.paste(t, (28, (p.height - t.height) // 2 + 2), t); return p

def chapter_card(num, title, sub):
    im = Image.new("RGBA", (W, H), (5, 26, 43, 226)); d = ImageDraw.Draw(im)
    n = text_img(num, 150, 800, SKY); im.paste(n, ((W - n.width) // 2, 290), n)
    d.rounded_rectangle((W // 2 - 60, 520, W // 2 + 60, 528), 4, fill=GOLD)
    t = text_img(title, 92, 800, CREAM); im.paste(t, ((W - t.width) // 2, 560), t)
    s = text_img(sub, 42, 600, ICE); im.paste(s, ((W - s.width) // 2, 720), s)
    return Layer(im, 0, 0)

def caption(text, y_center):
    t = wrap_img(text, 44, 800, CREAM, 1480, GOLD)
    return Layer(t, (W - t.width) // 2, y_center - t.height // 2)

def command_card(text):
    lab = text_img("أمر صوتي إلى سكاي دايف", 28, 800, GOLD)
    body = wrap_img(text, 38, 800, CREAM, 820, GOLD, align="right")
    w = max(lab.width, body.width) + 110; h = lab.height + body.height + 10
    card = rrect(w, h, 24, (7, 30, 50, 238)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((w - 8, 0, w - 1, h - 1), 4, fill=GOLD)
    # microphone glyph
    cx, cy = 42, 44
    d.rounded_rectangle((cx - 11, cy - 22, cx + 11, cy + 8), 11, fill=GOLD)
    d.arc((cx - 19, cy - 16, cx + 19, cy + 18), 0, 180, fill=GOLD, width=4)
    d.line((cx, cy + 18, cx, cy + 28), fill=GOLD, width=4); d.line((cx - 10, cy + 28, cx + 10, cy + 28), fill=GOLD, width=4)
    card.paste(lab, (w - 30 - lab.width, 4), lab); card.paste(body, (w - 30 - body.width, lab.height - 4), body)
    s, pad = shadow(card)
    return Layer(s, PX + PW - 30 - w - pad, PY + 30 - pad)

def badge(text):
    p = pill(text, 30, GOLD + (255,), NAVY, None)
    return Layer(p, PX + 30, PY + 26)

def source_tag(text, y):
    p = pill(text, 24, (5, 20, 34, 200), ICE, None)
    return Layer(p, 60, y)

def info_card(title, rows, src):
    tt = text_img(title, 40, 800, GOLD); ims = [text_img(r, 46, 800, CREAM, GOLD) for r in rows]
    st = text_img(src, 24, 600, MUTED)
    w = max([tt.width, st.width] + [i.width for i in ims]) + 90
    h = tt.height + sum(i.height - 6 for i in ims) + st.height + 30
    card = rrect(w, h, 28, (7, 30, 50, 236)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((w - 8, 0, w - 1, h - 1), 4, fill=SKY)
    y = 10; card.paste(tt, (w - 40 - tt.width, y), tt); y += tt.height
    for i in ims: card.paste(i, (w - 40 - i.width, y), i); y += i.height - 6
    card.paste(st, (w - 40 - st.width, y + 4), st)
    s, pad = shadow(card)
    return s, pad

def lower_third(name, role):
    lg = logo(84); n = text_img(name, 50, 800, CREAM); r = text_img(role, 30, 600, GOLD)
    w = max(n.width, r.width) + lg.width + 90; h = 128
    im = rrect(w, h, 24, (7, 30, 50, 232)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((w - 8, 0, w - 1, h - 1), 4, fill=SKY)
    im.paste(lg, (24, (h - lg.height) // 2), lg); im.paste(n, (w - 30 - n.width, 6), n); im.paste(r, (w - 30 - r.width, 66), r)
    s, pad = shadow(im)
    return Layer(s, W - 70 - w - pad, LB1 - 150 - pad)

def guest_third(name, role):
    n = text_img(name, 44, 800, CREAM); r = text_img(role, 28, 600, GOLD)
    w = max(n.width, r.width) + 70; h = 116
    im = rrect(w, h, 22, (7, 30, 50, 232)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((w - 8, 0, w - 1, h - 1), 4, fill=SKY)
    im.paste(n, (w - 30 - n.width, 4), n); im.paste(r, (w - 30 - r.width, 60), r)
    s, pad = shadow(im)
    return Layer(s, PX + PW - 30 - w - pad, PY + PH - 40 - h - pad)

def title_card(title, sub):
    im = Image.new("RGBA", (W, H), (5, 26, 43, 214)); d = ImageDraw.Draw(im)
    lg = logo(200); im.paste(lg, ((W - lg.width) // 2, 190), lg)
    p = pill(SERIES, 40); im.paste(p, ((W - p.width) // 2, 420), p)
    t = text_img(title, 112, 800, CREAM); im.paste(t, ((W - t.width) // 2, 540), t)
    d.rounded_rectangle((W // 2 - 70, 750, W // 2 + 70, 758), 4, fill=GOLD)
    s = wrap_img(sub, 50, 800, GOLD, 1500); im.paste(s, ((W - s.width) // 2, 790), s)
    return Layer(im, 0, 0)

def sudan_flag(w=300):
    h = w // 2; im = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h // 3), fill=(210, 16, 52)); d.rectangle((0, h // 3, w, 2 * h // 3), fill=(255, 255, 255))
    d.rectangle((0, 2 * h // 3, w, h), fill=(0, 0, 0)); d.polygon([(0, 0), (w * 0.38, h / 2), (0, h)], fill=(0, 114, 41))
    return im

def end_card():
    im = Image.new("RGBA", (W, H), (5, 26, 43, 238)); d = ImageDraw.Draw(im)
    lg = logo(260); im.paste(lg, ((W - lg.width) // 2, 170), lg)
    fl = sudan_flag(220); im.paste(fl, ((W - fl.width) // 2, 450), fl)
    t = text_img("من أجل سودان أفضل", 84, 800, CREAM); im.paste(t, ((W - t.width) // 2, 590), t)
    a = text_img("بيان", 60, 800, CREAM); b = text_img("بالعمل", 60, 800, GOLD)
    x = (W - a.width - b.width - 18) // 2; im.paste(b, (x, 740), b); im.paste(a, (x + b.width + 18, 740), a)
    u = text_img("bianbusiness.com  ·  @biansolutions", 38, 800, SKY); im.paste(u, ((W - u.width) // 2, 860), u)
    return Layer(im, 0, 0)

# ------------------------------------------------------------------ sources
class Src:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(path); self.cur = -1; self.last = None
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
    def at(self, t):
        idx = max(0, min(self.n - 1, int(round(t * FPS))))
        if idx == self.cur and self.last is not None: return self.last
        if idx < self.cur or idx - self.cur > 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx); self.cur = idx - 1
        while self.cur < idx - 1:
            if not self.cap.grab(): break
            self.cur += 1
        ok, f = self.cap.read()
        if ok: self.last = f; self.cur = idx
        return self.last
SRCS = {}
def src(k):
    if k not in SRCS: SRCS[k] = Src(VID[k])
    return SRCS[k]

def scr_clean(f):
    f = f.copy()
    r = f[30:180, 1800:1916]                                       # browser / maps profile avatar + name tooltip
    f[30:180, 1800:1916] = cv2.blur(cv2.blur(r, (61, 61)), (61, 61))
    return f

def interp(keys, t):  # keys [(t, v...)] piecewise linear, eased
    if t <= keys[0][0]: return keys[0][1:]
    for (a, *va), (b, *vb) in zip(keys, keys[1:]):
        if t <= b:
            q = (t - a) / (b - a) if b > a else 1
            return tuple(x + (y - x) * q for x, y in zip(va, vb))
    return keys[-1][1:]

def zinterp(keys, t):  # zoom keys [(t, cx, cy, z)] with eased moves of 1.2 s ending at each key's t
    if t <= keys[0][0]: return keys[0][1:]
    for (a, *va), (b, *vb) in zip(keys, keys[1:]):
        if t <= b:
            st = max(a, b - 1.2); q = eio((t - st) / (b - st)) if t > st else 0
            return tuple(x + (y - x) * q for x, y in zip(va, vb))
    return keys[-1][1:]

def put_panel(fr, img):
    roi = fr[PY:PY + PH, PX:PX + PW].astype(np.float32)
    fr[PY:PY + PH, PX:PX + PW] = (roi * (1 - PMASK) + img.astype(np.float32) * PMASK).astype(np.uint8)

def crop_resize(f, cx, cy, w, h, ow, oh, bounds):
    bx0, by0, bx1, by1 = bounds
    w = min(w, bx1 - bx0); h = min(h, by1 - by0)
    x0 = min(max(cx - w / 2, bx0), bx1 - w); y0 = min(max(cy - h / 2, by0), by1 - h)
    sx, sy = ow / w, oh / h
    M = np.float32([[sx, 0, -x0 * sx], [0, sy, -y0 * sy]])
    return cv2.warpAffine(f, M, (ow, oh), flags=cv2.INTER_AREA if sx < 1 else cv2.INTER_LINEAR)

SCR_B = (0, 80, 1916, 1030)    # screen content (no tab bar / taskbar)

def piece_at(clip, lt):
    mp = clip.get("mp") or []
    for i, (kk, a, b, acc) in enumerate(mp):
        nxt = mp[i + 1][3] if i + 1 < len(mp) else 1e9
        if lt < nxt: return i, a + min(lt - acc, b - a)
    return 0, lt

def render_base(clip, lt):
    v = clip["vid"]; k = v["k"]; fr = BG.copy()
    if k == "cam":                                   # letterbox camera
        pi, st = piece_at(clip, lt) if v.get("follow") else (0, v["a"] + lt)
        f = src(v["src"]).at(st)
        if f.shape[1] != W: f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
        z = v.get("z0", 1.0) + v.get("push", 0.03) * (lt / max(1, clip["dur"])) + (0.07 if (v.get("follow") and pi % 2) else 0)
        cw, ch = W / z, (LB1 - LB0) / z
        band = crop_resize(f, v.get("cx", 900), v.get("cy", 540), cw, ch, W, LB1 - LB0, (0, LB0, W, LB1))
        fr[LB0:LB1] = band; LBLINES.blend(fr); HDR_C.blend(fr)
    elif k in ("scr", "sband"):                      # screen recording, in panel or in letterbox band
        if v["map"] == "sync": s = piece_at(clip, lt)[1] - OFF
        else: s = interp(v["map"], lt)[0]
        f = scr_clean(src(v.get("src", "sc")).at(s))
        cx, cy, z = zinterp(v["zoom"], lt)
        if k == "scr":
            img = crop_resize(f, cx, cy, 1710 / z, 950 / z, PW, PH, SCR_B)
            put_panel(fr, img); PFRAME.blend(fr); HDR_P.blend(fr)
        else:
            band = crop_resize(f, cx, cy, 1916 / z, 718 / z, W, LB1 - LB0, SCR_B)
            fr[LB0:LB1] = band; LBLINES.blend(fr); HDR_C.blend(fr)
    elif k == "guest":
        f = src(v["src"]).at(v["a"] + lt)
        z = 1.0 + 0.04 * lt / max(1, clip["dur"])
        img = crop_resize(f, 960, 539, 1916 / z, 1064 / z, PW, PH, (0, 0, 1920, 1078))
        put_panel(fr, img); PFRAME.blend(fr); HDR_P.blend(fr)
    elif k == "img":
        im = IMG.setdefault(v["path"], cv2.imread(v["path"]))
        z = 1.0 + 0.08 * lt / max(1, clip["dur"])
        ih, iw = im.shape[:2]; ch = iw * (LB1 - LB0) / W
        band = crop_resize(im, iw / 2, ih / 2, iw / z, min(ih, ch) / z, W, LB1 - LB0, (0, 0, iw, ih))
        fr[LB0:LB1] = band; LBLINES.blend(fr); HDR_C.blend(fr)
    return fr
IMG = {}

# ------------------------------------------------------------------ build
SIL = {k: json.load(open(f"sil_{k}.json")) for k in ("ph", "cl", "in")}
def tighten(k, a, b, keep=0.3):
    out = []; cur = a
    for s0, s1 in SIL.get(k, []):
        if s1 <= a or s0 >= b: continue
        s0, s1 = max(s0, a), min(s1, b)
        if s1 - s0 < keep + 0.15: continue
        if s0 - cur > 0.08: out.append((k, cur, s0 + keep / 2))
        cur = s1 - keep / 2
    if b - cur > 0.08: out.append((k, cur, b))
    return out

def build(E, base):
    clips = E.CLIPS
    for c in clips:
        if c.get("tight"):
            c["aud"] = [p for (k, a, b) in c["aud"] for p in tighten(k, a, b)]
            c["gap"] = c.get("gap", 0.0) if "gap" in c else 0.0
    # voice track + timeline
    voice = []; t = 0.0
    for c in clips:
        segs = c.get("aud", [])
        if segs:
            pieces = []
            for (k, a, b) in segs:
                x, sr = sf.read(AUD[k], dtype="float32", start=int(a * 48000), stop=int(b * 48000))
                n = len(x); fd = min(240, n // 4)
                x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
                pieces.append(x); pieces.append(np.zeros(int(c.get("gap", 0.12) * 48000), np.float32))
            x = np.concatenate(pieces)
            dur = max(c.get("dur", 0), len(x) / 48000)
        else:
            dur = c["dur"]; x = np.zeros(0, np.float32)
        nfr = int(round(dur * FPS)); dur = nfr / FPS
        buf = np.zeros(int(round(dur * 48000)), np.float32); buf[:min(len(x), len(buf))] = x[:len(buf)]
        voice.append(buf); c["t0"] = t; c["dur"] = dur; c["nfr"] = nfr; t += dur
        # source-time -> local-time for captions
        acc = 0.0; mp = []
        for (k, a, b) in segs: mp.append((k, a, b, acc)); acc += (b - a) + c.get("gap", 0.12)
        c["mp"] = mp
    TOTAL = t
    vo = np.concatenate(voice); sf.write(f"{base}_voice.wav", vo, 48000)
    def loc(c, k, s):
        for (kk, a, b, acc) in c["mp"]:
            if kk == k and a - 0.05 <= s <= b + 0.05: return acc + min(max(s, a), b) - a
        return None
    # overlays
    OV = []; cues = []
    for c in clips:
        t0 = c["t0"]
        lay = "cam" if c["vid"]["k"] in ("cam", "sband", "img") else "panel"
        cy = 990 if lay == "cam" else CAP_Y + 48
        for (k, a, b, text) in c.get("caps", []):
            la, lb = loc(c, k, a), loc(c, k, b)
            if la is None or lb is None: continue
            OV.append((t0 + la, t0 + lb, caption(text, cy), "cap"))
        for o in c.get("ov", []):
            kind = o[0]; a, b = t0 + o[1], t0 + min(o[2], c["dur"])
            if kind == "cmd": OV.append((a, b, command_card(o[3]), "card")); cues.append({"t": a, "k": "pop"})
            elif kind == "badge": OV.append((a, b, badge(o[3]), "card"))
            elif kind == "src": OV.append((a, b, source_tag(o[3], (LB1 - 70) if lay == "cam" else (PY + PH - 70)), "fade"))
            elif kind == "info":
                s, pad = info_card(o[3], o[4], o[5]); OV.append((a, b, Layer(s, 70 - pad, LB0 + 60 - pad), "card")); cues.append({"t": a, "k": "pop"})
            elif kind == "lt": OV.append((a, b, lower_third(o[3], o[4]), "card"))
            elif kind == "gt": OV.append((a, b, guest_third(o[3], o[4]), "card"))
            elif kind == "title": OV.append((a, b, title_card(o[3], o[4]), "full"))
            elif kind == "chapter": OV.append((a, b, chapter_card(o[3], o[4], o[5]), "full")); cues.append({"t": a - 0.25, "k": "whoosh"})
            elif kind == "end": OV.append((a, b, end_card(), "full")); cues.append({"t": a, "k": "whoosh"})
            elif kind == "note":
                p = pill(o[3], 30, (255, 200, 87, 255), NAVY, None)
                OV.append((a, b, Layer(p, (W - p.width) // 2, (PY + 24) if lay == "panel" else (LB0 + 24)), "card"))
            elif kind == "pill":
                p = pill(o[3]); OV.append((a, b, Layer(p, 60, (22 if lay == "panel" else 62)), "static"))
    json.dump({"T": TOTAL, "cues": cues}, open(f"{base}_sfx.json", "w"))
    # render
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", f"{base}_v.mp4"],
                           stdin=subprocess.PIPE)
    only = getattr(E, "ONLY", None)
    n = 0
    for c in clips:
        for i in range(c["nfr"]):
            T = c["t0"] + i / FPS
            if only is not None:
                if any(abs(T - x) < 0.5 / FPS for x in only):
                    fr = render_base(c, i / FPS)
                    for (a, b, L, kind) in OV:
                        if a <= T <= b: L.blend(fr, 1.0)
                    cv2.imwrite(f"stills/s_{T:07.2f}.jpg", cv2.resize(fr, (960, 540)))
                n += 1; continue
            fr = render_base(c, i / FPS)
            for (a, b, L, kind) in OV:
                if not (a <= T <= b): continue
                if kind == "cap": L.blend(fr, window(T, a, b, 0.2, 0.18))
                elif kind == "card": L.blend(fr, window(T, a, b, 0.4, 0.35), dy=(1 - ease((T - a) / 0.45)) * 24)
                elif kind == "full": L.blend(fr, window(T, a, b, 0.35, 0.4))
                else: L.blend(fr, window(T, a, b, 0.3, 0.3))
            if T > TOTAL - 0.6: fr = (fr.astype(np.float32) * max(0, (TOTAL - T) / 0.6)).astype(np.uint8)
            if T < 0.4: fr = (fr.astype(np.float32) * (T / 0.4)).astype(np.uint8)
            enc.stdin.write(fr.tobytes()); n += 1
            if n % 600 == 0: print("frame", n, flush=True)
    enc.stdin.close(); enc.wait()
    print("TOTAL", TOTAL)
    return TOTAL

if __name__ == "__main__":
    E = importlib.import_module(sys.argv[1]); base = sys.argv[2]
    T = build(E, base)
    subprocess.run(["python3", "/home/claude/media-repo/tools/motion/sfx.py", f"{base}_sfx.json", f"{base}_sfx.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{base}_v.mp4", "-i", f"{base}_voice.wav", "-i", f"{base}_sfx.wav",
                    "-filter_complex", "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=8[v];"
                    "[2:a]aresample=48000,volume=0.22[s];[v][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    f"{base}.mp4"], check=True)
    print("DONE", base)
