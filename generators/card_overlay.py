"""
🎨 Compositor Visual Multi-Escena (Shorts 9:16 con 3 Actos + Long-Form 16:9)
Genera capas transparentes PNG para Shorts:
1. hook_top.png   -> Gancho superior anclado en zona segura móvil
2. card_back.png  -> Acto 1 (0-3.8s): Reverso místico misterioso generando suspenso
3. card_float.png -> Acto 2 (3.8-10.8s): Carta principal revelada con aura dorada
4. card_climax.png -> Acto 3 (10.8s-fin): Doble carta (principal + confirmación) + CTA comentario
Y escenas horizontales 16:9 (1280x720) para videos largos de horas de reproducción.
"""

import os
import random
import re
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from config import TEMP_DIR
from generators.tarot_deck import get_real_tarot_card_image

THEMES = [
    {"pill_bg": (185, 15, 25, 235), "aura": (255, 215, 0), "badge_txt": "MENSAJE URGENTE"},
    {"pill_bg": (95, 18, 165, 235), "aura": (210, 140, 255), "badge_txt": "SEÑAL DEL TAROT"},
    {"pill_bg": (15, 75, 155, 235), "aura": (110, 220, 255), "badge_txt": "REVELACIÓN HOY"},
]


def _clean_latin(text: str) -> str:
    """Elimina emojis o símbolos que no existen en Arial/DejaVu para evitar cuadros □."""
    return re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑüÜ.,:;!¡?¿()\'\"-]", "", text).strip()


def _get_fonts():
    fonts = {}
    candidates = [
        "arialbd.ttf",
        "DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "arial.ttf",
    ]
    for name, size in [("title", 54), ("badge", 34), ("pill", 26), ("big", 64), ("small", 24)]:
        for fname in candidates:
            try:
                fonts[name] = ImageFont.truetype(fname, size)
                break
            except Exception:
                pass
        if name not in fonts:
            fonts[name] = ImageFont.load_default()
    return fonts


def _load_prepared_card(card_name: str, target_w: int, max_h: int) -> Image.Image:
    card_path = get_real_tarot_card_image(card_name)
    if not card_path or not os.path.exists(card_path):
        return None
    card = Image.open(card_path).convert("RGBA")
    aspect = card.height / card.width
    target_h = int(target_w * aspect)
    if target_h > max_h:
        target_h = max_h
        target_w = int(target_h / aspect)
    card = card.resize((target_w, target_h), Image.LANCZOS)
    card_rgb = ImageEnhance.Contrast(card.convert("RGB")).enhance(1.22)
    card_rgb = ImageEnhance.Color(card_rgb).enhance(1.30)
    return Image.merge("RGBA", (*card_rgb.split(), card.split()[3]))


def _draw_glow_and_frame(draw, cx: int, cy: int, w: int, h: int, aura_rgb=(255, 215, 0)):
    for off in range(32, 0, -4):
        alpha = int(72 * ((32 - off) / 32) ** 0.65)
        draw.rounded_rectangle(
            [cx - off, cy - off, cx + w + off, cy + h + off],
            radius=24, fill=(*aura_rgb, alpha)
        )
    draw.rounded_rectangle(
        [cx - 9, cy - 9, cx + w + 9, cy + h + 9],
        radius=16, fill=(12, 6, 22, 235), outline=(255, 215, 0, 255), width=7
    )
    draw.rounded_rectangle(
        [cx - 3, cy - 3, cx + w + 3, cy + h + 3],
        radius=11, outline=(255, 245, 190, 220), width=2
    )


def create_card_overlay(card_name: str, hook_text: str = "",
                        width: int = 1080, height: int = 1920,
                        output_dir: str = TEMP_DIR,
                        confirm_card: str = None,
                        cta_text: str = "COMENTA PARA SELLAR") -> str:
    """Crea capas transparentes PNG para Shorts con progresión de 3 actos visuales."""
    os.makedirs(output_dir, exist_ok=True)
    theme = random.choice(THEMES)
    aura_rgb = theme["aura"]

    hook_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    back_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    card_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    climax_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    fonts = _get_fonts()
    draw_hook = ImageDraw.Draw(hook_layer)
    draw_back = ImageDraw.Draw(back_layer)
    draw_card = ImageDraw.Draw(card_layer)
    draw_climax = ImageDraw.Draw(climax_layer)

    # 1. Hook visual superior en zona segura móvil
    mx = width // 2
    pill_y1, pill_y2 = 118, 168
    draw_hook.rounded_rectangle(
        [mx - 205, pill_y1, mx + 205, pill_y2],
        radius=25, fill=theme["pill_bg"], outline=(255, 215, 0, 240), width=3
    )
    draw_hook.text((mx, (pill_y1 + pill_y2) // 2), theme["badge_txt"], font=fonts["pill"],
                   fill=(255, 255, 255, 255), anchor="mm")

    end_hook_y = 198
    if hook_text:
        clean = _clean_latin(hook_text)
        font_t = fonts["title"]
        words = clean.split()
        lines, curr = [], ""
        for w in words:
            if len(curr + " " + w) <= 23:
                curr = (curr + " " + w).strip()
            else:
                if curr:
                    lines.append(curr)
                curr = w
        if curr:
            lines.append(curr)
        lines = lines[:2]

        y = 198
        for line in lines:
            for sx, sy in [(-4, 4), (4, 4), (0, 5), (-4, -2), (4, -2)]:
                draw_hook.text((mx + sx, y + sy), line.upper(), font=font_t, fill=(0, 0, 0, 255), anchor="mt")
            draw_hook.text((mx, y), line.upper(), font=font_t, fill=(255, 255, 255, 255), anchor="mt")
            bbox = draw_hook.textbbox((mx, y), line.upper(), font=font_t, anchor="mt")
            draw_hook.line([(bbox[0] - 10, bbox[3] + 8), (bbox[2] + 10, bbox[3] + 8)],
                           fill=(255, 215, 0, 235), width=4)
            y += bbox[3] - bbox[1] + 22
        end_hook_y = y

    card_y_start = max(end_hook_y + 24, 345)
    card = _load_prepared_card(card_name, int(width * 0.46), int(height * 0.39))

    if card is not None:
        tw, th = card.width, card.height
        cx = (width - tw) // 2
        cy = card_y_start

        # ACTO 1: Reverso místico misterioso (0s - 3.8s)
        _draw_glow_and_frame(draw_back, cx, cy, tw, th, aura_rgb=aura_rgb)
        draw_back.rounded_rectangle(
            [cx + 18, cy + 18, cx + tw - 18, cy + th - 18],
            radius=14, fill=(18, 8, 38, 245), outline=(255, 215, 0, 210), width=3
        )
        # Geometría sagrada en el reverso
        rcx, rcy = cx + tw // 2, cy + th // 2
        for rad in (140, 100, 60):
            draw_back.ellipse([rcx - rad, rcy - rad, rcx + rad, rcy + rad],
                              outline=(255, 215, 0, 175), width=2)
        draw_back.text((rcx, rcy - 18), "?", font=fonts["big"], fill=(255, 225, 90, 255), anchor="mm")
        draw_back.text((rcx, rcy + 58), "REVELANDO...", font=fonts["small"],
                       fill=(255, 255, 255, 230), anchor="mm")

        name_y = cy + th + 26
        draw_back.text((mx, name_y), "- ARCANO OCULTO -", font=fonts["badge"],
                       fill=(255, 225, 90, 245), anchor="mt")

        # ACTO 2: Carta principal revelada (3.8s - 10.8s)
        _draw_glow_and_frame(draw_card, cx, cy, tw, th, aura_rgb=aura_rgb)
        card_layer.paste(card, (cx, cy), mask=card)

        clean_card = _clean_latin(card_name).upper()
        draw_card.line([(mx - 210, name_y - 10), (mx + 210, name_y - 10)], fill=(255, 215, 0, 240), width=3)
        draw_card.text((mx + 2, name_y + 2), f"- {clean_card} -", font=fonts["badge"], fill=(0, 0, 0, 255), anchor="mt")
        draw_card.text((mx, name_y), f"- {clean_card} -", font=fonts["badge"], fill=(255, 225, 90, 255), anchor="mt")
        draw_card.line([(mx - 210, name_y + 46), (mx + 210, name_y + 46)], fill=(255, 215, 0, 240), width=3)

        # ACTO 3: Doble carta de confirmación + CTA visual (10.8s - fin)
        sec_name = confirm_card or card_name
        c1 = _load_prepared_card(card_name, int(width * 0.37), int(height * 0.34))
        c2 = _load_prepared_card(sec_name, int(width * 0.37), int(height * 0.34))
        if c1 and c2:
            gap = 46
            total_w2 = c1.width + gap + c2.width
            x1 = (width - total_w2) // 2
            x2 = x1 + c1.width + gap
            y_combo = card_y_start + 35

            _draw_glow_and_frame(draw_climax, x1, y_combo, c1.width, c1.height, aura_rgb=aura_rgb)
            climax_layer.paste(c1, (x1, y_combo), mask=c1)

            _draw_glow_and_frame(draw_climax, x2, y_combo, c2.width, c2.height, aura_rgb=(255, 215, 0))
            climax_layer.paste(c2, (x2, y_combo), mask=c2)

            label_y = y_combo + max(c1.height, c2.height) + 26
            clean_c1 = _clean_latin(card_name).upper()
            clean_c2 = _clean_latin(sec_name).upper()
            draw_climax.text((x1 + c1.width // 2, label_y), clean_c1[:24], font=fonts["small"],
                             fill=(255, 225, 90, 255), anchor="mt")
            draw_climax.text((x2 + c2.width // 2, label_y), clean_c2[:24], font=fonts["small"],
                             fill=(255, 225, 90, 255), anchor="mt")

            cta_y1 = label_y + 52
            cta_y2 = cta_y1 + 54
            clean_cta = _clean_latin(cta_text).upper() or "COMENTA PARA SELLAR"
            draw_climax.rounded_rectangle(
                [mx - 255, cta_y1, mx + 255, cta_y2],
                radius=27, fill=(18, 12, 34, 240), outline=(255, 215, 0, 255), width=3
            )
            draw_climax.text((mx, (cta_y1 + cta_y2) // 2), clean_cta[:28], font=fonts["pill"],
                             fill=(255, 255, 110, 255), anchor="mm")
        else:
            climax_layer = card_layer.copy()

    hook_file = os.path.join(output_dir, "hook_top.png")
    back_file = os.path.join(output_dir, "card_back.png")
    card_file = os.path.join(output_dir, "card_float.png")
    climax_file = os.path.join(output_dir, "card_climax.png")
    combined_file = os.path.join(output_dir, "card_overlay.png")

    hook_layer.save(hook_file, "PNG")
    back_layer.save(back_file, "PNG")
    card_layer.save(card_file, "PNG")
    climax_layer.save(climax_file, "PNG")

    combined = Image.alpha_composite(card_layer, hook_layer)
    combined.save(combined_file, "PNG")
    return combined_file


def create_long_form_scene(section_id: str, label: str, cards: list,
                           width: int = 1280, height: int = 720,
                           output_dir: str = TEMP_DIR) -> str:
    """Crea una escena horizontal 16:9 de alta calidad para cada capítulo del video largo."""
    os.makedirs(output_dir, exist_ok=True)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    fonts = _get_fonts()
    mx = width // 2

    # Encabezado limpio superior
    draw.rounded_rectangle([mx - 220, 22, mx + 220, 62], radius=20,
                           fill=(35, 14, 70, 230), outline=(255, 215, 0, 230), width=2)
    draw.text((mx, 42), "ORACULO DIARIO", font=fonts["small"], fill=(255, 220, 90, 255), anchor="mm")

    clean_label = _clean_latin(label).upper()
    draw.text((mx + 2, 82), clean_label[:48], font=fonts["badge"], fill=(0, 0, 0, 255), anchor="mt")
    draw.text((mx, 80), clean_label[:48], font=fonts["badge"], fill=(255, 255, 255, 255), anchor="mt")

    # Mostrar 3 cartas (intro/outro) o 2 cartas (opción N)
    show_cards = cards[:3] if section_id in ("intro", "outro") else cards[:2]
    loaded = []
    target_w = 230 if len(show_cards) == 3 else 255
    for cname in show_cards:
        cimg = _load_prepared_card(cname, target_w, 420)
        if cimg:
            loaded.append((cname, cimg))

    if loaded:
        gap = 55 if len(loaded) == 3 else 95
        total_w = sum(c.width for _, c in loaded) + gap * (len(loaded) - 1)
        x = (width - total_w) // 2
        y_card = 150
        for i, (cname, cimg) in enumerate(loaded, start=1):
            _draw_glow_and_frame(draw, x, y_card, cimg.width, cimg.height)
            img.paste(cimg, (x, y_card), mask=cimg)
            cap = f"OPCION {i}: {_clean_latin(cname).upper()}" if section_id in ("intro", "outro") else _clean_latin(cname).upper()
            draw.text((x + cimg.width // 2, y_card + cimg.height + 18),
                      cap[:24], font=fonts["small"], fill=(255, 225, 90, 255), anchor="mt")
            x += cimg.width + gap

    # Marco exterior dorado sutil
    draw.rectangle([10, 10, width - 10, height - 10], outline=(255, 215, 0, 140), width=3)

    out_path = os.path.join(output_dir, f"scene_{section_id}.png")
    img.save(out_path, "PNG")
    return out_path
