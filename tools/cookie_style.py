"""Shared look for The Cookie Store shorts: palette, fonts and drawing helpers.

All drawing happens at 2x (2160x3840) and is downscaled to 1080x1920 for clean edges.
Set COOKIE_FONTS to a folder holding Fredoka.ttf, Baloo2.ttf and Caveat.ttf
(Google Fonts variable TTFs).
"""
import math, os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
K = 2  # supersample factor
FONTS = os.environ.get("COOKIE_FONTS", "fonts")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

CREAM = (255, 247, 235)
CREAM2 = (253, 236, 222)   # logo background cream
PINK = (242, 122, 140)      # logo hearts
PINK_D = (212, 78, 98)
PINK_L = (250, 200, 206)
COOKIE = (222, 170, 108)
COOKIE_D = (186, 128, 70)
CHIP = (92, 52, 30)
INK = (114, 43, 7)          # logo chocolate brown
WHITE = (255, 255, 255)
RED = (229, 72, 77)
SUN = (255, 201, 71)


def font(name, size, weight="Bold"):
    f = ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size * K)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def canvas(c1=CREAM, c2=CREAM2):
    """Soft vertical gradient with faint polka dots (sprinkles)."""
    img = Image.new("RGB", (W * K, H * K), c1)
    d = ImageDraw.Draw(img)
    for y in range(0, H * K, 4):
        t = y / (H * K)
        col = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
        d.rectangle([0, y, W * K, y + 4], fill=col)
    rng = random.Random(3)
    for _ in range(34):
        x, y = rng.randrange(W * K), rng.randrange(H * K)
        heart(d, x / K, y / K, rng.choice([14, 18, 24]), (250, 216, 212), rng.uniform(-25, 25))
    return img


def heart(d, cx, cy, s, fill, rot=0):
    """Small heart centred at (cx, cy), size s (1x px)."""
    pts = []
    for i in range(60):
        t = 2 * math.pi * i / 60
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        a = math.radians(rot)
        xr, yr = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        pts.append(((cx + xr * s / 32) * K, (cy + yr * s / 32) * K))
    d.polygon(pts, fill=fill)


LOGO = os.environ.get("COOKIE_LOGO", "logo.png")


def logo_rgba():
    """Logo with the off-white square background removed (flood-filled from the corners),
    so only the round badge with its pink ring remains, with a soft anti-aliased edge."""
    lg = Image.open(LOGO).convert("RGB")
    key = lg.copy()
    for xy in [(0, 0), (lg.width - 1, 0), (0, lg.height - 1), (lg.width - 1, lg.height - 1)]:
        ImageDraw.floodfill(key, xy, (255, 0, 255), thresh=18)
    a = Image.eval(ImageChops.difference(key, Image.new("RGB", key.size, (255, 0, 255))).convert("L"),
                   lambda v: 255 if v > 8 else 0)
    a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.6))
    out = lg.convert("RGBA")
    out.putalpha(a)
    return out.crop(a.getbbox())


def brand_logo(img, cx, cy, dia, glow=True):
    """Paste the round logo centred at (cx, cy) with a soft pink glow behind it."""
    lg = logo_rgba()
    lg = lg.resize((dia * K, int(dia * K * lg.height / lg.width)), Image.LANCZOS)
    if glow:
        g = Image.new("L", img.size, 0)
        r = dia / 2
        ImageDraw.Draw(g).ellipse(S(cx - r, cy - r, cx + r, cy + r), fill=110)
        g = g.filter(ImageFilter.GaussianBlur(dia * 0.09 * K))
        img.paste(Image.new("RGB", img.size, (248, 196, 196)), (0, 0), g)
    img.paste(lg, (int(cx * K - lg.width / 2), int(cy * K - lg.height / 2)), lg)
def finish(img):
    return img.resize((W, H), Image.LANCZOS)


def S(*v):
    return [int(x * K) for x in v]


def shadow(img, box, radius, blur=24, offset=14, alpha=70):
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle(
        S(box[0], box[1] + offset, box[2], box[3] + offset), radius * K, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * K))
    img.paste(Image.new("RGB", img.size, (120, 70, 60)), (0, 0), sh)


def card(img, box, radius=48, fill=WHITE, outline=None, width=0, drop=True):
    if drop:
        shadow(img, box, radius)
    ImageDraw.Draw(img).rounded_rectangle(
        S(*box), radius * K, fill=fill, outline=outline, width=width * K)


def text_c(img, cx, y, s, f, fill=INK, stroke=0, stroke_fill=WHITE):
    d = ImageDraw.Draw(img)
    w = d.textlength(s, font=f)
    d.text((cx * K - w / 2, y * K), s, font=f, fill=fill,
           stroke_width=stroke * K, stroke_fill=stroke_fill)


def emoji(img, ch, cx, cy, size):
    f = ImageFont.truetype(EMOJI, 109)
    tmp = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((8, 8), ch, font=f, embedded_color=True)
    tmp = tmp.crop(tmp.getbbox()).resize((size * K, size * K), Image.LANCZOS)
    img.paste(tmp, (int(cx * K - size * K / 2), int(cy * K - size * K / 2)), tmp)


def cookie(img, cx, cy, r, bite=False, seed=1):
    """Chocolate chip cookie with a wobbly edge; optional bite mark."""
    rng = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(90):
        a = 2 * math.pi * i / 90
        rr = r * (1 + 0.035 * math.sin(a * 7 + seed) + rng.uniform(-0.012, 0.012))
        pts.append(((cx + rr * math.cos(a)) * K, (cy + rr * math.sin(a)) * K))
    d.polygon([(x, y + 10 * K) for x, y in pts], fill=COOKIE_D + (255,))
    d.polygon(pts, fill=COOKIE + (255,))
    d.ellipse(S(cx - r * 0.78, cy - r * 0.82, cx + r * 0.7, cy + r * 0.6),
              fill=(232, 186, 128, 255))
    for _ in range(9):
        a, rad = rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 0.72) * r
        x, y, s = cx + rad * math.cos(a), cy + rad * math.sin(a), r * rng.uniform(0.09, 0.14)
        d.polygon([((x + s * math.cos(t) * rng.uniform(0.8, 1.15)) * K,
                    (y + s * math.sin(t) * rng.uniform(0.8, 1.15)) * K)
                   for t in [k * math.pi / 3 for k in range(6)]], fill=CHIP + (255,))
    if bite:
        bx, by = cx + r * 0.78, cy - r * 0.62
        for ox, oy, br in [(0, 0, 0.34), (0.2, 0.28, 0.26), (-0.26, -0.18, 0.26)]:
            d.ellipse(S(bx + ox * r - br * r, by + oy * r - br * r,
                        bx + ox * r + br * r, by + oy * r + br * r), fill=(0, 0, 0, 0))
    img.paste(layer, (0, 0), layer)


def pill(img, cx, y, s, f, fill=PINK, color=WHITE, padx=40, pady=18):
    d = ImageDraw.Draw(img)
    w = d.textlength(s, font=f) / K
    asc, desc = f.getmetrics()
    h = (asc + desc) / K
    card(img, (cx - w / 2 - padx, y, cx + w / 2 + padx, y + h + 2 * pady), radius=(h + 2 * pady) / 2,
         fill=fill, drop=False)
    text_c(img, cx, y + pady - 2, s, f, fill=color)
    return y + h + 2 * pady


def logo(img, cx, y, scale=1.0):
    """'The Cookie Store' wordmark with a cookie for the 'o'."""
    f_the = font("Caveat", int(70 * scale))
    f_big = font("Fredoka", int(150 * scale), "SemiBold")
    text_c(img, cx, y, "the", f_the, fill=PINK_D)
    d = ImageDraw.Draw(img)
    word = "Cookie"
    w = d.textlength(word, font=f_big) / K
    y2 = y + 60 * scale
    text_c(img, cx, y2, word, f_big, fill=INK, stroke=10 * scale, stroke_fill=WHITE)
    cookie(img, cx + w / 2 + 70 * scale, y2 + 95 * scale, 52 * scale, bite=True, seed=4)
    text_c(img, cx, y2 + 165 * scale, "STORE", font("Fredoka", int(70 * scale), "SemiBold"), fill=PINK)


def safe_guides(img):
    """Dev overlay: Shorts/Reels UI zones (not used in final renders)."""
    d = ImageDraw.Draw(img)
    d.rectangle(S(0, 1500, W, H), outline=(0, 0, 255), width=4)
    d.rectangle(S(900, 900, W, 1500), outline=(0, 0, 255), width=4)


def printer_icon(img, cx, cy, s=1.0):
    d = ImageDraw.Draw(img)
    g, gd = (236, 236, 240), (190, 190, 200)
    card(img, (cx - 230 * s, cy - 230 * s, cx + 230 * s, cy + 230 * s), 40 * s, fill=g)
    d.rounded_rectangle(S(cx - 190 * s, cy - 180 * s, cx + 190 * s, cy - 150 * s), 12 * K, fill=gd)
    d.rounded_rectangle(S(cx - 55 * s, cy - 175 * s, cx + 35 * s, cy - 60 * s), 16 * K, fill=WHITE,
                        outline=gd, width=4 * K)
    d.polygon(S(cx - 25 * s, cy - 60 * s, cx + 5 * s, cy - 60 * s, cx - 10 * s, cy - 30 * s), fill=gd)
    d.rounded_rectangle(S(cx - 200 * s, cy + 120 * s, cx + 200 * s, cy + 150 * s), 10 * K, fill=(140, 120, 100))
    d.rounded_rectangle(S(cx - 70 * s, cy + 40 * s, cx + 50 * s, cy + 120 * s), 22 * K, fill=PINK)
    d.rounded_rectangle(S(cx - 130 * s, cy + 165 * s, cx - 30 * s, cy + 215 * s), 14 * K, fill=(96, 190, 200))
    # filament spool feeding the nozzle
    sx, sy, sr = cx - 150 * s, cy - 300 * s, 85 * s
    d.line(S(sx - sr * 0.6, sy + sr * 0.5, cx - 10 * s, cy - 175 * s), fill=PINK, width=int(8 * K * s))
    d.ellipse(S(sx - sr, sy - sr, sx + sr, sy + sr), fill=PINK, outline=PINK_D, width=int(6 * K * s))
    d.ellipse(S(sx - sr * 0.35, sy - sr * 0.35, sx + sr * 0.35, sy + sr * 0.35), fill=(236, 236, 240))
