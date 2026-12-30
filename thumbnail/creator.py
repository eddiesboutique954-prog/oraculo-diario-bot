"""
🖼️ Miniaturas Virales de Alto CTR (Click-Through Rate) Nivel Estudio
Diseñadas para generar clics inmediatos en Browse/Suggested y Móvil:
- Nebulosa volumétrica + rayos de luz radiales (sunburst) detrás de las cartas
- Tipografía gigante de máximo 2-4 palabras completas (CERO frases cortadas)
- Abanico 3D de cartas reales inclinadas con aura neón/dorada y sombras profundas
- Insignias numeradas (1, 2, 3) y flecha llamativa fuera de la zona del reloj de YouTube
"""

import math
import os
import random
import re
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from config import THUMBNAIL_CONFIG, OUTPUT_DIR
from generators.tarot_deck import get_real_tarot_card_image

ZODIAC_UPPER = [
    "ARIES", "TAURO", "GÉMINIS", "GEMINIS", "CÁNCER", "CANCER", "LEO", "VIRGO",
    "LIBRA", "ESCORPIO", "SAGITARIO", "CAPRICORNIO", "ACUARIO", "PISCIS"
]


def _load_font(size: int):
    for fname in (
        "arialbd.ttf",
        "DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "arial.ttf",
    ):
        try:
            return ImageFont.truetype(fname, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _build_thumb_backdrop(width: int, height: int, seed: int = 19) -> Image.Image:
    """Fondo dramático púrpura-obsidiana con rayos radiales y foco dorado detrás de las cartas."""
    sw, sh = width // 4, height // 4
    y_grid, x_grid = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = x_grid / sw
    ny = y_grid / sh

    # Centro focal de las cartas (derecha)
    cx_r, cy_r = 0.72, 0.46
    dx_r = (nx - cx_r) * 1.45
    dy_r = (ny - cy_r) * 1.10
    dist_r = np.sqrt(dx_r * dx_r + dy_r * dy_r)
    spot_right = np.exp(-(dist_r * dist_r) * 3.4)

    # Rayos radiales cinematográficos (sunburst) emanando desde las cartas
    theta = np.arctan2(ny - cy_r, nx - cx_r)
    rays = np.power(np.clip(0.5 + 0.5 * np.sin(theta * 12.0), 0.0, 1.0), 2.5)
    ray_mask = rays * np.exp(-dist_r * 1.35) * 0.45

    # Halo carmesí/púrpura detrás del texto (izquierda)
    dx_l = (nx - 0.22) * 1.15
    dy_l = (ny - 0.48) * 1.10
    spot_left = np.exp(-(dx_l * dx_l + dy_l * dy_l) * 2.5)

    r = np.clip(10 + 108 * spot_right + 125 * ray_mask + 64 * spot_left, 0, 255)
    g = np.clip(3 + 52 * spot_right + 72 * ray_mask + 8 * spot_left, 0, 255)
    b = np.clip(22 + 26 * spot_right + 28 * ray_mask + 102 * spot_left, 0, 255)

    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    bg = Image.fromarray(arr, mode="RGB").resize((width, height), Image.BICUBIC)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=10)).convert("RGBA")

    # Destellos bokeh dorados y púrpuras
    bokeh = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    rng = random.Random(seed)
    for _ in range(70):
        bx = rng.randint(30, width - 30)
        by = rng.randint(25, height - 25)
        rad = rng.choices([3, 5, 9, 15], weights=[42, 32, 18, 8])[0]
        alpha = rng.randint(70, 185)
        col = rng.choice([(255, 220, 70, alpha), (225, 145, 255, alpha), (255, 245, 200, alpha)])
        bd.ellipse([bx - rad, by - rad, bx + rad, by + rad], fill=col)
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(radius=2))
    return Image.alpha_composite(bg, bokeh)


def _extract_ctr_copy(title: str, video_format: str = "short") -> tuple:
    """Devuelve (badge, line1_white, line2_gold, sub_callout) completos y de altísimo CTR."""
    t = title.upper()
    detected_sign = next((s for s in ZODIAC_UPPER if s in t), None)

    if video_format == "long" or "ELIGE" in t:
        return random.choice([
            ("TAROT INTERACTIVO", "ELIGE", "1 CARTA", "QUÉ SIENTE POR TI HOY"),
            ("LECTURA COMPLETA", "¿CUÁL", "ELIGES?", "VERDAD OCULTA Y DESTINO"),
        ])

    if any(k in t for k in ("MENTIRA", "TRAICIÓN", "TRAICION", "FINGE", "ESPALDAS")):
        return ("ALERTA URGENTE", "DESTAPA", "LA MENTIRA", "ALGUIEN TE ENGAÑA HOY")

    if any(k in t for k in ("KARMA", "JUGÓ", "JUGO", "DAÑÓ", "DANO", "PERDÓN", "PERDON")):
        return ("JUSTICIA DIVINA", "SU KARMA", "YA EMPEZÓ", "VUELVE ARREPENTIDO")

    if any(k in t for k in ("INICIAL", "SILENCIO", "OLVIDARTE", "PERFIL", "FOTOS", "MENSAJE INESPERADO")):
        return ("AMOR OCULTO", "ROMPE EL", "SILENCIO", "NO PUEDE OLVIDARTE")

    if any(k in t for k in ("SEÑAL", "SENAL", "COINCIDENCIA", "DUDA", "INTUICIÓN", "INTUICION")):
        return ("NO DESLICES", "TU SEÑAL", "DE HOY", "RESPUESTA DEL UNIVERSO")

    if detected_sign:
        return (f"ALERTA {detected_sign}", "NO IGNORES", "ESTE GIRO", "LO QUE VIENE EN 24H")

    return ("MENSAJE URGENTE", "REVELACIÓN", "INMEDIATA", "MIRA ANTES DE DORMIR")


def _prepare_tilted_card(card_name: str, target_h: int, angle: float,
                         badge_num: int = None, mystery_blur: bool = False) -> Image.Image:
    """Prepara carta real con marco dorado, resplandor intenso y rotación suave."""
    cpath = get_real_tarot_card_image(card_name)
    if not cpath or not os.path.exists(cpath):
        return None
    raw = Image.open(cpath).convert("RGBA")
    tw = int(target_h * (raw.width / raw.height))
    raw = raw.resize((tw, target_h), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(raw.convert("RGB")).enhance(1.30)
    rgb = ImageEnhance.Color(rgb).enhance(1.38)
    raw = Image.merge("RGBA", (*rgb.split(), raw.split()[3]))

    pad = 26
    cw, ch = tw + pad * 2, target_h + pad * 2
    card_box = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card_box)

    # Aura dorada intensa para destacar en feed móvil
    for off in range(22, 0, -3):
        a = int(105 * (1 - off / 22))
        d.rounded_rectangle([pad - off, pad - off, pad + tw + off, pad + target_h + off],
                            radius=18, fill=(255, 205, 40, a))
    # Marco dorado grueso
    d.rounded_rectangle([pad - 6, pad - 6, pad + tw + 6, pad + target_h + 6],
                        radius=14, fill=(14, 7, 28, 255), outline=(255, 220, 50, 255), width=7)
    card_box.paste(raw, (pad, pad), mask=raw)

    # Sello "?" misterioso en cartas de suspenso
    if mystery_blur:
        overlay = Image.new("RGBA", card_box.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        r_m = 46
        mx_c, my_c = cw // 2, ch // 2
        od.ellipse([mx_c - r_m, my_c - r_m, mx_c + r_m, my_c + r_m],
                   fill=(18, 6, 36, 225), outline=(255, 220, 50, 255), width=4)
        od.text((mx_c, my_c), "?", font=_load_font(58), fill=(255, 225, 60, 255), anchor="mm")
        card_box = Image.alpha_composite(card_box, overlay)
        d = ImageDraw.Draw(card_box)

    # Insignia numerada (1, 2, 3) más arriba del borde para evitar el reloj de duración de YouTube
    if badge_num is not None:
        r = 34
        bx, by = cw // 2, ch - pad - 42
        d.ellipse([bx - r - 4, by - r - 4, bx + r + 4, by + r + 4], fill=(0, 0, 0, 230))
        d.ellipse([bx - r, by - r, bx + r, by + r],
                  fill=(225, 18, 35, 255), outline=(255, 225, 60, 255), width=4)
        d.text((bx, by), str(badge_num), font=_load_font(42), fill=(255, 255, 255, 255), anchor="mm")

    return card_box.rotate(angle, resample=Image.BICUBIC, expand=True)


def _paste_with_shadow(base: Image.Image, fg: Image.Image, x: int, y: int):
    alpha = fg.split()[3]
    shadow = Image.new("RGBA", fg.size, (0, 0, 0, 225))
    shadow.putalpha(alpha.point(lambda p: int(p * 0.82)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=11))
    base.paste(shadow, (x + 12, y + 14), mask=shadow)
    base.paste(fg, (x, y), mask=fg)


def _draw_stroked_text(draw, xy, text, font, fill, stroke_fill=(0, 0, 0, 255), stroke_w=8):
    x, y = xy
    for ox in range(-stroke_w, stroke_w + 1, 2):
        for oy in range(-stroke_w, stroke_w + 1, 2):
            if ox != 0 or oy != 0:
                draw.text((x + ox, y + oy), text, font=font, fill=stroke_fill, anchor="lt")
    draw.text((x, y), text, font=font, fill=fill, anchor="lt")


def create_tarot_thumbnail(title: str, lang: str = "es",
                           card_name: str = "La Muerte",
                           bg_image_path: str = None,
                           cards: list = None,
                           video_format: str = "short") -> str:
    width = THUMBNAIL_CONFIG["width"]
    height = THUMBNAIL_CONFIG["height"]

    canvas = _build_thumb_backdrop(width, height, seed=abs(hash(title)) % 10000)

    # ── Cartas en abanico 3D en la mitad derecha ───────────────────────────
    card_list = list(cards) if cards else [card_name]
    if video_format == "long" and len(card_list) >= 3:
        c1 = _prepare_tilted_card(card_list[0], 395, 8, badge_num=1)
        c3 = _prepare_tilted_card(card_list[2], 395, -8, badge_num=3)
        c2 = _prepare_tilted_card(card_list[1], 435, 0, badge_num=2)
        if c1:
            _paste_with_shadow(canvas, c1, 555, 145)
        if c3:
            _paste_with_shadow(canvas, c3, 940, 145)
        if c2:
            _paste_with_shadow(canvas, c2, 740, 88)
    else:
        sec_card = card_list[1] if len(card_list) > 1 else card_name
        c_back = _prepare_tilted_card(sec_card, 435, 9, mystery_blur=True)
        c_front = _prepare_tilted_card(card_list[0], 505, -6)
        if c_back:
            _paste_with_shadow(canvas, c_back, 890, 118)
        if c_front:
            _paste_with_shadow(canvas, c_front, 670, 68)

    draw = ImageDraw.Draw(canvas)

    # ── Flecha roja/dorada brillante apuntando a las cartas ────────────────
    arrow_pts = [(542, 415), (618, 415), (618, 386), (670, 432), (618, 478), (618, 449), (542, 449)]
    draw.polygon([(px + 5, py + 5) for px, py in arrow_pts], fill=(0, 0, 0, 220))
    draw.polygon(arrow_pts, fill=(255, 35, 35, 255), outline=(255, 230, 80, 255))

    # ── Bloque tipográfico gigante izquierda (CTR máximo en móvil y TV) ────
    badge_txt, line1, line2, sub_callout = _extract_ctr_copy(title, video_format=video_format)

    font_badge = _load_font(30)
    max_chars = max(len(line1), len(line2))
    font_size = 110 if max_chars <= 9 else (94 if max_chars <= 11 else 80)
    font_big = _load_font(font_size)
    font_sub = _load_font(32)

    # Píldora roja brillante de urgencia
    draw.rounded_rectangle([42, 42, 470, 102], radius=15,
                           fill=(220, 18, 30, 255), outline=(255, 220, 60, 255), width=3)
    draw.text((256, 72), badge_txt, font=font_badge, fill=(255, 255, 255, 255), anchor="mm")

    # Dos líneas gigantes de altísimo contraste (Blanco + Amarillo Eléctrico)
    _draw_stroked_text(draw, (42, 148), line1, font_big, fill=(255, 255, 255, 255), stroke_w=8)
    _draw_stroked_text(draw, (42, 278), line2, font_big, fill=(255, 230, 30, 255), stroke_w=8)

    # Franja inferior de gancho psicológico
    draw.rounded_rectangle([42, 572, 558, 646], radius=15,
                           fill=(18, 7, 40, 242), outline=(255, 220, 60, 255), width=3)
    draw.text((300, 609), sub_callout, font=font_sub, fill=(255, 238, 130, 255), anchor="mm")

    # Marco exterior dorado
    draw.rectangle([6, 6, width - 6, height - 6], outline=(255, 215, 50, 220), width=4)

    output_path = os.path.join(OUTPUT_DIR, f"thumbnail_{lang}.jpg")
    canvas.convert("RGB").save(output_path, "JPEG", quality=96)
    print(f"[MINIATURA ALTO CTR] Miniatura creada: {output_path}")
    return output_path
