"""Animation framework shared by The Cookie Store shorts: sprites, easing, footage cards, render loop.

Call configure(uploads_dir, work_dir) before building scenes.
"""
import glob, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
from cookie_style import *

FPS = 30
UP = WORK = None


def configure(up, work):
    global UP, WORK
    UP, WORK = up, work
    os.makedirs(work, exist_ok=True)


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

    def __init__(self, t0, t1, lines, colors, pill_txt, clip, y0=560, extra=None, pill_t=None):
        self.t0, self.t1 = t0, t1
        self.frames, self.h = clip
        self.y0 = y0
        self.heads = header_sprites(lines, 200 if len(lines) == 2 else 230, colors=colors)
        self.pill = pill_sprite(pill_txt, 200 + 2 * 100 + 20) if pill_txt else None
        self.frame_sp = sprite(lambda im: card(im, (CARD_X - 14, y0 - 14, CARD_X + CARD_W + 14, y0 + self.h + 14),
                                               radius=56, fill=WHITE))
        self.mask = rounded_mask(CARD_W, self.h, 44)
        self.extra = extra
        self.pill_t = pill_t if pill_t is not None else t0 + 0.4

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
            pop(f, self.pill, t, self.pill_t)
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




# ------------------------------------------------------------------ render
XF = 0.2  # crossfade between scenes


def frame_at(scenes, t):
    for i, sc in enumerate(scenes):
        if sc.t0 <= t < sc.t1 or (i == len(scenes) - 1 and t >= sc.t0):
            f = BG.copy()
            sc.draw(f, t)
            if i > 0 and t - sc.t0 < XF:
                g = BG.copy()
                scenes[i - 1].draw(g, t)
                f = Image.blend(g, f, (t - sc.t0) / XF)
            return f


def render(scenes, total, out):
    only = os.environ.get("ONLY")  # e.g. ONLY=1.5,9 writes stills instead of the video
    if only:
        for s in only.split(","):
            frame_at(scenes, float(s)).save(os.path.join(WORK, f"still_{s}.png"))
        return
    n = int(total * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for k in range(n):
        enc.stdin.write(frame_at(scenes, k / FPS).tobytes())
        if k % 300 == 0:
            print(f"{k}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("done", out)
