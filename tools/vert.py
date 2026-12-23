"""Vertical 1080x1920 clips from the approved EP03 v2. Usage: python3 vert.py CLIP_ID"""
import sys, os, json, subprocess
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw
CID = sys.argv[1]
os.chdir("/home/claude/sky"); exec(open("sky.py").read().split("# ------------------------------------------------------------------ build")[0]); os.chdir("/home/claude/sky2")
W, H, FPS = 1080, 1920, 30
SRCV = "v2.mp4"
CROP = {"cam": (540, 180, 820, 720), "bmap": (860, 180, 820, 720), "bleft": (40, 180, 900, 720),
        "scr": (380, 40, 1160, 1000), "word": (380, 40, 1160, 1000),
        "slides": (300, 0, 1320, 1080), "map": (0, 40, 1920, 960), "mappan": None}
CLIPS = {
 "A": dict(l1="خليت الذكاء الاصطناعي", l2="يخطط لمشروع في السودان!",
           pieces=[(12.0, 23.1, "cam"), (23.1, 41.3, "bmap"), (41.3, 51.5, "bleft"), (57.3, 82.6, "cam")],
           caps=[(12.0, 15.7, "السؤال: هل يمكننا خلال دقائق، وباستخدام الذكاء الاصطناعي"),
                 (15.7, 23.0, "أن نضع تصوّراً لمشروع تنموي يغيّر حياة عشرات الآلاف في السودان؟"),
                 (23.2, 35.1, "نفّذت منظمة Practical Action تجربة بسيطة في قرقر بولاية كسلا، وأثرها التنموي كبير"),
                 (35.1, 41.3, "سدٌّ ترابي لحصاد مياه السيول وتغذية المياه الجوفية"),
                 (41.3, 51.5, "أثرٌ كبير في الزراعة وفي حياة سكان القرى"),
                 (57.3, 63.9, "ماذا لو كررنا التجربة في عشرة مواقع أخرى؟"),
                 (63.9, 76.7, "وهل يساعدنا الذكاء الاصطناعي خلال دقائق في تحديد المواقع وإعداد تصوّر وموازنة تقديرية؟"),
                 (76.7, 82.6, "أنا أسعد رجب، ولنجرّب اليوم مع سكاي دايف")]),
 "B": dict(l1="إديته أوامر بصوتي بس", l2="وحدد لي المواقع على الخريطة!",
           pieces=[(281.0, 328.9, "scr")],
           caps=[(282.0, 285.6, "بدأتُ معه: أعطيته الأمر وهو يستمع"),
                 (285.6, 297.9, "رسم دائرة نصف قطرها 25 كيلومتراً حول سد قرقر"),
                 (297.9, 313.1, "ثم طلبتُ منه تحديد خمسة مواقع حول السد"),
                 (314.8, 327.6, "يرى المواقع ويحدّد مواقع أولية تُبنى عليها الدراسات التفصيلية")]),
 "C": dict(l1="مذكرة مشروع كاملة", l2="كتبها في دقائق!",
           pieces=[(329.4, 368.0, "word"), (406.95, 424.3, "slides")],
           caps=[(333.2, 337.6, "وها هو يكتب مذكرة المفهوم على النموذج"),
                 (339.6, 347.3, "ميزته السرعة: لو تكتب بيدك ما تقدر تجاريه"),
                 (347.9, 360.3, "كتب بسرعة عالية، ووضع الموازنة بالدولار والفئات المستهدفة والمنهجية"),
                 (360.9, 368.0, "يوفّر عليك كمية كبيرة من الجهد والوقت"),
                 (407.0, 413.0, "ثم حسّنتها، وهذه النسخة النهائية"),
                 (413.0, 424.3, "وسأشارك النسخة الكاملة في التعليقات لمن يريد التفاصيل")]),
 "D": dict(l1="طلبت منه يشكر صنّاع الفرق", l2="فرسم قلب وعلم السودان!",
           pieces=[(424.4, 467.4, "mappan")],
           caps=[(424.5, 430.3, "طلبتُ منه أن يكتب رسائل شكر"),
                 (430.4, 436.4, "ورسم قلباً كبيراً على الخريطة"),
                 (436.5, 444.2, "شكراً لـ OpenAI على إتاحة التجربة، ولسام ألتمان وداريو أمودي"),
                 (444.3, 451.4, "وشكراً للدكتور عادل الخضر ولأهالي منطقة قرقر"),
                 (451.5, 458.2, "ورسم علم السودان: من أجل سودان أفضل"),
                 (458.4, 462.4, "وشكراً للمهندس جمال قاسم"),
                 (463.4, 467.3, "هذا كل ما قام به سكاي دايف")]),
 "E": dict(l1="رسالتي للشباب السوداني", l2="الفرصة قدامكم!",
           pieces=[(467.5, 491.3, "cam")],
           caps=[(467.55, 477.45, "التكنولوجيا تفتح لنا اليوم فرصاً لم تكن متاحة من قبل"),
                 (477.65, 482.65, "وعلينا أن نحسن استخدامها لخدمة بلدنا ومجتمعاتنا"),
                 (482.65, 491.25, "شكراً لـ OpenAI على إتاحة التجربة، وأوصي كل الشباب بتجربتها")]),
}
C = CLIPS[CID]; END = 2.6

def fit(text, color, start=118, maxw=980):
    s = start
    while s > 70:
        im = text_img(text, s, 800, color)
        if im.width <= maxw: return im
        s -= 4
    return text_img(text, 70, 800, color, maxw=maxw)

bg = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(bg, "RGBA")
for x in range(0, W, 84): d.line([(x, 0), (x, H)], fill=(127, 211, 245, 8))
for y in range(0, H, 84): d.line([(0, y), (W, y)], fill=(127, 211, 245, 8))
top = Image.new("RGBA", (W, 700), (0, 0, 0, 0))
lg = logo(120); top.paste(lg, (W - 50 - lg.width, 56), lg)
p = pill("BIAN | أدوات العمل · الحلقة 03", 28); top.paste(p, (50, 76), p)
h1 = fit(C["l1"], (247, 197, 72)); h2 = fit(C["l2"], CREAM)
top.paste(h1, ((W - h1.width) // 2, 200), h1); y2 = 200 + h1.height - 22; top.paste(h2, ((W - h2.width) // 2, y2), h2)
bg.paste(top, (0, 0), top); BGV = cv2.cvtColor(np.array(bg), cv2.COLOR_RGB2BGR)
PY0 = y2 + h2.height + 10
cta = Image.new("RGBA", (W, 110), (0, 0, 0, 0))
c1 = text_img("الحلقة كاملة على", 42, 800, CREAM); c2 = text_img("قناة بيان في يوتيوب", 42, 800, GOLD)
x = (W - c1.width - c2.width - 14) // 2; cta.paste(c2, (x, 20), c2); cta.paste(c1, (x + c2.width + 14, 20), c1)
CTA = Layer(cta, 0, 1720)
def endc():
    im = Image.new("RGBA", (W, H), (5, 26, 43, 240))
    lg = logo(300); im.paste(lg, ((W - lg.width) // 2, 540), lg)
    for txt, sz, col, y in [("شاهد الحلقة كاملة", 74, CREAM, 880), ("على قناة بيان في يوتيوب", 62, GOLD, 985), ("تابع @biansolutions", 46, ICE, 1115)]:
        t = text_img(txt, sz, 800, col); im.paste(t, ((W - t.width) // 2, y), t)
    return Layer(im, 0, 0)
ENDL = endc()

# timeline
segs = []; t = 0.0
for a, b, kind in C["pieces"]:
    n = int(round((b - a) * FPS)); segs.append((t, a, n, kind)); t += n / FPS
DUR = t; TOT = DUR + END
def v2loc(s):
    for (t0, a, n, k) in segs:
        if a - 0.05 <= s <= a + n / FPS + 0.05: return t0 + s - a
    return None
CAPS = []
maxpan = 0
def crop_of(k, s):
    if k == "mappan":
        q = min(1, max(0, (s - 448.5) / 4.5)); q = q * q * (3 - 2 * q)
        return (int(700 - 700 * q), 40, 1220, 960)
    return CROP[k]
for (t0, a, n, k) in segs:
    cx, cy, cw, ch = crop_of(k, a); pw = 1040; ph = int(pw * ch / cw); maxpan = max(maxpan, ph)
CAPY = min(PY0 + maxpan + 40, 1500)
for a, b, txt in C["caps"]:
    la, lb = v2loc(a), v2loc(b)
    if la is None or lb is None: continue
    im = wrap_img(txt, 52, 800, CREAM, 960, GOLD)
    box = rrect(im.width + 50, im.height + 26, 24, (5, 20, 34, 215)); box.paste(im, (25, 13), im)
    CAPS.append((la, lb, Layer(box, (W - box.width) // 2, CAPY)))

# audio
au, sr = sf.read(SRCV.replace(".mp4", "_a.wav"), dtype="float32") if os.path.exists("v2_a.wav") else (None, None)
pcs = []
for (t0, a, n, k) in segs:
    x = au[int(a * sr):int(a * sr) + int(round(n / FPS * sr))].copy(); f = min(960, len(x) // 4)
    x[:f] *= np.linspace(0, 1, f)[:, None] if x.ndim > 1 else np.linspace(0, 1, f); x[-f:] *= (np.linspace(1, 0, f)[:, None] if x.ndim > 1 else np.linspace(1, 0, f))
    pcs.append(x)
x = np.concatenate(pcs); tail = np.zeros((int(END * sr),) + x.shape[1:], np.float32)
sf.write(f"vc_{CID}_a.wav", np.concatenate([x, tail]), sr)

# render
cap = Src(SRCV)
out = f"vc_{CID}_v.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
last = None
for i in range(int(round(TOT * FPS))):
    T = i / FPS; fr = BGV.copy()
    if T < DUR:
        for (t0, a, n, k) in segs:
            if t0 <= T < t0 + n / FPS: break
        f = cap.at(a + T - t0)
        cx, cy, cw, ch = crop_of(k, a + T - t0); pw = 1040; ph = int(pw * ch / cw)
        panel = cv2.resize(f[cy:cy + ch, cx:cx + cw], (pw, ph), interpolation=cv2.INTER_AREA)
        y0 = PY0 + (maxpan - ph) // 2
        fr[y0:y0 + ph, 20:20 + pw] = panel
        cv2.rectangle(fr, (18, y0 - 2), (21 + pw, y0 + ph + 1), (226, 171, 41), 3)
        last = fr.copy()
    else:
        fr = last.copy()
    for la, lb, L in CAPS:
        if la <= T <= lb: L.blend(fr, window(T, la, lb, 0.2, 0.18))
    if T < DUR: CTA.blend(fr, 0.85 + 0.15 * np.sin(T * 3))
    if T >= DUR - 0.2: ENDL.blend(fr, ease((T - DUR + 0.2) / 0.5))
    if T > TOT - 0.35: fr = (fr.astype(np.float32) * max(0, (TOT - T) / 0.35)).astype(np.uint8)
    enc.stdin.write(fr.tobytes())
    if abs(T - 1.5) < 0.5 / FPS: cv2.imwrite(f"vc_{CID}_cover.jpg", fr, [cv2.IMWRITE_JPEG_QUALITY, 92])
enc.stdin.close(); enc.wait()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-i", f"vc_{CID}_a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", f"BIAN_EP03_clip_{CID}.mp4"], check=True)
print("DONE", CID, round(TOT, 1))
