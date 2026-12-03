"""Render The Cookie Store - Video 2 (Day 2: photo -> cookie cutter) as a silent 9:16 short,
timed to the creator's voiceover (PTT-20261203-WA0000).

usage: COOKIE_FONTS=<dir> COOKIE_LOGO=<logo.png> python3 cookie02_render.py <uploads_dir> <work_dir> <out.mp4>

The design-tool screen recording is only ever shown through crops below its header,
so the tool's name, logo and URL never appear.
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter
import cookie_anim as A
from cookie_anim import (Sprite, sprite, put, pop, rise, wipe, clamp, ease_out, ease_back,
                         clip_frames, rounded_mask, pill_sprite, FullScene, BG)
from cookie_style import *

UP, WORK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
A.configure(UP, WORK)
TOTAL = 50.5
SCREEN = "Screen_Recording_20261202_214321_Chrome"

# Crops of the 1382x864 screen recording (x, y, w, h). Everything above y=216 (browser bar,
# tool logo, "new features" banner) is always excluded. The photo picker crop also stops
# above the third row of the gallery, which holds personal photos.
CROP_PICKER = (320, 216, 744, 505)
CROP_VIEW = (460, 220, 922, 644)
CROP_ZOOM = (640, 300, 560, 440)     # tight on the cutter model
CROP_STAMP = (600, 220, 700, 520)    # cutter + stamp side by side
CROP_LAPTOP = (0, 30, 720, 730)
FULL = (0, 0, 720, 1280)


def screen_clip(name, ss, src_len, dur, crop, width=980):
    h = int(crop[3] * width / crop[2])
    return clip_frames(name, A.src(SCREEN), ss, src_len, dur, crop, (width, h)), width, h


class StepScene:
    """'STEP n' pill + one-line header + footage in a rounded card + optional callouts."""

    def __init__(self, t0, t1, step, header, clip, y0=470, callouts=()):
        self.t0, self.t1 = t0, t1
        self.frames, self.w, self.h = clip
        self.x0, self.y0 = (W - self.w) // 2, y0
        self.step = sprite(lambda im: pill(im, 540, 175, step, font("Fredoka", 46, "SemiBold"), padx=34, pady=12))
        self.head = sprite(lambda im: text_c(im, 540, 290, header, font("Fredoka", 78, "SemiBold")))
        x0, y0, w, h = self.x0, y0, self.w, self.h
        self.frame_sp = sprite(lambda im: card(im, (x0 - 12, y0 - 12, x0 + w + 12, y0 + h + 12), radius=50, fill=WHITE))
        self.mask = rounded_mask(w, h, 40)
        self.callouts = [(pill_sprite(txt, y0 + h + 50, size=56, fill=col, color=WHITE, weight="SemiBold")
                          if isinstance(txt, str) else txt, at) for txt, at, col in callouts]

    def draw(self, f, t):
        lt = t - self.t0
        dy = 120 * (1 - ease_out(lt / 0.5))
        put(f, self.frame_sp, dy=dy, alpha=clamp(lt * 4))
        fr = self.frames(lt)
        z = 1 + 0.04 * clamp(lt / (self.t1 - self.t0))
        if z > 1.001:
            big = fr.resize((int(fr.width * z), int(fr.height * z)), Image.BILINEAR)
            ox, oy = (big.width - fr.width) // 2, (big.height - fr.height) // 2
            fr = big.crop((ox, oy, ox + fr.width, oy + fr.height))
        m = self.mask if lt > 0.25 else self.mask.point(lambda v: int(v * clamp(lt * 4)))
        f.paste(fr, (self.x0, int(self.y0 + dy)), m)
        pop(f, self.step, t, self.t0 + 0.05)
        pop(f, self.head, t, self.t0 + 0.15)
        for i, (sp, at) in enumerate(self.callouts):
            nxt = self.callouts[i + 1][1] if i + 1 < len(self.callouts) else 1e9
            if t < nxt:
                pop(f, sp, t, at)


class TitledFull(FullScene):
    """Full-bleed footage with a white title card at the top."""

    def __init__(self, t0, t1, frames, lines, label=None, label_t=None, label_y=1250, zoom=(1.0, 1.06),
                 label2=None, label2_t=None):
        super().__init__(t0, t1, frames, label or " ", label_y=label_y, zoom=zoom)
        self.has_label = label is not None
        self.label_t = label_t if label_t is not None else t0 + 0.25
        self.label2 = pill_sprite(label2, label_y, size=56, fill=PINK_D, color=WHITE, weight="SemiBold") if label2 else None
        self.label2_t = label2_t
        n = len(lines)

        def title(im):
            top, lh = 150, 100
            card(im, (90, top, 990, top + 60 + n * lh), radius=48, fill=WHITE)
            for i, (s, c) in enumerate(lines):
                text_c(im, 540, top + 28 + i * lh, s, font("Fredoka", 80, "SemiBold"), fill=c)
        self.title = sprite(title) if lines else None

    def draw(self, f, t):
        lt = t - self.t0
        fr = self.frames(lt)
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * clamp(lt / (self.t1 - self.t0))
        big = fr.resize((int(W * z), int(H * z)), Image.BILINEAR)
        ox, oy = (big.width - W) // 2, (big.height - H) // 2
        f.paste(big.crop((ox, oy, ox + W, oy + H)), (0, 0))
        if self.title:
            pop(f, self.title, t, self.t0 + 0.1, dur=0.45)
        if self.label2 and t >= self.label2_t:
            pop(f, self.label2, t, self.label2_t)
        elif self.has_label:
            pop(f, self.label, t, self.label_t)


scenes = []

# 1 - hook: the finished cutter in hand (0 - 4.6). "Ye raha mera pehla 3D printed cookie cutter!"
scenes.append(TitledFull(0.0, 4.6, clip_frames("d2_hook", A.src("WA0014"), 19.0, 5.0, 4.6, FULL, (W, H)),
                         [("Ek photo se", INK), ("cookie cutter?", PINK_D)],
                         label="mera pehla 3D printed cutter!", label_t=1.2, zoom=(1.08, 1.0)))


# 2 - "Aur ye bana sirf ek photo se" (4.6 - 7.7)
class Photo:
    t0, t1 = 4.6, 7.7

    def __init__(self):
        fr = Image.open(os.path.join(WORK, "cat_src.png")).convert("RGB")
        cat = fr.crop((140, 470, 320, 650)).resize((560 * K, 560 * K), Image.LANCZOS)
        cat = cat.filter(ImageFilter.UnsharpMask(radius=4, percent=120))

        def polaroid(im):
            card(im, (230, 560, 850, 1300), radius=24, fill=WHITE)
            im.paste(cat, (260 * K, 590 * K))
            text_c(im, 540, 1180, "sirf ek photo!", font("Caveat", 76), fill=INK)
        self.pol = sprite(polaroid)
        self.head = sprite(lambda im: text_c(im, 540, 260, "Aur ye bana…", font("Fredoka", 86, "SemiBold")))
        self.how = sprite(lambda im: pill(im, 540, 1400, "dekho kaise", font("Fredoka", 64, "SemiBold"), padx=50))
        self.arrow = sprite(lambda im: emoji(im, "\U0001F447", 540, 1600, 120))
        self.cam = sprite(lambda im: emoji(im, "\U0001F4F8", 840, 580, 130))

    def draw(self, f, t):
        lt = t - self.t0
        pop(f, self.head, t, self.t0 + 0.05)
        p = clamp(lt / 0.6)
        if p > 0:
            put(f, self.pol, scale=0.6 + 0.4 * ease_back(p), alpha=clamp(p * 3), rot=-4 * (1 - ease_out(p)) - 3)
        pop(f, self.cam, t, 5.9, rot=10 * math.sin(lt * 4))
        pop(f, self.how, t, 6.6)
        pop(f, self.arrow, t, 6.9, dy=14 * math.sin(lt * 9))


scenes.append(Photo())

# 3 - STEP 1: choose the image (7.7 - 11.2). "Pehle maine ek cute cat ki image choose ki"
scenes.append(StepScene(7.7, 11.2, "STEP 1", "Cute cat image choose ki",
                        screen_clip("d2_pick", 18.45, 1.45, 3.5, CROP_PICKER)))

# 4 - STEP 2: image -> 3D cutter (11.2 - 16.3). "...3D cookie cutter design mein convert kiya"
scenes.append(StepScene(11.2, 16.3, "STEP 2", "Image se 3D cutter design",
                        screen_clip("d2_convert", 20.2, 5.4, 5.1, CROP_ZOOM),
                        callouts=[("image  >  3D cutter!", 13.0, PINK_D)]))

# 5 - STEP 3: size + tapered edges (16.3 - 20.5). "Size set kiya, edges ko tapered kiya"
scenes.append(StepScene(16.3, 20.5, "STEP 3", "Size + tapered edges",
                        screen_clip("d2_size", 24.5, 15.5, 4.2, CROP_ZOOM),
                        callouts=[("size set", 16.7, PINK), ("tapered edge = easy cutting", 18.7, PINK_D)]))


# 6 - STEP 4: the stamp (20.5 - 27.3). "And the best part, ye stamp, jo cookie pe cat ka face banayega"
class StampStep(StepScene):
    def __init__(self):
        super().__init__(20.5, 27.3, "STEP 4", "And the best part…",
                         screen_clip("d2_stamp", 47.0, 17.9, 6.8, CROP_STAMP),
                         callouts=[("STAMP!", 21.9, PINK_D), ("cookie pe cat ka face", 23.2, PINK)])
        rng = random.Random(9)
        self.sparks = [(sprite(lambda im, x=x, y=y, s=s: emoji(im, "✨", x, y, s)), d)
                       for x, y, s, d in [(150, 520, 90, 0.0), (930, 600, 110, 0.12), (190, 1090, 80, 0.25),
                                          (900, 1130, 95, 0.35), (540, 450, 70, 0.2)]]

    def draw(self, f, t):
        super().draw(f, t)
        for sp, d in self.sparks:
            u = t - 22.0 - d
            if 0 < u < 1.6:
                a = clamp(u * 5) * (1 - clamp((u - 1.1) / 0.5))
                put(f, sp, scale=0.6 + 0.5 * ease_back(u / 0.3), alpha=a, rot=20 * math.sin(u * 6))


scenes.append(StampStep())

# 7 - STEP 5: slice (27.3 - 29.6). "Phir slice kiya..."
scenes.append(StepScene(27.3, 29.6, "STEP 5", "Slice kiya…",
                        (clip_frames("d2_slice", A.src("WA0013"), 4.0, 22.0, 2.3, CROP_LAPTOP, (980, 994)), 980, 994),
                        y0=440))

# 8 - ...aur print pe laga diya (29.6 - 31.5)
scenes.append(TitledFull(29.6, 31.5, clip_frames("d2_print", A.src("WA0010"), 6.3, 3.6, 1.9, FULL, (W, H)),
                         [], label="…aur print!", label_t=29.7, zoom=(1.05, 1.15)))

# 9 - result (31.5 - 36.3). "Aur ye raha result. Cutter aur stamp, dono ready."
scenes.append(TitledFull(31.5, 33.5, clip_frames("d2_res_a", A.src("WA0014"), 10.0, 6.0, 2.0, FULL, (W, H)),
                         [], label="result", label_t=31.7, zoom=(1.0, 1.05)))
scenes.append(TitledFull(33.5, 36.3, clip_frames("d2_res_b", A.src("WA0014"), 21.5, 7.0, 2.8, FULL, (W, H)),
                         [], label="cutter + stamp, dono ready!", label_t=33.6, zoom=(1.0, 1.06)))


# 10 - custom order CTA (36.3 - 43.5). "Agar aapko bhi apni pasand ki photo ka custom cookie cutter banana hai, DM karo"
class CTA:
    t0, t1 = 36.3, 43.5
    TILES = ["\U0001F431", "\U0001F436", "❤️", "⭐", "\U0001F98B", "\U0001F382"]

    def __init__(self):
        self.h1 = sprite(lambda im: text_c(im, 540, 200, "Aapko bhi chahiye?", font("Fredoka", 82, "SemiBold")))
        self.h2 = sprite(lambda im: pill(im, 540, 320, "CUSTOM COOKIE CUTTERS", font("Fredoka", 70, "Bold"),
                                         fill=PINK_D, padx=44, pady=20))
        self.sub = sprite(lambda im: text_c(im, 540, 470, "apni pasand ki photo se", font("Caveat", 74), fill=INK))
        self.tiles = []
        for i, e in enumerate(self.TILES):
            cx, cy = 260 + (i % 3) * 280, 720 + (i // 3) * 290

            def tile(im, cx=cx, cy=cy, e=e):
                card(im, (cx - 120, cy - 120, cx + 120, cy + 120), radius=46, fill=WHITE, outline=PINK, width=8)
                emoji(im, e, cx, cy, 130)
            self.tiles.append(sprite(tile))
        self.dm = sprite(lambda im: pill(im, 540, 1330, "DM karo", font("Fredoka", 110, "Bold"),
                                         fill=PINK_D, padx=70, pady=26))
        self.mail = sprite(lambda im: emoji(im, "\U0001F48C", 845, 1330, 140))

    def draw(self, f, t):
        lt = t - self.t0
        pop(f, self.h1, t, 36.45)
        pop(f, self.h2, t, 39.3, rot=-2)
        wipe(f, self.sub, t, 37.8, 0.7)
        for i, sp in enumerate(self.tiles):
            pop(f, sp, t, 37.0 + i * 0.22, rot=4 * math.sin(lt * 3 + i))
        if t >= 42.1:
            p = clamp((t - 42.1) / 0.3)
            put(f, self.dm, scale=1.5 - 0.5 * ease_out(p), alpha=clamp(p * 3),
                dx=8 * math.sin((t - 42.1) * 50) * (1 - clamp((t - 42.4) / 0.4)) if p >= 1 else 0)
            pop(f, self.mail, t, 42.35, rot=12 * math.sin(lt * 5))


scenes.append(CTA())


# 11 - end card (43.5 - end). "Stay tuned for the next video. Follow for my journey."
class End:
    t0, t1 = 43.5, TOTAL

    def __init__(self):
        self.day = sprite(lambda im: pill(im, 540, 230, "DAY 2 DONE", font("Fredoka", 60, "SemiBold"), padx=60))
        self.logo = sprite(lambda im: brand_logo(im, 540, 760, 720))
        self.kal = sprite(lambda im: (text_c(im, 540, 1150, "Stay tuned for", font("Fredoka", 74, "SemiBold")),
                                      text_c(im, 540, 1240, "the next video!", font("Fredoka", 74, "SemiBold"),
                                             fill=PINK_D)))
        self.fol = sprite(lambda im: text_c(im, 540, 1350, "follow for my journey!", font("Caveat", 62), fill=PINK_D))
        self.dm = sprite(lambda im: pill(im, 540, 1450, "custom cutters: DM us", font("Fredoka", 46, "Medium"),
                                         fill=WHITE, color=PINK_D, padx=36, pady=14))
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
        pop(f, self.kal, t, 44.4)
        pop(f, self.day, t, 44.9)
        wipe(f, self.fol, t, 46.6, 1.0)
        pop(f, self.dm, t, 47.8)


scenes.append(End())

if __name__ == "__main__":
    A.render(scenes, TOTAL, OUT)
