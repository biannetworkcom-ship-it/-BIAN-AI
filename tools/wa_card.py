"""BIAN WhatsApp-channel infographic (1080x1350).
Usage: python3 tools/wa_card.py wa/DATE.json media/wa/DATE.jpg
Spec: {"kicker": "...", "title": "...", "number": {"value": "3", "label": "...", "tone": "red|gold|green"},
       "points": ["...", "...", "..."], "tip": "...", "note": "مثال افتراضي" (optional)}"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFilter, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import font, width, runs, seg_len, logo

W, H = 1080, 1350
NAVY = (7, 36, 58); SKY = (41, 171, 226); ICE = (127, 211, 245); CREAM = (246, 250, 252)
MUTED = (169, 196, 214); GOLD = (255, 200, 87); GREEN = (79, 209, 165); RED = (255, 107, 107)
TONE = {"red": RED, "gold": GOLD, "green": GREEN}

def text_img(text, size, weight=800, color=CREAM, num_color=None):
    f = font(weight, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w = int(width(d0, text, f)) + 8; h = int(size * 2.05)          # tall enough for final-yeh dots
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for ar, t in runs(text):
        col = num_color if (num_color and not ar and any(c.isdigit() for c in t)) else color
        d.text((x, int(size * 0.18)), t, font=(f.ar if ar else f.lat), fill=col, direction=("rtl" if ar else "ltr"))
        x += seg_len(f, ar, t)
    return im

def wrap_img(text, size, weight, color, maxw, num_color=None):
    words = text.split(); lines, cur = [], []
    for wd in words:
        if cur and text_img(" ".join(cur + [wd]), size, weight).width > maxw: lines.append(" ".join(cur)); cur = [wd]
        else: cur.append(wd)
    if cur: lines.append(" ".join(cur))
    ims = [text_img(l, size, weight, color, num_color) for l in lines]
    step = int(size * 1.45); hh = step * (len(ims) - 1) + ims[-1].height
    out = Image.new("RGBA", (max(i.width for i in ims), hh), (0, 0, 0, 0))
    for k, i in enumerate(ims): out.alpha_composite(i, (out.width - i.width, k * step))   # right-aligned
    return out

def rrect(w, h, r, fill, outline=None, ow=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=ow)
    return im

def render(spec, out):
    bg = Image.new("RGB", (W, H), (5, 26, 43))
    g = Image.new("RGB", (W, H)); ImageDraw.Draw(g).ellipse((-200, 200, 900, 1300), fill=(18, 80, 120))
    bg = ImageChops.add(bg, g.filter(ImageFilter.GaussianBlur(160))).convert("RGBA")
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(grid)
    for x in range(0, W, 54): d.line([(x, 0), (x, H)], fill=(127, 211, 245, 14))
    for y in range(0, H, 54): d.line([(0, y), (W, y)], fill=(127, 211, 245, 14))
    bg.alpha_composite(grid)
    R = W - 60
    lg = logo(110); bg.alpha_composite(lg, (60, 48))
    k = text_img(spec.get("kicker", "بيان"), 30, 800, NAVY)
    pill = rrect(k.width + 44, k.height + 4, 30, SKY + (255,)); pill.alpha_composite(k, (22, 2))
    bg.alpha_composite(pill, (R - pill.width, 70))
    t = wrap_img(spec["title"], 60, 800, CREAM, 960, GOLD); y = 165
    bg.alpha_composite(t, (R - t.width, y)); y += t.height + 26
    num = spec.get("number")
    if num:
        card = rrect(960, 210, 34, (5, 18, 32, 200), (233, 196, 106, 110), 2)
        n = text_img(str(num["value"]), 120, 800, TONE.get(num.get("tone", "red"), RED))
        lb = wrap_img(num.get("label", ""), 38, 800, CREAM, 560)
        card.alpha_composite(n, (40, (210 - n.height) // 2 + 6))
        card.alpha_composite(lb, (960 - 40 - lb.width, (210 - lb.height) // 2))
        bg.alpha_composite(card, (60, y)); y += 210 + 26
    for i, p in enumerate(spec.get("points", [])[:3]):
        row = rrect(960, 106, 26, (255, 255, 255, 16), (41, 171, 226, 90), 2)
        dot = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); ImageDraw.Draw(dot).ellipse((0, 0, 63, 63), fill=GOLD + (255,))
        dn = text_img(str(i + 1), 36, 800, NAVY); dot.alpha_composite(dn, ((64 - dn.width) // 2, (64 - dn.height) // 2 + 2))
        row.alpha_composite(dot, (960 - 28 - 64, 21))
        pt = wrap_img(p, 34, 800, CREAM, 820)
        row.alpha_composite(pt, (960 - 28 - 64 - 24 - pt.width, (106 - pt.height) // 2 + 4))
        bg.alpha_composite(row, (60, y)); y += 106 + 14
    if spec.get("tip"):
        y += 10
        tip = wrap_img("نصيحة بيان: " + spec["tip"], 34, 800, GOLD, 960)
        bg.alpha_composite(tip, (R - tip.width, y)); y += tip.height
    if spec.get("note"):
        nt = text_img(spec["note"], 28, 800, MUTED); bg.alpha_composite(nt, (R - nt.width, y + 6))
    d = ImageDraw.Draw(bg, "RGBA"); d.rectangle((0, H - 96, W, H), fill=(7, 36, 58, 255)); d.line((0, H - 96, W, H - 96), fill=SKY, width=3)
    ft = text_img("bianbusiness.com · بيان للاستشارات وحلول الأعمال", 30, 800, ICE)
    bg.alpha_composite(ft, ((W - ft.width) // 2, H - 96 + (96 - ft.height) // 2 + 4))
    if y > H - 110: print("WARN overflow", y)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    bg.convert("RGB").save(out, quality=92); print("WA_CARD_DONE", out, y)

if __name__ == "__main__":
    render(json.load(open(sys.argv[1])), sys.argv[2])
