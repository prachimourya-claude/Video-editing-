"""Render The Cookie Store - Video 1 (Day 1 origin story) as a silent 9:16 short,
timed to the creator's voiceover.

usage: COOKIE_FONTS=<dir> COOKIE_LOGO=<logo.png> python3 cookie01_render.py <uploads_dir> <work_dir> <out.mp4>

Scene cues are seconds in the voiceover (WA0015), measured with word timestamps.
"""
import glob, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
from cookie_style import *

UP, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FPS = 30
TOTAL = 62.5
os.makedirs(WORK, exist_ok=True)


def src(tag):
    return glob.glob(os.path.join(UP, f"*{tag}.mp4"))[0]


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_back(x):
    x = clamp(x)
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ------------------------------------------------------------------ sprites
class Sprite:
    def __init__(self, im, x, y):
        self.im, self.x, self.y = im, x, y
        self.cx, self.cy = x + im.width / 2, y + im.height / 2


def sprite(fn):
    """Draw with the 2x helpers on a transparent canvas, crop, downscale to 1x."""
    im = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    fn(im)
    bb = im.getbbox()
    bb = (bb[0] // K * K, bb[1] // K * K, -(-bb[2] // K) * K, -(-bb[3] // K) * K)
    im = im.crop(bb)
    im = im.resize((im.width // K, im.height // K), Image.LANCZOS)
    return Sprite(im, bb[0] // K, bb[1] // K)


def put(frame, sp, scale=1.0, alpha=1.0, dx=0, dy=0, rot=0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    im = sp.im
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if abs(scale - 1) > 0.003:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    frame.paste(im, (int(sp.cx + dx - im.width / 2), int(sp.cy + dy - im.height / 2)), im)


def pop(frame, sp, t, t0, dur=0.4, **kw):
    p = (t - t0) / dur
    if p <= 0:
        return
    put(frame, sp, scale=0.55 + 0.45 * ease_back(p), alpha=clamp(p * 2.5), **kw)


def rise(frame, sp, t, t0, dur=0.45, dist=80, **kw):
    p = (t - t0) / dur
    if p <= 0:
        return
    put(frame, sp, alpha=clamp(p * 2), dy=dist * (1 - ease_out(p)) + kw.pop("dy", 0), **kw)


def wipe(frame, sp, t, t0, dur):
    """Left-to-right reveal (handwriting feel)."""
    p = clamp((t - t0) / dur)
    if p <= 0:
        return
    w = int(sp.im.width * ease_out(p))
    if w < 2:
        return
    part = sp.im.crop((0, 0, w, sp.im.height))
    frame.paste(part, (sp.x, sp.y), part)


# ------------------------------------------------------------------ footage
def clip_frames(name, path, ss, src_len, dur, crop, size):
    """Retime src[ss, ss+src_len] to dur seconds, crop + scale, cache as JPGs."""
    d = os.path.join(WORK, name)
    n = int(round(dur * FPS))
    if len(glob.glob(d + "/*.jpg")) < n:
        os.makedirs(d, exist_ok=True)
        speed = src_len / dur
        cx, cy, cw, ch = crop
        vf = (f"crop={cw}:{ch}:{cx}:{cy},scale={size[0]}:{size[1]}:flags=lanczos,"
              f"eq=saturation=1.12:contrast=1.04:brightness=0.02,unsharp=5:5:0.6,"
              f"setpts=(PTS-STARTPTS)/{speed},fps={FPS}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(src_len + 0.5), "-i", path,
                        "-vf", vf, "-frames:v", str(n), "-q:v", "2", d + "/%04d.jpg"], check=True)
    files = sorted(glob.glob(d + "/*.jpg"))
    return lambda t: Image.open(files[min(len(files) - 1, max(0, int(t * FPS)))]).convert("RGB")


CARD_W = 940
CARD_X = (W - CARD_W) // 2


def card_clip(name, tag, ss, src_len, dur, crop):
    h = int(crop[3] * CARD_W / crop[2])
    return clip_frames(name, src(tag), ss, src_len, dur, crop, (CARD_W, h)), h


def rounded_mask(w, h, r):
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2, h * 2], r * 2, fill=255)
    return m.resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------ shared assets
BG = finish(canvas())


def header_sprites(lines, y0, size=84, colors=None):
    out = []
    for i, s in enumerate(lines):
        c = (colors or [INK] * len(lines))[i]
        out.append(sprite(lambda im, s=s, c=c, i=i: text_c(im, 540, y0 + i * (size + 16), s,
                                                             font("Fredoka", size, "SemiBold"), fill=c)))
    return out


def pill_sprite(s, y, size=52, fill=PINK, color=WHITE, weight="Medium"):
    return sprite(lambda im: pill(im, 540, y, s, font("Fredoka", size, weight), fill=fill, color=color))


class CardScene:
    """Header text + footage inside a rounded white card (for laptop-screen clips)."""

    def __init__(self, t0, t1, lines, colors, pill_txt, clip, y0=560, extra=None):
        self.t0, self.t1 = t0, t1
        self.frames, self.h = clip
        self.y0 = y0
        self.heads = header_sprites(lines, 200 if len(lines) == 2 else 230, colors=colors)
        self.pill = pill_sprite(pill_txt, 200 + 2 * 100 + 20) if pill_txt else None
        self.frame_sp = sprite(lambda im: card(im, (CARD_X - 14, y0 - 14, CARD_X + CARD_W + 14, y0 + self.h + 14),
                                               radius=56, fill=WHITE))
        self.mask = rounded_mask(CARD_W, self.h, 44)
        self.extra = extra

    def draw(self, f, t):
        lt = t - self.t0
        p = ease_out(lt / 0.5)
        dy = 120 * (1 - p)
        put(f, self.frame_sp, dy=dy, alpha=clamp(lt * 4))
        if lt > 0:
            fr = self.frames(lt)
            # slow push-in on the footage
            z = 1 + 0.05 * clamp(lt / (self.t1 - self.t0))
            if z > 1.001:
                big = fr.resize((int(fr.width * z), int(fr.height * z)), Image.BILINEAR)
                ox, oy = (big.width - fr.width) // 2, (big.height - fr.height) // 2
                fr = big.crop((ox, oy, ox + fr.width, oy + fr.height))
            m = self.mask if lt > 0.25 else self.mask.point(lambda v: int(v * clamp(lt * 4)))
            f.paste(fr, (CARD_X, int(self.y0 + dy)), m)
        for i, h in enumerate(self.heads):
            pop(f, h, t, self.t0 + 0.05 + 0.12 * i)
        if self.pill:
            pop(f, self.pill, t, self.t0 + 0.4)
        if self.extra:
            self.extra(f, t)


class FullScene:
    """Full-bleed real footage with a label pill."""

    def __init__(self, t0, t1, frames, label, label_y=1240, zoom=(1.0, 1.08)):
        self.t0, self.t1, self.frames, self.zoom = t0, t1, frames, zoom
        self.label = pill_sprite(label, label_y, size=56, fill=WHITE, color=INK, weight="SemiBold")

    def draw(self, f, t):
        lt = t - self.t0
        fr = self.frames(lt)
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * clamp(lt / (self.t1 - self.t0))
        big = fr.resize((int(W * z), int(H * z)), Image.BILINEAR)
        ox, oy = (big.width - W) // 2, (big.height - H) // 2
        f.paste(big.crop((ox, oy, ox + W, oy + H)), (0, 0))
        pop(f, self.label, t, self.t0 + 0.25)


# ------------------------------------------------------------------ scenes
SCREEN_MODEL = (0, 40, 720, 660)
SCREEN_SEARCH = (0, 20, 720, 760)
SCREEN_SLICE = (0, 30, 720, 760)

scenes = []

# 1 - hook (0 - 5.36)
class Hook(CardScene):
    def __init__(self):
        super().__init__(0.0, 5.36, ["Mujhe baking", "bilkul nahi aati…"], [INK, INK], None,
                         card_clip("c_hook", "WA0012", 12.4, 5.0, 5.36, SCREEN_MODEL))
        self.pill = pill_sprite("phir bhi cookie business?", 420)
        self.emo = sprite(lambda im: emoji(im, "\U0001F36A", 950, 530, 110))
        self.badge = sprite(lambda im: brand_logo(im, 540, self.y0 + self.h + 130, 170))

    def draw(self, f, t):
        super().draw(f, t)
        pop(f, self.pill, t, 2.25)          # "phir bhi..."
        pop(f, self.emo, t, 2.7, rot=8 * math.sin(t * 5))
        pop(f, self.badge, t, 0.6)


scenes.append(Hook())


# 2 - Day 1 title (5.36 - 10.6)
class DayOne:
    t0, t1 = 5.36, 10.6

    def __init__(self):
        self.day = sprite(lambda im: pill(im, 540, 470, "DAY 1", font("Fredoka", 150, "Bold"), padx=90, pady=30))
        self.l1 = sprite(lambda im: text_c(im, 540, 800, "of starting a", font("Fredoka", 76, "SemiBold")))
        self.l2 = sprite(lambda im: text_c(im, 540, 895, "cookie business", font("Fredoka", 96, "SemiBold"), fill=PINK_D))
        self.l3 = sprite(lambda im: text_c(im, 540, 1040, "(zero baking skills ke saath)", font("Caveat", 66)))
        self.ck = sprite(lambda im: cookie(im, 540, 1420, 190, bite=True, seed=7))

    def draw(self, f, t):
        lt = t - self.t0
        pop(f, self.day, t, self.t0, dur=0.5)
        pop(f, self.l1, t, 6.9)
        pop(f, self.l2, t, 8.3)
        wipe(f, self.l3, t, 9.0, 0.8)
        p = ease_out(lt / 1.0)
        put(f, self.ck, dx=-700 * (1 - p), rot=360 * (1 - p) + 4 * math.sin(lt * 3), dy=6 * math.sin(lt * 4))


scenes.append(DayOne())

# 3 - printer footage (10.6 - 13.1)
scenes.append(FullScene(10.6, 13.1, clip_frames("f_print_a", src("WA0010"), 0.0, 2.4, 2.5, (0, 0, 720, 1280), (W, H)),
                        "mera 3D printer"))


# 4 - idea: what to make? -> cookie cutters! (13.1 - 20.0)
class Idea:
    t0, t1 = 13.1, 20.0

    def __init__(self):
        self.heads = header_sprites(["Aisa kya product", "banaun jo main", "sell kar sakun?"], 230,
                                    colors=[INK, INK, PINK_D], size=80)
        self.printer = sprite(lambda im: printer_icon(im, 330, 1420, 1.05))
        d1 = lambda im: ImageDraw.Draw(im).ellipse(S(378, 1098, 422, 1142), fill=WHITE, outline=PINK_L, width=6 * K)
        d2 = lambda im: ImageDraw.Draw(im).ellipse(S(416, 1006, 484, 1074), fill=WHITE, outline=PINK_L, width=6 * K)
        self.dots = [sprite(d1), sprite(d2)]
        self.bubble = sprite(lambda im: card(im, (430, 640, 900, 990), radius=175, fill=WHITE, outline=PINK_L, width=6))
        self.q = sprite(lambda im: text_c(im, 665, 650, "?", font("Fredoka", 250, "Bold"), fill=PINK))
        self.bulb = sprite(lambda im: emoji(im, "\U0001F4A1", 665, 815, 210))
        self.rays = sprite(self._rays)
        self.big = sprite(lambda im: pill(im, 540, 560, "COOKIE CUTTERS!", font("Fredoka", 92, "Bold"),
                                          fill=PINK_D, padx=50, pady=24))

    def _rays(self, im):
        d = ImageDraw.Draw(im)
        for k in range(10):
            a = 2 * math.pi * k / 10
            x0, y0 = 665 + 135 * math.cos(a), 815 + 135 * math.sin(a)
            x1, y1 = 665 + 165 * math.cos(a), 815 + 165 * math.sin(a)
            d.line(S(x0, y0, x1, y1), fill=SUN, width=12 * K)

    def draw(self, f, t):
        lt = t - self.t0
        rise(f, self.printer, t, self.t0, dist=300)
        for i, h in enumerate(self.heads):
            pop(f, h, t, self.t0 + 0.1 + 0.15 * i)
        pop(f, self.dots[0], t, 13.8, dur=0.25)
        pop(f, self.dots[1], t, 14.0, dur=0.25)
        idea_t = 17.1  # "idea"
        if t < idea_t + 0.3:
            pop(f, self.bubble, t, 14.2)
        else:
            put(f, self.bubble)
        if t < idea_t:
            pop(f, self.q, t, 14.5, rot=10 * math.sin(lt * 6))
        else:
            q = 1 - clamp((t - idea_t) / 0.15)
            put(f, self.q, scale=q, alpha=q)
            put(f, self.rays, alpha=0.5 + 0.5 * math.sin((t - idea_t) * 14) if t > idea_t + 0.2 else 0,
                scale=1 + 0.05 * math.sin((t - idea_t) * 10))
            pop(f, self.bulb, t, idea_t, dur=0.35)
            # header swaps for the answer
        if t >= 17.8:
            pop(f, self.big, t, 17.8, dur=0.35, rot=-3)


scenes.append(Idea())

# 5 - Google search (20.0 - 24.5)
scenes.append(CardScene(20.0, 24.5, ["Market mein", "cute designs?"], [INK, PINK_D], "easily milte hi nahi!",
                        card_clip("c_search", "WA0011", 0.0, 6.5, 4.5, SCREEN_SEARCH)))

# 6 - 3D model (24.5 - 30.2)
scenes.append(CardScene(24.5, 30.2, ["Koi bhi shape,", "koi bhi character"], [INK, PINK_D], "3D model  >  print",
                        card_clip("c_model", "WA0012", 0.0, 12.0, 5.7, SCREEN_MODEL)))

# 7 - slicing (30.2 - 34.8)
scenes.append(CardScene(30.2, 34.8, ["…and then", "I can sell it!"], [INK, PINK_D], None,
                        card_clip("c_slice", "WA0013", 5.0, 23.0, 4.6, SCREEN_SLICE)))


# 8 - market gap (34.8 - 43.2)
class Gap:
    t0, t1 = 34.8, 43.2
    px0, py0, px1, py1 = 210, 430, 870, 1640

    def __init__(self):
        self.heads = header_sprites(["Custom shape wali", "cookies kaun bechta hai?"], 180,
                                    colors=[INK, PINK_D], size=74)
        self.phone = sprite(self._phone)
        self.rows = [sprite(lambda im, i=i: self._row(im, i)) for i in range(4)]
        self.stamp = sprite(self._stamp)

    def _phone(self, im):
        px0, py0, px1, py1 = self.px0, self.py0, self.px1, self.py1
        card(im, (px0, py0, px1, py1), radius=80, fill=(40, 34, 38))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(S(px0 + 22, py0 + 22, px1 - 22, py1 - 22), 60 * K, fill=WHITE)
        d.rounded_rectangle(S(px0 + 60, py0 + 80, px1 - 60, py0 + 170), 45 * K, fill=(244, 240, 242))
        d.text(S(px0 + 100, py0 + 98), "bakers near me", font=font("Fredoka", 40, "Regular"), fill=(120, 110, 115))
        emoji(im, "\U0001F50D", px1 - 115, py0 + 125, 48)

    def _row(self, im, i):
        px0, py0, px1 = self.px0, self.py0, self.px1
        d = ImageDraw.Draw(im)
        y = py0 + 220 + i * 230
        d.rounded_rectangle(S(px0 + 50, y, px1 - 50, y + 200), 30 * K, fill=(253, 246, 243))
        cookie(im, px0 + 140, y + 100, 55, seed=10 + i)
        d.text(S(px0 + 225, y + 38), f"Bakery {i + 1}", font=font("Fredoka", 42, "SemiBold"), fill=INK)
        d.rounded_rectangle(S(px0 + 225, y + 110, px0 + 540, y + 165), 28 * K, fill=(253, 226, 226))
        d.text(S(px0 + 245, y + 116), "x  no custom shapes", font=font("Fredoka", 34, "Medium"), fill=RED)

    def _stamp(self, im):
        st = Image.new("RGBA", (760 * K, 230 * K), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([8 * K, 8 * K, 752 * K, 222 * K], 40 * K, outline=PINK_D + (255,), width=12 * K,
                             fill=(255, 255, 255, 235))
        fs2 = font("Fredoka", 104, "Bold")
        tw = sd.textlength("GAP FOUND!", font=fs2)
        sd.text(((760 * K - tw) / 2, 48 * K), "GAP FOUND!", font=fs2, fill=PINK_D + (255,))
        st = st.rotate(-9, expand=True, resample=Image.BICUBIC)
        im.paste(st, (int(540 * K - st.width / 2), int(1250 * K - st.height / 2)), st)

    def draw(self, f, t):
        for i, h in enumerate(self.heads):
            pop(f, h, t, self.t0 + 0.05 + 0.12 * i)
        rise(f, self.phone, t, self.t0, dist=400, dur=0.6)
        for i, r in enumerate(self.rows):
            t_in = 35.7 + i * 0.75
            p = ease_out((t - t_in) / 0.4)
            if p > 0:
                put(f, r, dx=500 * (1 - p), alpha=clamp(p * 2))
        st = 39.7  # "bahut kam"
        if t >= st:
            p = clamp((t - st) / 0.22)
            shake = 10 * math.sin((t - st) * 60) * (1 - clamp((t - st) / 0.5)) if p >= 1 else 0
            put(f, self.stamp, scale=1.8 - 0.8 * ease_out(p), alpha=clamp(p * 3), dx=shake)


scenes.append(Gap())


# 9 - decision (43.2 - 51.5)
class Decision:
    t0, t1 = 43.2, 51.5

    def __init__(self):
        self.q = header_sprites(["Toh kyun na", "main hi start karun?"], 150, colors=[INK, PINK_D], size=76)
        self.label = sprite(lambda im: text_c(im, 540, 420, "Baking experience", font("Fredoka", 64, "SemiBold")))
        self.track = sprite(lambda im: card(im, (130, 520, 950, 610), radius=45, fill=WHITE, outline=PINK_L, width=6))
        self.zero = sprite(lambda im: text_c(im, 540, 630, "0%", font("Fredoka", 210, "Bold"), fill=PINK_D, stroke=10))
        self.why1 = sprite(lambda im: text_c(im, 540, 930, "…but why not", font("Caveat", 120), fill=INK))
        self.why2 = sprite(lambda im: text_c(im, 540, 1060, "give it a shot?", font("Caveat", 120), fill=INK))
        self.ck = sprite(lambda im: cookie(im, 540, 1450, 200, bite=True, seed=7))
        self.chef = sprite(lambda im: emoji(im, "\U0001F469\u200D\U0001F373", 540, 900, 420))
        self.chef_txt = sprite(lambda im: pill(im, 540, 1180, "main? baker? \U0001F605".replace(" \U0001F605", ""),
                                               font("Fredoka", 60, "SemiBold"), padx=50))

    def draw(self, f, t):
        for i, h in enumerate(self.q):
            pop(f, h, t, self.t0 + 0.1 + 0.15 * i)
        if t < 46.7:
            out = 1 - clamp((t - 46.3) / 0.3)
            if t < 46.3:
                pop(f, self.chef, t, 43.7, dur=0.5, dy=10 * math.sin((t - 43.7) * 4))
                pop(f, self.chef_txt, t, 44.6)
            else:
                put(f, self.chef, scale=out, alpha=out)
                put(f, self.chef_txt, scale=out, alpha=out)
        bt = 46.5
        if t >= bt:
            rise(f, self.label, t, bt)
            rise(f, self.track, t, bt)
            # bar tries to fill, then drains back to (almost) zero
            p = t - bt - 0.3
            fill = 0.0
            if p > 0:
                fill = 0.32 * math.sin(clamp(p / 1.2) * math.pi) if p < 1.2 else 0.0
            x1 = 142 + 40 + fill * (938 - 182)
            if p > -0.3:
                ImageDraw.Draw(f).rounded_rectangle((142, 532, x1, 598), 33, fill=PINK)
            if t >= 48.2:  # "zero"
                pop(f, self.zero, t, 48.2, dur=0.3, dx=8 * math.sin((t - 48.2) * 50) * (1 - clamp((t - 48.2) / 0.5)))
        wipe(f, self.why1, t, 48.95, 0.6)
        wipe(f, self.why2, t, 49.5, 0.6)
        if t >= 49.9:
            p = clamp((t - 49.9) / 0.5)
            put(f, self.ck, scale=0.5 + 0.5 * ease_back(p), alpha=clamp(p * 3),
                dy=-20 * abs(math.sin((t - 49.9) * 4)) * (1 - clamp((t - 50.4) / 1.5)))


scenes.append(Decision())

# 10 - printing the first cutter (51.5 - 55.5)
scenes.append(FullScene(51.5, 55.5, clip_frames("f_print_b", src("WA0010"), 3.4, 6.6, 4.0, (0, 0, 720, 1280), (W, H)),
                        "mera pehla cookie cutter… printing!", zoom=(1.04, 1.12)))


# 11 - end card (55.5 - end)
class End:
    t0, t1 = 55.5, TOTAL

    def __init__(self):
        self.day = sprite(lambda im: pill(im, 540, 230, "DAY 1 DONE", font("Fredoka", 60, "SemiBold"), padx=60))
        self.logo = sprite(lambda im: brand_logo(im, 540, 760, 720))
        self.kal = sprite(lambda im: text_c(im, 540, 1170, "Kal: cutter reveal!", font("Fredoka", 74, "SemiBold")))
        self.fol = sprite(lambda im: text_c(im, 540, 1275, "follow karo, saath mein seekhte hain",
                                            font("Caveat", 62), fill=PINK_D))
        rng = random.Random(5)
        self.hearts = []
        for i in range(9):
            s = rng.choice([40, 52, 64])
            sp = sprite(lambda im, s=s: heart(ImageDraw.Draw(im), 540, 960, s, PINK))
            self.hearts.append((sp, rng.uniform(140, 940), rng.uniform(0, 4), rng.uniform(0.6, 1.0)))

    def draw(self, f, t):
        lt = t - self.t0
        for sp, x, delay, spd in self.hearts:
            u = (lt - delay) * spd
            if u > 0:
                y = 1750 - u * 260
                a = clamp(u * 2) * clamp((y - 250) / 300)
                put(f, sp, dx=x - 540 + 30 * math.sin(u * 2), dy=y - 960, alpha=0.6 * a)
        p = lt / 0.6
        if p > 0:
            put(f, self.logo, scale=0.4 + 0.6 * ease_back(p), alpha=clamp(p * 3),
                rot=6 * math.sin(lt * 8) * (1 - clamp(lt / 0.9)))
        pop(f, self.kal, t, 55.75)
        pop(f, self.day, t, 56.3)
        wipe(f, self.fol, t, 57.5, 1.0)


scenes.append(End())

# ------------------------------------------------------------------ render
XF = 0.2  # crossfade


def frame_at(t):
    for i, sc in enumerate(scenes):
        if sc.t0 <= t < sc.t1 or (i == len(scenes) - 1 and t >= sc.t0):
            f = BG.copy()
            sc.draw(f, t)
            if i > 0 and t - sc.t0 < XF:
                prev = scenes[i - 1]
                g = BG.copy()
                prev.draw(g, t)
                f = Image.blend(g, f, (t - sc.t0) / XF)
            return f


if __name__ == "__main__":
    only = os.environ.get("ONLY")  # e.g. ONLY=17.5 writes a single still
    if only:
        for s in only.split(","):
            frame_at(float(s)).save(os.path.join(WORK, f"still_{s}.png"))
        sys.exit()
    n = int(TOTAL * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for k in range(n):
        enc.stdin.write(frame_at(k / FPS).tobytes())
        if k % 150 == 0:
            print(f"{k}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("done", OUT)
