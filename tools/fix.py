"""EP03 revision on the user's own edit (ep.mp4): cuts, privacy blur, moved concept-note slides,
restored commentary, doorbell repair, watermark-free closing, BIAN end card."""
import sys, json, subprocess
import numpy as np, cv2, soundfile as sf
sys.path.insert(0, "/home/claude/sky")
import os; os.chdir("/home/claude/sky")
src_code = open("/home/claude/sky/sky.py").read().split("# ------------------------------------------------------------------ build")[0]
exec(src_code)
os.chdir("/home/claude/sky2")
VID["ep"] = "/home/claude/sky2/ep.mp4"
SR = 48000
EP = sf.read("ep48_fix.wav", dtype="float32")[0]
R = sf.read("r_c0.wav", dtype="float32")[0] * (10 ** (1.0 / 20))
AU = {"ep": EP, "r": R}

SCREEN = [(169.72, 299.75), (313.92, 420.09), (436.09, 526.70)]
DIALOG = [(240.5, 249.2), (261.4, 268.2)]
def privacy(f, t):
    if any(a <= t < b for a, b in DIALOG):                       # Save-As windows: account, OneDrive and folder names
        s = cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 6)
    if any(a <= t < b for a, b in SCREEN):
        f = f.copy()
        top = f[0:60]; f[0:60] = cv2.blur(cv2.blur(top, (75, 75)), (75, 75))          # title bar, tab, URL, labels
        r = f[55:160, 1820:1920]; f[55:160, 1820:1920] = cv2.blur(cv2.blur(r, (61, 61)), (61, 61))  # profile avatar
    return f

def seg(aud, vmap, kind="full", dur=None, caps=(), ov=()):
    return {"aud": aud, "map": vmap, "kind": kind, "dur": dur, "caps": list(caps), "ov": list(ov)}

def lin(a, b): return ("lin", a, b)
CLOSE_CAPS = [(526.0, 535.9, "رسالتي للشباب السوداني وأصحاب المبادرات وصنّاع القرار: التكنولوجيا تفتح لنا اليوم فرصاً لم تكن متاحة من قبل"),
              (536.1, 541.1, "وعلينا أن نحسن استخدامها لخدمة بلدنا ومجتمعاتنا"),
              (541.1, 549.7, "شكراً مجدداً لـ OpenAI على إتاحة التجربة، وأوصي كل الشباب بتجربتها"),
              (549.7, 561.2, "وشكراً للدكتور عادل الخضر الذي شرح لنا هذا المشروع بالتفصيل"),
              (561.2, 569.7, "والشكر لمنظمة Practical Action وأهالي قرقر، ولكل من يسخّر العلم والمعرفة لخدمة الإنسان"),
              (569.7, 577.3, "من أجل سودان أفضل، كانت هذه حلقتنا من بيان، وبيان بالعمل")]
SEGS = [
    seg([("ep", 0.0, 266.75)], "sync"),                                    # up to «وحفظها» (cuts 4:27 to 5:00)
    seg([("ep", 299.80, 362.40)], "sync"),                                 # «في المحاولة الثانية…» card + second attempt
    seg([("ep", 371.85, 410.60)], "sync"),                                 # silence 6:02–6:12 removed
    seg([("r", 285.15, 287.40)], [(0, 410.60), (2.25, 412.85)]),           # restored «والوقت بشكل كبير»
    seg([], [(0, 412.85), (2.4, 420.0), (2.401, 436.10), (7.6, 451.70)], dur=7.6, ov=[("badge", 0.1, 7.5, "تسريع ×3")]),
    seg([("ep", 453.00, 482.00)], "sync"),                                 # «أنا بس حبيت أوضح… ما خلت لنا عذر» over the Word writing
    seg([("r", 287.40, 293.35), ("r", 294.20, 305.70)], [(0, 420.10), (17.4, 436.0)]),   # improved concept note (moved here)
    seg([("ep", 481.95, 525.05)], [(0, 482.33), (43.1, 525.43)]),         # thanks drawn on the map (doorbell removed)
    seg([("ep", 525.95, 577.70)], [(0, 526.75), (0.8, 526.75), (51.75, 577.70)], kind="cam", caps=CLOSE_CAPS),
    seg([], [(0, 577.6)], kind="end", dur=6.0),
]

def build():
    voice = []; t = 0.0; OV = []; cues = []
    for s in SEGS:
        pieces = []; acc = 0.0; mp = []
        for (k, a, b) in s["aud"]:
            x = AU[k][int(a * SR):int(b * SR)].copy(); fd = min(480, len(x) // 4)
            x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
            mp.append((a, b, acc)); acc += b - a; pieces.append(x)
        x = np.concatenate(pieces) if pieces else np.zeros(0, np.float32)
        dur = max(s["dur"] or 0, len(x) / SR)
        n = int(round(dur * FPS)); dur = n / FPS
        buf = np.zeros(int(round(dur * SR)), np.float32); buf[:min(len(x), len(buf))] = x[:len(buf)]
        voice.append(buf); s.update(t0=t, n=n, dur=dur, mp=mp)
        if s["kind"] == "cam":
            for (a, b, txt) in s["caps"]:
                la = a - s["aud"][0][1]; lb = b - s["aud"][0][1]
                OV.append((t + max(0, la), t + lb, caption(txt, 990), "cap"))
            p = pill("الختام"); OV.append((t, t + dur, Layer(p, 60, 62), "static"))
        for o in s["ov"]:
            if o[0] == "badge": OV.append((t + o[1], t + o[2], Layer(pill(o[3], 30, GOLD + (255,), NAVY, None), 60, 60), "card"))
        if s["kind"] == "end": OV.append((t, t + dur, end_card(), "full")); cues.append({"t": t, "k": "whoosh"})
        t += dur
    TOTAL = t
    sf.write("v2_voice.wav", np.concatenate(voice), SR)
    json.dump({"T": TOTAL, "cues": cues}, open("v2_sfx.json", "w"))
    cap = Src(VID["ep"])
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "v2_v.mp4"], stdin=subprocess.PIPE)
    only = [float(x) for x in os.environ.get("STILLS", "").split(",") if x]
    last_cam = None
    for s in SEGS:
        for i in range(s["n"]):
            lt = i / FPS; T = s["t0"] + lt
            if only and not any(abs(T - x) < 0.5 / FPS for x in only): continue
            if s["map"] == "sync":
                st = s["mp"][0][0] + lt
            else:
                st = interp(s["map"], lt)[0]
            if s["kind"] == "full":
                fr = privacy(cap.at(st), st)
            elif s["kind"] == "cam":
                f = cap.at(st); fr = BG.copy()
                z = 1.0 + 0.03 * lt / s["dur"]
                band = crop_resize(f, 960, 540, W / z, 716 / z, W, LB1 - LB0, (0, 182, W, 898))
                fr[LB0:LB1] = band; LBLINES.blend(fr); HDR_C.blend(fr); last_cam = fr.copy()
            else:
                fr = last_cam.copy() if last_cam is not None else BG.copy()
            for (a, b, L, kind) in OV:
                if not (a <= T <= b): continue
                if kind == "cap": L.blend(fr, window(T, a, b, 0.2, 0.18))
                elif kind == "card": L.blend(fr, window(T, a, b, 0.3, 0.3))
                elif kind == "full": L.blend(fr, window(T, a, b, 0.5, 0.01))
                else: L.blend(fr, 1.0)
            if T > TOTAL - 0.6: fr = (fr.astype(np.float32) * max(0, (TOTAL - T) / 0.6)).astype(np.uint8)
            if only: cv2.imwrite(f"st_{T:07.2f}.jpg", cv2.resize(fr, (960, 540))); continue
            enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()
    print("TOTAL", TOTAL, [round(s["t0"], 2) for s in SEGS])
    return TOTAL

if __name__ == "__main__":
    T = build()
    if os.environ.get("STILLS"): sys.exit()
    subprocess.run(["python3", "/home/claude/media-repo/tools/motion/sfx.py", "v2_sfx.json", "v2_sfx.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "v2_v.mp4", "-i", "v2_voice.wav", "-i", "v2_sfx.wav", "-filter_complex",
                    "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-15:TP=-1.5:LRA=9[v];[2:a]aresample=48000,volume=0.2[s];"
                    "[v][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "v2.mp4"], check=True)
    print("DONE")
