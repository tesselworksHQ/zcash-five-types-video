# Renders "The 5 Types of Zcash User" (1920x1080, 30 fps, ~2:22) as a captioned motion-graphics video.
# Usage: python make.py [out.mp4] [--preview SECONDS]   (needs ffmpeg on PATH)
import math, subprocess, sys, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
Y = (244, 183, 40)          # Zcash yellow
WHITE = (240, 242, 246)
GREY = (150, 158, 172)
FD = "C:/Windows/Fonts/"
def F(name, size): return ImageFont.truetype(FD + name, size)
BOLD, SEMI, REG, LIGHT = "segoeuib.ttf", "seguisb.ttf", "segoeui.ttf", "segoeuisl.ttf"

INTRO, TYPE, OUTRO = 8.0, 24.0, 14.0
TYPES = [
    ("The Cypherpunk", "Privacy is a right, not a privilege.", "lock", [
        "Keeps ZEC in shielded addresses, where sender, receiver and amount are encrypted on-chain.",
        "Runs a full node like Zebra to verify every block without trusting anyone.",
        "Treats zero-knowledge proofs (Halo 2, no trusted setup) as everyday tools, not theory."]),
    ("The Builder", "Ships tools that make privacy the default.", "code", [
        "Builds wallets and apps on the open-source Zcash SDKs and Rust libraries.",
        "Uses Unified Addresses and light-wallet servers so phones sync fast without a full node.",
        "Shapes the protocol through ZIPs and community grants."]),
    ("The Merchant", "Gets paid without exposing customers.", "shop", [
        "Accepts ZEC at checkout, online or in person, through Zcash-enabled payment tools.",
        "Shielded payments keep sales volumes and customer histories out of public view.",
        "Shares a viewing key with the accountant: auditable books, private ledger."]),
    ("The Investor", "Holds for the long term, privately.", "vault", [
        "Moves ZEC off exchanges into a self-custody shielded wallet.",
        "Keeps balances out of sight, so holdings never become a public target.",
        "Follows the open roadmap of a coin with a fixed 21 million supply."]),
    ("The Everyday User", "Just wants to pay, like cash.", "phone", [
        "Uses a mobile wallet to pay friends, split bills and tip creators.",
        "Adds an encrypted memo that only the receiver can read.",
        "Gets the privacy of cash with the reach of the internet."]),
]
TOTAL = INTRO + TYPE * len(TYPES) + OUTRO

def ease(x):  # easeOutCubic on [0,1]
    x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def ramp(t, a, d=0.8): return ease((t - a) / d)

# ---------- static layers ----------
def make_bg():
    bw, bh = W + 400, H + 300
    g = np.linspace(0, 1, bh)[:, None]
    base = np.zeros((bh, bw, 3), np.float32)
    base[:] = (np.array([11, 13, 18]) * (1 - g)[..., None] + np.array([22, 27, 38]) * g[..., None]).reshape(bh, 1, 3)
    img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    hexl = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(hexl)
    r = 70; dx = r * math.sqrt(3); dy = r * 1.5
    for row in range(int(bh / dy) + 2):
        for col in range(int(bw / dx) + 2):
            cx = col * dx + (dx / 2 if row % 2 else 0); cy = row * dy
            pts = [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30))) for k in range(7)]
            d.line(pts, fill=(244, 183, 40, 14), width=2)
    img.alpha_composite(hexl)
    glow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse((bw * 0.55, -300, bw * 0.55 + 1100, 800), fill=(244, 183, 40, 26))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    return img
BG = make_bg()

def text_img(s, font, fill, maxw=None, spacing=10):
    lines = [s]
    if maxw:
        lines, cur = [], ""
        for w_ in s.split():
            t = (cur + " " + w_).strip()
            if font.getlength(t) > maxw and cur: lines.append(cur); cur = w_
            else: cur = t
        lines.append(cur)
    asc, desc = font.getmetrics(); lh = asc + desc + spacing
    wmax = int(max(font.getlength(l) for l in lines)) + 4
    im = Image.new("RGBA", (wmax, lh * len(lines)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((0, i * lh), l, font=font, fill=fill)
    return im

def icon(kind, s=420):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = s // 2; lw = 14
    d.ellipse((10, 10, s - 10, s - 10), fill=(244, 183, 40, 22), outline=Y + (255,), width=6)
    if kind == "lock":
        d.rounded_rectangle((c - 95, c - 15, c + 95, c + 115), 22, outline=Y, width=lw)
        d.arc((c - 65, c - 125, c + 65, c + 5), 180, 360, fill=Y, width=lw)
        d.line((c - 65, c - 60, c - 65, c - 15), fill=Y, width=lw); d.line((c + 65, c - 60, c + 65, c - 15), fill=Y, width=lw)
        d.ellipse((c - 18, c + 20, c + 18, c + 56), fill=Y); d.rectangle((c - 7, c + 50, c + 7, c + 85), fill=Y)
    elif kind == "code":
        f = F(BOLD, 150); t = "</>"; tw = f.getlength(t)
        d.text((c - tw / 2, c - 105), t, font=f, fill=Y)
    elif kind == "shop":
        d.rectangle((c - 120, c - 20, c + 120, c + 120), outline=Y, width=lw)
        d.rectangle((c - 135, c - 105, c + 135, c - 50), fill=Y)
        for k in range(6):
            x0 = c - 135 + k * 45
            d.pieslice((x0, c - 75, x0 + 45, c - 30), 0, 180, fill=Y)
        d.rectangle((c - 30, c + 30, c + 30, c + 120), outline=Y, width=lw - 4)
        d.rectangle((c + 55, c + 20, c + 100, c + 65), outline=Y, width=lw - 6)
    elif kind == "vault":
        pts = [(c, c - 135), (c + 115, c - 90), (c + 100, c + 40), (c, c + 135), (c - 100, c + 40), (c - 115, c - 90), (c, c - 135)]
        d.line(pts, fill=Y, width=lw, joint="curve")
        for k, h in enumerate((45, 80, 120)):
            x = c - 62 + k * 45; d.rectangle((x, c + 60 - h, x + 30, c + 60), fill=Y)
    elif kind == "phone":
        d.rounded_rectangle((c - 80, c - 135, c + 80, c + 135), 28, outline=Y, width=lw)
        d.line((c - 22, c - 108, c + 22, c - 108), fill=Y, width=8)
        d.rounded_rectangle((c - 55, c - 60, c + 55, c + 5), 16, fill=Y)
        d.polygon([(c - 30, c + 5), (c - 10, c + 5), (c - 38, c + 30)], fill=Y)
        f = F(BOLD, 38); t = "ZEC"; d.text((c - f.getlength(t) / 2, c - 53), t, font=f, fill=(20, 22, 28))
        d.ellipse((c - 14, c + 95, c + 14, c + 123), outline=Y, width=6)
    return im

def fade(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def put(frame, im, x, y, a=1.0):
    if a <= 0.001: return
    frame.alpha_composite(fade(im, a), (int(x), int(y)))

# pre-render text
T_INTRO1 = text_img("THE 5 TYPES OF", F(SEMI, 64), GREY)
T_INTRO2 = text_img("Zcash User", F(BOLD, 190), WHITE)
T_INTRO3 = text_img("Who uses Zcash, and how.", F(LIGHT, 56), Y)
T_OUT = [text_img("Five different users.", F(BOLD, 96), WHITE), text_img("Five different motivations.", F(BOLD, 96), WHITE),
         text_img("One network that respects their privacy.", F(SEMI, 74), Y)]
T_URL = text_img("Learn more at zechub.wiki", F(REG, 40), GREY)
T_BRAND = text_img("ZecHub  ·  Zcash education", F(REG, 30), GREY)
SC = []
for i, (title, tag, ic, bullets) in enumerate(TYPES):
    SC.append(dict(num=text_img(f"0{i+1}", F(BOLD, 140), Y), title=text_img(title, F(BOLD, 104), WHITE),
                   tag=text_img(tag, F("segoeuiz.ttf", 50), GREY), icon=icon(ic),
                   bullets=[text_img(b, F(REG, 46), WHITE, maxw=1060) for b in bullets]))
BAR = Image.new("RGBA", (10, 120), Y + (255,))

def background(t):
    ox = 200 + 160 * math.sin(t / 23); oy = 150 + 110 * math.cos(t / 31)
    return BG.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))

def dots(frame, active, a):
    d = ImageDraw.Draw(frame)
    for k in range(5):
        x = W / 2 - 100 + k * 50; on = k == active
        col = Y + (int(255 * a),) if on else (90, 96, 110, int(255 * a))
        r = 11 if on else 7
        d.ellipse((x - r, 1010 - r, x + r, 1010 + r), fill=col)

def render(t):
    fr = background(t)
    if t < INTRO:
        lt = t; out = 1 - ramp(lt, INTRO - 0.9, 0.9)
        put(fr, T_INTRO1, (W - T_INTRO1.width) / 2, 330 - 40 * (1 - ramp(lt, 0.3)), ramp(lt, 0.3) * out)
        put(fr, T_INTRO2, (W - T_INTRO2.width) / 2, 420 + 60 * (1 - ramp(lt, 0.8, 1.0)), ramp(lt, 0.8, 1.0) * out)
        put(fr, T_INTRO3, (W - T_INTRO3.width) / 2, 690, ramp(lt, 2.2, 1.0) * out)
        w = int(560 * ramp(lt, 1.6, 1.2))
        if w > 0:
            ImageDraw.Draw(fr).rectangle((W / 2 - w / 2, 665, W / 2 + w / 2, 671), fill=Y + (int(255 * out),))
    elif t < INTRO + TYPE * 5:
        i = int((t - INTRO) // TYPE); lt = t - INTRO - i * TYPE; s = SC[i]
        out = 1 - ramp(lt, TYPE - 1.0, 0.9)
        a0 = ramp(lt, 0.0, 0.9) * out
        put(fr, s["icon"], 150 - 80 * (1 - ramp(lt, 0.1, 1.0)), 360, ramp(lt, 0.1, 1.0) * out)
        put(fr, s["num"], 150, 120, a0)
        put(fr, s["title"], 360 + 60 * (1 - ramp(lt, 0.3)), 125, ramp(lt, 0.3) * out)
        put(fr, s["tag"], 366, 262, ramp(lt, 0.9) * out)
        for k, b in enumerate(s["bullets"]):
            st = 2.5 + k * 5.5; a = ramp(lt, st, 0.7) * out
            y = 390 + k * 190
            put(fr, BAR, 690, y + 4, a)
            put(fr, b, 730 + 40 * (1 - ramp(lt, st, 0.7)), y, a)
        dots(fr, i, a0); put(fr, T_BRAND, 150, 990, a0)
    else:
        lt = t - INTRO - TYPE * 5
        for k, im in enumerate(T_OUT):
            st = 0.4 + k * 2.6 if k < 2 else 6.0
            put(fr, im, (W - im.width) / 2, 300 + k * 140 + (20 if k == 2 else 0) + 30 * (1 - ramp(lt, st)), ramp(lt, st, 1.0))
        put(fr, T_URL, (W - T_URL.width) / 2, 800, ramp(lt, 9.0))
        blk = ramp(lt, OUTRO - 1.2, 1.2)
        if blk > 0: fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * blk))))
    return fr.convert("RGB")

def audio(path, dur, sr=44100):
    t = np.arange(int(dur * sr)) / sr
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    sig = np.zeros_like(t); seg = 8.0
    for n, ch in enumerate(chords * int(dur / (seg * 4) + 2)):
        s0 = n * seg
        if s0 > dur: break
        env = np.clip(np.minimum((t - s0) / 2.5, (s0 + seg + 2.5 - t) / 2.5), 0, 1) * ((t > s0 - 0.01) & (t < s0 + seg + 2.5))
        for f in ch:
            sig += env * (np.sin(2 * np.pi * f / 2 * t) * 0.5 + np.sin(2 * np.pi * f * t) * 0.25 + np.sin(2 * np.pi * f * 2.003 * t) * 0.05)
    sig *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t)
    fade_ = np.clip(np.minimum(t / 3.0, (dur - t) / 4.0), 0, 1)
    sig = sig * fade_ / np.max(np.abs(sig)) * 0.18
    pcm = (np.stack([sig, sig], 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "five-types-of-zcash-user.mp4"
    if "--still" in sys.argv:
        for ts in sys.argv[sys.argv.index("--still") + 1].split(","):
            render(float(ts)).save(f"still_{ts}.png")
        sys.exit()
    dur = TOTAL
    if "--preview" in sys.argv: dur = float(sys.argv[sys.argv.index("--preview") + 1])
    audio("pad.wav", dur)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", "pad.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(int(dur * FPS)):
        p.stdin.write(render(n / FPS).tobytes())
    p.stdin.close(); p.wait(); os.remove("pad.wav")
    print("wrote", out, f"{dur:.1f}s")
