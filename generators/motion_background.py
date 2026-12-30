"""
✨ Generador de Fondos Cósmicos Volumétricos de Nivel Cinematográfico (9:16 y 16:9)
Usa NumPy + GaussianBlur para nebulosas suaves reales (cero óvalos duros) y
partículas bokeh doradas/estelares en bucle perfecto de 60 cuadros a 30 fps.
"""

import math
import os
import random
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from config import ASSETS_DIR, TEMP_DIR

LOOP_VERTICAL_PATH = os.path.join(ASSETS_DIR, "cosmic_motion_v2.mp4")
LOOP_HORIZONTAL_PATH = os.path.join(ASSETS_DIR, "cosmic_motion_16x9.mp4")


def _build_nebula_base(width: int, height: int, seed: int = 77) -> Image.Image:
    """Crea una nebulosa cósmica suave sin bordes duros usando mallas NumPy + blur."""
    rng = np.random.default_rng(seed)
    # Trabajar a baja resolución para difuminado rápido y gradiente ultra sedoso
    sw, sh = max(160, width // 6), max(160, height // 6)
    y_grid, x_grid = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = (x_grid - sw * 0.5) / (sw * 0.5)
    ny = (y_grid - sh * 0.48) / (sh * 0.5)
    dist = np.sqrt(nx * nx + ny * ny)

    # Nubes orgánicas suaves
    wave1 = np.sin(nx * 2.3 + ny * 1.7) * 0.5 + 0.5
    wave2 = np.cos(nx * 1.5 - ny * 2.6 + 0.8) * 0.5 + 0.5
    core_glow = np.exp(-dist * dist * 1.45)
    outer_vignette = np.clip(1.15 - dist * 0.65, 0.15, 1.0)

    r = np.clip((7 + 44 * core_glow * wave1 + 18 * wave2) * outer_vignette, 0, 255)
    g = np.clip((3 + 12 * core_glow * wave2 + 6 * wave1) * outer_vignette, 0, 255)
    b = np.clip((18 + 78 * core_glow + 32 * wave1) * outer_vignette, 0, 255)

    # Sutil toque dorado cálido en el centro donde flota la carta
    gold_spot = np.exp(-((nx * 1.1) ** 2 + (ny * 1.2) ** 2) * 3.2)
    r = np.clip(r + 38 * gold_spot, 0, 255)
    g = np.clip(g + 22 * gold_spot, 0, 255)
    b = np.clip(b + 8 * gold_spot, 0, 255)

    # Micro ruido para evitar banding en compresión H.264
    noise = rng.normal(0, 1.2, (sh, sw))
    arr = np.stack([
        np.clip(r + noise, 0, 255),
        np.clip(g + noise, 0, 255),
        np.clip(b + noise, 0, 255),
    ], axis=-1).astype(np.uint8)

    base = Image.fromarray(arr, mode="RGB").resize((width, height), Image.BICUBIC)
    return base.filter(ImageFilter.GaussianBlur(radius=18))


def _render_cosmic_loop(out_path: str, width: int, height: int,
                        total_frames: int = 60, fps: int = 30) -> str:
    if os.path.exists(out_path) and os.path.getsize(out_path) > 80000:
        return out_path

    print(f"[MOTION] Renderizando nebulosa cinematográfica {width}x{height}...")
    frames_dir = os.path.join(TEMP_DIR, f"motion_{width}x{height}")
    os.makedirs(frames_dir, exist_ok=True)

    base_nebula = _build_nebula_base(width, height)

    random.seed(42)
    particles = []
    count = 130 if width < height else 110
    for _ in range(count):
        particles.append({
            "base_x": random.randint(30, width - 30),
            "base_y": random.randint(30, height - 30),
            "speed": random.choice([1, 1, 2]),
            "radius": random.uniform(35, 130),
            "phase": random.uniform(0, 2 * math.pi),
            "size": random.choices([2, 3, 5, 8], weights=[48, 30, 16, 6])[0],
            "color": random.choice([
                (255, 220, 110),
                (215, 165, 255),
                (170, 225, 255),
                (255, 245, 220),
            ]),
        })

    for frame_idx in range(total_frames):
        t = frame_idx / total_frames
        angle = t * 2 * math.pi

        # Respiración luminosa sutil de la nebulosa
        pulse = 1.0 + 0.08 * math.sin(angle)
        frame = base_nebula.copy()
        if abs(pulse - 1.0) > 0.01:
            arr = np.clip(np.asarray(frame, dtype=np.float32) * pulse, 0, 255).astype(np.uint8)
            frame = Image.fromarray(arr, mode="RGB")

        bokeh_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(bokeh_layer)

        for p in particles:
            orbit = p["phase"] + angle * p["speed"]
            px = int((p["base_x"] + p["radius"] * math.cos(orbit)) % width)
            py = int((p["base_y"] + (p["radius"] * 0.45) * math.sin(orbit)) % height)
            sz = p["size"]
            alpha = int(110 + 125 * (0.5 + 0.5 * math.sin(orbit * 2)))
            col = (*p["color"], alpha)
            bdraw.ellipse([px - sz, py - sz, px + sz, py + sz], fill=col)
            if sz >= 5:
                soft_col = (*p["color"], alpha // 3)
                bdraw.ellipse([px - sz * 2, py - sz * 2, px + sz * 2, py + sz * 2], fill=soft_col)

        composed = Image.alpha_composite(frame.convert("RGBA"), bokeh_layer).convert("RGB")
        composed.save(os.path.join(frames_dir, f"frame_{frame_idx:04d}.png"))

    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "fast",
        out_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"Error generando loop cósmico: {res.stderr.decode('utf-8', 'replace')[-300:]}")

    for f in os.listdir(frames_dir):
        try:
            os.remove(os.path.join(frames_dir, f))
        except Exception:
            pass

    print(f"[MOTION] Bucle cinematográfico listo: {out_path}")
    return out_path


def generate_cosmic_motion_loop(width: int = 1080, height: int = 1920,
                                total_frames: int = 60, fps: int = 30) -> str:
    """Devuelve el bucle cósmico vertical (9:16) o horizontal (16:9)."""
    if width > height:
        return _render_cosmic_loop(LOOP_HORIZONTAL_PATH, width, height, total_frames=60, fps=24)
    return _render_cosmic_loop(LOOP_VERTICAL_PATH, width, height, total_frames=total_frames, fps=fps)
