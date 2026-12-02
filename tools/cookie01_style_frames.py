"""Preview frames for The Cookie Store, Video 1.

usage: COOKIE_FONTS=<dir> python3 cookie01_style_frames.py <stills_dir> <out_dir>
<stills_dir> holds model.png (frame of WA0012) and printer.png (frame of WA0010).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
from cookie_style import *

STILLS, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------ 1. logo / Day 1 card
def f_logo():
    img = canvas()
    pill(img, 540, 230, "DAY 1 DONE", font("Fredoka", 60, "SemiBold"), padx=60)
    brand_logo(img, 540, 760, 720)
    text_c(img, 540, 1170, "Kal: cutter reveal!", font("Fredoka", 74, "SemiBold"), fill=INK)
    text_c(img, 540, 1275, "follow karo, saath mein seekhte hain", font("Caveat", 62), fill=PINK_D)
    return img


# ------------------------------------------------------------ 2. hook over real footage
def f_hook():
    img = canvas()
    shot = Image.open(os.path.join(STILLS, "model.png")).convert("RGB").crop((0, 40, 720, 700))
    w = 940
    h = int(shot.height * w / shot.width)
    x0, y0 = (W - w) // 2, 560
    card(img, (x0 - 14, y0 - 14, x0 + w + 14, y0 + h + 14), radius=56, fill=WHITE)
    shot = shot.resize((w * K, h * K), Image.LANCZOS)
    m = Image.new("L", shot.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, *shot.size], 44 * K, fill=255)
    img.paste(shot, (x0 * K, y0 * K), m)
    f = font("Fredoka", 84, "SemiBold")
    text_c(img, 540, 200, "Mujhe baking", f, fill=INK)
    text_c(img, 540, 300, "bilkul nahi aati…", f, fill=INK)
    pill(img, 540, 420, "phir bhi cookie business?", font("Fredoka", 52, "Medium"))
    emoji(img, "\U0001F36A", 950, 530, 110)
    brand_logo(img, 540, y0 + h + 130, 170)
    return img


# ------------------------------------------------------------ 3. idea moment (line 2)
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


def f_idea():
    img = canvas()
    f = font("Fredoka", 80, "SemiBold")
    text_c(img, 540, 230, "Aisa kya product", f)
    text_c(img, 540, 330, "banaun jo main", f)
    text_c(img, 540, 430, "sell kar sakun?", f, fill=PINK_D)
    d = ImageDraw.Draw(img)
    # thought bubble
    for cx, cy, r in [(400, 1120, 22), (450, 1040, 34)]:
        d.ellipse(S(cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=PINK_L, width=6 * K)
    card(img, (430, 640, 900, 990), radius=175, fill=WHITE, outline=PINK_L, width=6)
    text_c(img, 560, 650, "?", font("Fredoka", 250, "Bold"), fill=PINK)
    emoji(img, "\U0001F4A1", 780, 815, 170)
    printer_icon(img, 330, 1420, 1.05)
    text_c(img, 760, 1560, "mera 3D printer", font("Caveat", 64), fill=INK)
    return img


# ------------------------------------------------------------ 4. market research (line 5)
def f_research():
    img = canvas()
    f = font("Fredoka", 74, "SemiBold")
    text_c(img, 540, 180, "Custom shape wali", f)
    text_c(img, 540, 272, "cookies kaun bechta hai?", f, fill=PINK_D)
    # phone
    px0, py0, px1, py1 = 210, 430, 870, 1640
    card(img, (px0, py0, px1, py1), radius=80, fill=(40, 34, 38))
    ImageDraw.Draw(img).rounded_rectangle(S(px0 + 22, py0 + 22, px1 - 22, py1 - 22), 60 * K, fill=WHITE)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(S(px0 + 60, py0 + 80, px1 - 60, py0 + 170), 45 * K, fill=(244, 240, 242))
    d.text(S(px0 + 100, py0 + 98), "bakers near me", font=font("Fredoka", 40, "Regular"), fill=(120, 110, 115))
    emoji(img, "\U0001F50D", px1 - 115, py0 + 125, 48)
    fs = font("Fredoka", 34, "Medium")
    names = ["Bakery 1", "Bakery 2", "Bakery 3", "Bakery 4"]
    for i, n in enumerate(names):
        y = py0 + 220 + i * 230
        d.rounded_rectangle(S(px0 + 50, y, px1 - 50, y + 200), 30 * K, fill=(253, 246, 243))
        cookie(img, px0 + 140, y + 100, 55, seed=10 + i)
        d.text(S(px0 + 225, y + 38), n, font=font("Fredoka", 42, "SemiBold"), fill=INK)
        d.rounded_rectangle(S(px0 + 225, y + 110, px0 + 540, y + 165), 28 * K, fill=(253, 226, 226))
        d.text(S(px0 + 245, y + 116), "x  no custom shapes", font=fs, fill=RED)
    # stamp
    st = Image.new("RGBA", (760 * K, 230 * K), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([8 * K, 8 * K, 752 * K, 222 * K], 40 * K, outline=PINK_D + (255,), width=12 * K,
                         fill=(255, 255, 255, 235))
    fs2 = font("Fredoka", 104, "Bold")
    tw = sd.textlength("GAP FOUND!", font=fs2)
    sd.text(((760 * K - tw) / 2, 48 * K), "GAP FOUND!", font=fs2, fill=PINK_D + (255,))
    st = st.rotate(-9, expand=True, resample=Image.BICUBIC)
    img.paste(st, (int(540 * K - st.width / 2), int(1250 * K - st.height / 2)), st)
    return img


# ------------------------------------------------------------ 5. decision (line 6)
def f_decision():
    img = canvas()
    text_c(img, 540, 330, "Baking experience", font("Fredoka", 72, "SemiBold"))
    d = ImageDraw.Draw(img)
    card(img, (130, 470, 950, 560), radius=45, fill=WHITE, outline=PINK_L, width=6)
    d.rounded_rectangle(S(142, 482, 182, 548), 33 * K, fill=PINK)
    text_c(img, 540, 590, "0%", font("Fredoka", 230, "Bold"), fill=PINK_D, stroke=10)
    text_c(img, 540, 900, "…but why not", font("Caveat", 120), fill=INK)
    text_c(img, 540, 1030, "give it a shot?", font("Caveat", 120), fill=INK)
    cookie(img, 540, 1430, 210, bite=True, seed=7)
    return img


frames = {"1_hook_on_footage": f_hook, "2_idea": f_idea, "3_market_gap": f_research,
          "4_zero_experience": f_decision, "5_end_card": f_logo}
for name, fn in frames.items():
    finish(fn()).save(os.path.join(OUT, name + ".png"))
    print("wrote", name)
