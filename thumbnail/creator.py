"""
🖼️ Miniaturas de Alto CTR (Click-Through Rate) Nivel Estudio
Diseñadas para generar clics inmediatos en Browse/Suggested y Móvil:
- Nebulosa volumétrica iluminada + destellos bokeh dorados (NumPy + GaussianBlur)
- Máximo 3-4 palabras gigantes de alto contraste (cero títulos cortados)
- Abanico 3D de cartas reales inclinadas con sombras profundas y resplandor dorado
- Insignias numeradas (1, 2, 3) y flecha visual en lecturas interactivas largas
"""

import math
import os
import random
import re
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from config import THUMBNAIL_CONFIG, OUTPUT_DIR
from generators.tarot_deck import get_real_tarot_card_image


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
    """Fondo dramático púrpura-obsidiana con foco dorado hacia las cartas (derecha)."""
    sw, sh = width // 4, height // 4
    y_grid, x_grid = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = x_grid / sw
    ny = y_grid / sh

    # Spotlight dorado detrás del abanico de cartas (x ~ 0.72, y ~ 0.50)
    dx_r = (nx - 0.73) * 1.4
    dy_r = (ny - 0.50) * 1.1
    spot_right = np.exp(-(dx_r * dx_r + dy_r * dy_r) * 3.6)

    # Halo púrpura/carmesí detrás del texto (x ~ 0.25, y ~ 0.50)
    dx_l = (nx - 0.22) * 1.2
    dy_l = (ny - 0.50) * 1.1
    spot_left = np.exp(-(dx_l * dx_l + dy_l * dy_l) * 2.8)

    r = np.clip(10 + 92 * spot_right + 52 * spot_left, 0, 255)
    g = np.clip(4 + 46 * spot_right + 8 * spot_left, 0, 255)
    b = np.clip(22 + 24 * spot_right + 92 * spot_left, 0, 255)

    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    bg = Image.fromarray(arr, mode="RGB").resize((width, height), Image.BICUBIC)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=14)).convert("RGBA")

    # Bokeh dorado suave
    bokeh = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    rng = random.Random(seed)
    for _ in range(55):
        bx = rng.randint(40, width - 40)
        by = rng.randint(30, height - 30)
        rad = rng.choices([3, 5, 9, 14], weights=[45, 30, 18, 7])[0]
        alpha = rng.randint(55, 165)
        col = rng.choice([(255, 215, 70, alpha), (220, 150, 255, alpha), (255, 245, 200, alpha)])
        bd.ellipse([bx - rad, by - rad, bx + rad, by + rad], fill=col)
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(radius=2))
    return Image.alpha_composite(bg, bokeh)


def _extract_ctr_copy(title: str, video_format: str = "short") -> tuple:
    """Devuelve (badge, line1_white, line2_gold, sub_callout) cortos y explosivos."""
    t = title.upper()
    if video_format == "long" or "ELIGE" in t:
        return ("TAROT INTERACTIVO", "ELIGE", "1 CARTA", "VERDAD OCULTA Y DESTINO")
    if any(k in t for k in ("MENTIRA", "TRAICIÓN", "TRAICION", "FINGE", "ESPALDAS")):
        return ("ALERTA URGENTE", "DESTAPA", "LA MENTIRA", "MIRA QUIÉN TE ENGAÑA")
    if any(k in t for k in ("KARMA", "JUGÓ", "JUGO", "DAÑÓ", "DANO", "PERDÓN", "PERDON")):
        return ("JUSTICIA DIVINA", "SU KARMA", "YA EMPEZÓ", "VUELVE ARREPENTIDO")
    if any(k in t for k in ("INICIAL", "SILENCIO", "OLVIDARTE", "PERFIL", "FOTOS")):
        return ("MENSAJE OCULTO", "ROMPE EL", "SILENCIO", "TE PIENSA ESTA NOCHE")
    if any(k in t for k in ("SEÑAL", "SENAL", "COINCIDENCIA", "DUDA", "INTUICIÓN")):
        return ("NO DESLICES", "TU SEÑAL", "DE HOY", "RESPUESTA INMEDIATA")

    # Fallback genérico limpio de máximo 4 palabras sin cortar
    clean = re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑüÜ]", "", t).replace("SHORTS", "").strip()
    words = [w for w in clean.split() if len(w) > 1][:4]
    l1 = " ".join(words[:2]) if words else "MENSAJE"
    l2 = " ".join(words[2:4]) if len(words) > 2 else "URGENTE"
    return ("MENSAJE URGENTE", l1, l2, "REVELACIÓN DEL TAROT")


def _prepare_tilted_card(card_name: str, target_h: int, angle: float,
                         badge_num: int = None) -> Image.Image:
    """Prepara carta real con marco dorado, sombra y rotación suave."""
    cpath = get_real_tarot_card_image(card_name)
    if not cpath or not os.path.exists(cpath):
        return None
    raw = Image.open(cpath).convert("RGBA")
    tw = int(target_h * (raw.width / raw.height))
    raw = raw.resize((tw, target_h), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(raw.convert("RGB")).enhance(1.26)
    rgb = ImageEnhance.Color(rgb).enhance(1.35)
    raw = Image.merge("RGBA", (*rgb.split(), raw.split()[3]))

    pad = 22
    cw, ch = tw + pad * 2, target_h + pad * 2
    card_box = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card_box)

    # Resplandor dorado multicapa
    for off in range(18, 0, -3):
        a = int(85 * (1 - off / 18))
        d.rounded_rectangle([pad - off, pad - off, pad + tw + off, pad + target_h + off],
                            radius=18, fill=(255, 200, 30, a))
    # Marco dorado grueso
    d.rounded_rectangle([pad - 6, pad - 6, pad + tw + 6, pad + target_h + 6],
                        radius=14, fill=(14, 7, 28, 255), outline=(255, 215, 40, 255), width=6)
    card_box.paste(raw, (pad, pad), mask=raw)

    # Insignia numerada (1, 2, 3) para "Elige una Carta"
    if badge_num is not None:
        r = 34
        bx, by = cw // 2, ch - pad - 18
        d.ellipse([bx - r - 4, by - r - 4, bx + r + 4, by + r + 4], fill=(0, 0, 0, 220))
        d.ellipse([bx - r, by - r, bx + r, by + r],
                  fill=(220, 20, 35, 255), outline=(255, 220, 60, 255), width=4)
        fnum = _load_font(42)
        d.text((bx, by), str(badge_num), font=fnum, fill=(255, 255, 255, 255), anchor="mm")

    return card_box.rotate(angle, resample=Image.BICUBIC, expand=True)


def _paste_with_shadow(base: Image.Image, fg: Image.Image, x: int, y: int):
    alpha = fg.split()[3]
    shadow = Image.new("RGBA", fg.size, (0, 0, 0, 210))
    shadow.putalpha(alpha.point(lambda p: int(p * 0.78)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=10))
    base.paste(shadow, (x + 12, y + 14), mask=shadow)
    base.paste(fg, (x, y), mask=fg)


def _draw_stroked_text(draw, xy, text, font, fill, stroke_fill=(0, 0, 0, 255), stroke_w=6):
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
        # 3 cartas numeradas (Elige una Carta)
        c1 = _prepare_tilted_card(card_list[0], 395, 8, badge_num=1)
        c3 = _prepare_tilted_card(card_list[2], 395, -8, badge_num=3)
        c2 = _prepare_tilted_card(card_list[1], 430, 0, badge_num=2)
        if c1:
            _paste_with_shadow(canvas, c1, 560, 185)
        if c3:
            _paste_with_shadow(canvas, c3, 945, 185)
        if c2:
            _paste_with_shadow(canvas, c2, 745, 120)
    else:
        # 2 cartas dramáticas en diagonal para Shorts / lectura directa
        sec_card = card_list[1] if len(card_list) > 1 else card_name
        c_back = _prepare_tilted_card(sec_card, 435, 9)
        c_front = _prepare_tilted_card(card_list[0], 505, -6)
        if c_back:
            _paste_with_shadow(canvas, c_back, 895, 130)
        if c_front:
            _paste_with_shadow(canvas, c_front, 675, 78)

    draw = ImageDraw.Draw(canvas)

    # ── Flecha visual brillante apuntando hacia la carta principal ─────────
    arrow_pts = [(545, 425), (618, 425), (618, 398), (668, 442), (618, 486), (618, 459), (545, 459)]
    draw.polygon([(px + 4, py + 4) for px, py in arrow_pts], fill=(0, 0, 0, 210))
    draw.polygon(arrow_pts, fill=(255, 45, 45, 255), outline=(255, 225, 70, 255))

    # ── Bloque tipográfico gigante izquierda (3-4 palabras de máximo CTR) ───
    badge_txt, line1, line2, sub_callout = _extract_ctr_copy(title, video_format=video_format)

    font_badge = _load_font(30)
    font_big = _load_font(104 if max(len(line1), len(line2)) <= 10 else 86)
    font_sub = _load_font(34)

    # Píldora roja/dorada de urgencia arriba izquierda
    draw.rounded_rectangle([44, 44, 465, 102], radius=14,
                           fill=(215, 18, 28, 255), outline=(255, 215, 50, 255), width=3)
    draw.text((254, 73), badge_txt, font=font_badge, fill=(255, 255, 255, 255), anchor="mm")

    # Dos líneas gigantes: blanco puro + amarillo eléctrico
    _draw_stroked_text(draw, (46, 150), line1, font_big, fill=(255, 255, 255, 255), stroke_w=7)
    _draw_stroked_text(draw, (46, 275), line2, font_big, fill=(255, 225, 35, 255), stroke_w=7)

    # Franja inferior de alto contraste
    draw.rounded_rectangle([44, 575, 560, 648], radius=14,
                           fill=(20, 8, 42, 235), outline=(255, 215, 50, 255), width=3)
    draw.text((302, 611), sub_callout, font=font_sub, fill=(255, 235, 120, 255), anchor="mm")

    # Marco exterior dorado sutil
    draw.rectangle([6, 6, width - 6, height - 6], outline=(255, 215, 50, 210), width=4)

    output_path = os.path.join(OUTPUT_DIR, f"thumbnail_{lang}.jpg")
    canvas.convert("RGB").save(output_path, "JPEG", quality=96)
    print(f"[MINIATURA ALTO CTR] Miniatura creada: {output_path}")
    return output_path
