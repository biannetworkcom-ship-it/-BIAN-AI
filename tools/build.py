"""BIAN carousel renderer (Pillow + Raqm), ported from Base44 tools/media/build.py.
Usage: python3 tools/build.py POST_ID   (reads posts/POST_ID.json, writes media/POST_ID/<n>.jpg, 1080x1920)
Slide 1 (the cover) is rendered from tools/motion/template.html (same frame the Reel opens on); NO_HTML_COVER=1 disables.
"""
import json, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features
from fontTools.ttLib import TTFont
if not features.check("raqm"):
    sys.exit("ERROR: Pillow Raqm layout unavailable; Arabic would render broken.")

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
W, H, M = 1080, 1920, 96
NAVY, GOLD, CREAM, MUTED, SOFT = (7, 36, 58), (41, 171, 226), (246, 250, 252), (150, 182, 204), (212, 227, 237)
LOGO = Image.open(os.path.join(TOOLS, "logo.png")).convert("RGBA")

def logo(w):
    return LOGO.resize((w, round(LOGO.height * w / LOGO.width)), Image.LANCZOS)

FD = os.path.join(TOOLS, "fonts")  # pre-converted Cairo TTFs (arabic/latin 400/600/800)
AR_CMAP = set(TTFont(f"{FD}/arabic-800.ttf").getBestCmap())
_fc = {}

class F:
    def __init__(self, w, size):
        self.size = size
        self.ar = ImageFont.truetype(f"{FD}/arabic-{w}.ttf", size, layout_engine=ImageFont.Layout.RAQM)
        self.lat = ImageFont.truetype(f"{FD}/latin-{w}.ttf", size, layout_engine=ImageFont.Layout.RAQM)

def font(w, size):
    k = (w, size)
    if k not in _fc: _fc[k] = F(w, size)
    return _fc[k]

def runs(text):
    cls = []
    for ch in text:
        if ch == " ": cls.append(None)
        elif ch in "|·": cls.append("N")
        elif ch.isascii(): cls.append("L")
        elif ord(ch) in AR_CMAP: cls.append("A")
        else: cls.append("N")
    for i, c in enumerate(cls):
        if c is None:
            prev = next((x for x in reversed(cls[:i]) if x is not None), None)
            nxt = next((x for x in cls[i+1:] if x is not None), None)
            cls[i] = prev if prev == nxt and prev in ("A", "L") else "N"
    out = []
    for ch, c in zip(text, cls):
        if out and out[-1][0] == c: out[-1][1] += ch
        else: out.append([c, ch])
    return [(c == "A", t) for c, t in reversed(out)]

def seg_len(f, ar, t):
    return f.ar.getlength(t, direction="rtl") if ar else f.lat.getlength(t, direction="ltr")

def width(d, text, f):
    return sum(seg_len(f, ar, t) for ar, t in runs(text))

def wrap(d, text, f, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            nxt = (cur + " " + word).strip()
            if cur and width(d, nxt, f) > maxw:
                lines.append(cur); cur = word
            else:
                cur = nxt
        if cur: lines.append(cur)
    return lines

def draw_at(d, x, y, text, f, fill):
    for ar, t in runs(text):
        if ar: d.text((x, y), t, font=f.ar, fill=fill, direction="rtl")
        else: d.text((x, y), t, font=f.lat, fill=fill, direction="ltr")
        x += seg_len(f, ar, t)

def draw_rtl(d, x_right, y, text, f, fill):
    draw_at(d, x_right - width(d, text, f), y, text.strip(), f, fill)

def background():
    img = Image.new("RGB", (W, H), NAVY)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((560, -380, 1500, 520), fill=(10, 62, 92))
    g.ellipse((-520, 1300, 520, 2300), fill=(8, 52, 80))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = ImageChops.add(img, glow)
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 90): d.line([(x, 0), (x, H)], fill=(255, 255, 255, 9))
    for y in range(0, H, 90): d.line([(0, y), (W, y)], fill=(255, 255, 255, 9))
    return img

def render_slide(s, i, n):
    img = background(); d = ImageDraw.Draw(img, "RGBA")
    R, L = W - M, M
    lg = logo(150); img.paste(lg, (R - lg.width, 70), lg)
    draw_at(d, L, 108, f"{i+1} / {n}", font(600, 36), MUTED)
    draw_rtl(d, R, H - 200, "بيان للاستشارات وحلول الأعمال", font(600, 38), MUTED)
    tail = "اسحب للمزيد" if i < n - 1 else "بيان بالعمل"
    draw_at(d, L, H - 200, tail, font(600, 38), MUTED)

    kind = s.get("kind", "content")
    tf = font(800, 108 if kind == "hook" else 92)
    blocks = []
    if kind == "cta":
        big = logo(300)
        blocks.append((big.height + 50, lambda y, big=big: img.paste(big, (R - big.width, y), big)))
    if s.get("kicker"):
        kf = font(600, 40)
        def k(y, t=s["kicker"]):
            d.rounded_rectangle((R - 70, y + 30, R, y + 36), 3, fill=GOLD)
            draw_rtl(d, R - 92, y, t, kf, GOLD)
        blocks.append((96, k))
    tl = wrap(d, s["title"], tf, W - 2 * M)
    lh = int(tf.size * 1.42)
    def tdraw(y, tl=tl):
        for j, line in enumerate(tl): draw_rtl(d, R, y + j * lh, line, tf, CREAM)
    blocks.append((lh * len(tl) + 30, tdraw))
    if kind == "content":
        bf = font(600, 50); blh = int(50 * 1.5)
        for item in s.get("body", []):
            il = wrap(d, item, bf, W - 2 * M - 80)
            h = blh * len(il) + 56
            def bdraw(y, il=il, h=h):
                d.rounded_rectangle((L, y, R, y + h), 18, fill=(255, 255, 255, 16))
                d.rectangle((R - 8, y, R, y + h), fill=GOLD)
                for j, line in enumerate(il): draw_rtl(d, R - 40, y + 22 + j * blh, line, bf, CREAM)
            blocks.append((h + 26, bdraw))
    else:
        sf = font(400, 50); slh = int(50 * 1.6)
        for para in s.get("body", []):
            sl = wrap(d, para, sf, W - 2 * M)
            def sdraw(y, sl=sl):
                for j, line in enumerate(sl): draw_rtl(d, R, y + 20 + j * slh, line, sf, SOFT)
            blocks.append((slh * len(sl) + 40, sdraw))
    if kind == "cta":
        btn = s.get("button", "تواصل معنا"); bfnt = font(800, 56)
        def cta(y):
            bw = width(d, btn, bfnt) + 128
            d.rounded_rectangle((R - bw, y + 40, R, y + 160), 60, fill=GOLD)
            draw_rtl(d, R - 64, y + 58, btn, bfnt, NAVY)
            draw_rtl(d, R, y + 210, s.get("site", "bianbusiness.com"), font(800, 60), GOLD)
        blocks.append((320, cta))
    total = sum(h for h, _ in blocks)
    y = max(260, (H - total) // 2 - 40)
    for h, fn in blocks:
        fn(y); y += h
    return img

def html_cover(pid, out):
    """Slide 1 / cover = the Reel's hook frame (white + red headline, proof visual, gold takeaway).
    Falls back to the Pillow slide if Chromium/Playwright is unavailable."""
    import subprocess, tempfile, shutil
    work = tempfile.mkdtemp(prefix="bian_cover_")
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        env = dict(os.environ, NODE_PATH=root)
        tmp = os.path.join(work, "cover.jpg")
        r = subprocess.run(["node", os.path.join(TOOLS, "motion", "render.cjs"), os.path.join(REPO, "posts", f"{pid}.json"),
                            work, "cover", tmp], capture_output=True, text=True, env=env, timeout=180)
        if r.returncode == 0 and os.path.exists(tmp):
            Image.open(tmp).convert("RGB").save(out, quality=88, optimize=True, progressive=True)
            print("cover: html hook frame")
        else:
            print("cover: html render failed, kept Pillow slide:", (r.stderr or "")[-300:])
    except Exception as e:
        print("cover: html render unavailable, kept Pillow slide:", e)
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    for pid in sys.argv[1:]:
        spec = json.load(open(os.path.join(REPO, "posts", f"{pid}.json"), encoding="utf-8"))
        od = os.path.join(REPO, "media", pid); os.makedirs(od, exist_ok=True)
        n = len(spec["slides"])
        for i, s in enumerate(spec["slides"]):
            render_slide(s, i, n).save(f"{od}/{i+1}.jpg", quality=86, optimize=True, progressive=True)
        if spec["slides"][0].get("kind") == "hook" and os.environ.get("NO_HTML_COVER") != "1":
            html_cover(pid, f"{od}/1.jpg")
        print("rendered", pid, n)

if __name__ == "__main__":
    main()
