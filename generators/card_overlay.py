"""
🎨 Compositor de Capas Visuales para Animación 3D en Shorts (100% Contenido Puro)
Genera:
1. hook_top.png  -> Gancho superior anclado en zona segura móvil (sin publicidad)
2. card_float.png -> Carta real del tarot con aura dorada y título para levitación continua
3. card_overlay.png -> Versión combinada compatible hacia atrás
"""

import os
import re
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from config import TEMP_DIR
from generators.tarot_deck import get_real_tarot_card_image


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
    for name, size in [("title", 56), ("badge", 34), ("pill", 26)]:
        for fname in candidates:
            try:
                fonts[name] = ImageFont.truetype(fname, size)
                break
            except Exception:
                pass
        if name not in fonts:
            fonts[name] = ImageFont.load_default()
    return fonts


def create_card_overlay(card_name: str, hook_text: str = "",
                        width: int = 1080, height: int = 1920,
                        output_dir: str = TEMP_DIR) -> str:
    """Crea capas transparentes PNG separadas (hook fijo + carta flotante) y combinada."""
    os.makedirs(output_dir, exist_ok=True)
    hook_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    card_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    fonts = _get_fonts()

    draw_hook = ImageDraw.Draw(hook_layer)
    draw_card = ImageDraw.Draw(card_layer)

    # 1. Hook visual en zona segura superior (y=125..345)
    mx = width // 2
    pill_y1, pill_y2 = 120, 170
    draw_hook.rounded_rectangle(
        [mx - 205, pill_y1, mx + 205, pill_y2],
        radius=25, fill=(185, 15, 25, 235), outline=(255, 215, 0, 240), width=3
    )
    draw_hook.text((mx, (pill_y1 + pill_y2) // 2), "MENSAJE URGENTE", font=fonts["pill"],
                   fill=(255, 255, 255, 255), anchor="mm")

    end_hook_y = 200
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

        y = 200
        for line in lines:
            for sx, sy in [(-4, 4), (4, 4), (0, 5), (-4, -2), (4, -2)]:
                draw_hook.text((mx + sx, y + sy), line.upper(), font=font_t, fill=(0, 0, 0, 255), anchor="mt")
            draw_hook.text((mx, y), line.upper(), font=font_t, fill=(255, 255, 255, 255), anchor="mt")
            bbox = draw_hook.textbbox((mx, y), line.upper(), font=font_t, anchor="mt")
            draw_hook.line([(bbox[0] - 10, bbox[3] + 8), (bbox[2] + 10, bbox[3] + 8)],
                           fill=(255, 215, 0, 235), width=4)
            y += bbox[3] - bbox[1] + 24
        end_hook_y = y

    # 2. Carta real del tarot centrada con aura dorada (zona y=390..1180)
    card_y_start = max(end_hook_y + 38, 385)
    card_path = get_real_tarot_card_image(card_name)
    if card_path and os.path.exists(card_path):
        card = Image.open(card_path).convert("RGBA")

        target_w = int(width * 0.50)
        aspect = card.height / card.width
        target_h = int(target_w * aspect)
        max_h = int(height * 0.43)
        if target_h > max_h:
            target_h = max_h
            target_w = int(target_h / aspect)

        card = card.resize((target_w, target_h), Image.LANCZOS)
        card_rgb = ImageEnhance.Contrast(card.convert("RGB")).enhance(1.22)
        card_rgb = ImageEnhance.Color(card_rgb).enhance(1.30)
        card = Image.merge("RGBA", (*card_rgb.split(), card.split()[3]))

        cx = (width - target_w) // 2
        cy = card_y_start

        # Resplandor dorado místico multicapa
        for off in range(36, 0, -3):
            alpha = int(78 * ((36 - off) / 36) ** 0.65)
            draw_card.rounded_rectangle(
                [cx - off, cy - off, cx + target_w + off, cy + target_h + off],
                radius=26, fill=(255, 215, 0, alpha)
            )

        # Marco dorado con bisel
        draw_card.rounded_rectangle(
            [cx - 10, cy - 10, cx + target_w + 10, cy + target_h + 10],
            radius=18, fill=(12, 6, 22, 235), outline=(255, 215, 0, 255), width=8
        )
        draw_card.rounded_rectangle(
            [cx - 4, cy - 4, cx + target_w + 4, cy + target_h + 4],
            radius=12, outline=(255, 245, 190, 220), width=2
        )

        card_layer.paste(card, (cx, cy), mask=card)

        # Nombre de la carta debajo de la carta (y ~ 1210)
        font_b = fonts["badge"]
        name_y = cy + target_h + 26
        clean_card = _clean_latin(card_name).upper()
        draw_card.line([(mx - 200, name_y - 10), (mx + 200, name_y - 10)], fill=(255, 215, 0, 240), width=3)
        draw_card.text((mx + 2, name_y + 2), f"- {clean_card} -", font=font_b, fill=(0, 0, 0, 255), anchor="mt")
        draw_card.text((mx, name_y), f"- {clean_card} -", font=font_b, fill=(255, 225, 90, 255), anchor="mt")
        draw_card.line([(mx - 200, name_y + 46), (mx + 200, name_y + 46)], fill=(255, 215, 0, 240), width=3)

    hook_file = os.path.join(output_dir, "hook_top.png")
    card_file = os.path.join(output_dir, "card_float.png")
    combined_file = os.path.join(output_dir, "card_overlay.png")

    hook_layer.save(hook_file, "PNG")
    card_layer.save(card_file, "PNG")

    combined = Image.alpha_composite(card_layer, hook_layer)
    combined.save(combined_file, "PNG")
    return combined_file
