"""
🎬 Ensamblador de Video Dinámico con Levitación 3D, SFX Místico y Subtítulos Sync
Combina:
1. Fondo en bucle cósmico en movimiento continuo (30fps)
2. Carta real de tarot con levitación sinusoidal suave
3. Hook superior fijo en zona segura móvil (sin publicidad)
4. Subtítulos sincronizados al milisegundo en zona segura móvil
5. Diseño de sonido: impacto subgrave + campana 528Hz al segundo 0 + música ambiental
"""

import os
import glob
import subprocess
from config import VIDEO_CONFIG, OUTPUT_DIR, TEMP_DIR, ASSETS_DIR
from generators.motion_background import generate_cosmic_motion_loop

MUSIC_PATH = os.path.join(ASSETS_DIR, "mystical_bg.mp3")


def get_audio_duration_seconds(audio_path: str) -> float:
    try:
        from mutagen.mp3 import MP3
        return float(MP3(audio_path).info.length)
    except Exception:
        return 16.0


def _escape_path_for_ffmpeg(path: str) -> str:
    p = os.path.abspath(path).replace("\\", "/")
    p = p.replace(":", "\\:")
    return p


def _generate_intro_sfx(sfx_path: str) -> bool:
    """Sintetiza un impacto grave + campana armónica 528Hz al inicio (t=0s)."""
    try:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "sine=frequency=65:duration=0.45",
            "-f", "lavfi", "-i", "sine=frequency=528:duration=1.15",
            "-filter_complex",
            "[0:a]afade=t=out:st=0.04:d=0.4,volume=0.40[thud];"
            "[1:a]afade=t=in:st=0:d=0.02,afade=t=out:st=0.10:d=1.0,volume=0.12[chime];"
            "[thud][chime]amix=inputs=2:duration=longest[sfx]",
            "-map", "[sfx]", sfx_path
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return res.returncode == 0 and os.path.exists(sfx_path)
    except Exception:
        return False


def assemble_dynamic_video(card_overlay_path: str, audio_path: str,
                           script_data: dict, srt_path: str = None,
                           music_path: str = None) -> str:
    lang = script_data.get("lang", "es")
    title = script_data.get("title", "Tarot")
    duration = get_audio_duration_seconds(audio_path)
    total_duration = max(min(duration + 0.6, 58.0), 10.0)

    width = VIDEO_CONFIG["width"]
    height = VIDEO_CONFIG["height"]
    fps = VIDEO_CONFIG["fps"]

    print(f"[VIDEO ANIMADO] Ensamblando Short viral ({total_duration:.1f}s)...")

    motion_bg = generate_cosmic_motion_loop(width, height)

    safe_title = "".join(c for c in title if c.isalnum() or c in " _-")[:30].strip() or "tarot_lectura"
    output_filename = f"short_{lang}_{safe_title.replace(' ', '_')}.mp4"
    output_path = os.path.join(OUTPUT_DIR, output_filename)

    overlay_dir = os.path.dirname(card_overlay_path)
    card_float_path = os.path.join(overlay_dir, "card_float.png")
    hook_top_path = os.path.join(overlay_dir, "hook_top.png")
    has_split_layers = os.path.exists(card_float_path) and os.path.exists(hook_top_path)

    music = music_path or (MUSIC_PATH if os.path.exists(MUSIC_PATH) else None)
    has_music = bool(music and os.path.exists(music))

    sfx_path = os.path.join(overlay_dir, "intro_sfx.mp3")
    has_sfx = _generate_intro_sfx(sfx_path)

    # Subtítulos en zona segura móvil (debajo del nombre de la carta, encima de la UI de YouTube Shorts)
    sub_filter = ""
    if srt_path and os.path.exists(srt_path):
        escaped_srt = _escape_path_for_ffmpeg(srt_path)
        sub_style = (
            "force_style='Alignment=2,FontSize=15,PrimaryColour=&H0000FFFF,"
            "OutlineColour=&H00000000,BackColour=&H90000000,Bold=1,"
            "MarginV=52,MarginL=18,MarginR=18,Outline=2,Shadow=1'"
        )
        sub_filter = f",subtitles='{escaped_srt}':{sub_style}"

    inputs = ["-stream_loop", "-1", "-i", motion_bg]
    idx = 1

    if has_split_layers:
        inputs += ["-loop", "1", "-i", card_float_path]
        card_idx = idx
        idx += 1
        inputs += ["-loop", "1", "-i", hook_top_path]
        hook_idx = idx
        idx += 1
    else:
        inputs += ["-loop", "1", "-i", card_overlay_path]
        card_idx = idx
        hook_idx = None
        idx += 1

    inputs += ["-i", audio_path]
    voice_idx = idx
    idx += 1

    music_idx = None
    if has_music:
        inputs += ["-stream_loop", "-1", "-i", music]
        music_idx = idx
        idx += 1

    sfx_idx = None
    if has_sfx:
        inputs += ["-i", sfx_path]
        sfx_idx = idx
        idx += 1

    # Filtros de video: fondo + levitación de carta + hook superior + subtítulos
    if has_split_layers:
        video_filters = (
            f"[0:v]scale={width}:{height},setsar=1,fps={fps}[bg];"
            f"[{card_idx}:v]scale={width}:{height}[card];"
            f"[{hook_idx}:v]scale={width}:{height}[hook];"
            f"[bg][card]overlay=x=0:y='14*sin(2*PI*t/3.0)'[v1];"
            f"[v1][hook]overlay=0:0{sub_filter}[vid]"
        )
    else:
        video_filters = (
            f"[0:v]scale={width}:{height},setsar=1,fps={fps}[bg];"
            f"[{card_idx}:v]scale={width}:{height}[fg];"
            f"[bg][fg]overlay=x=0:y='10*sin(2*PI*t/3.0)'{sub_filter}[vid]"
        )

    # Mezcla de audio: voz neural + música ambiental + impacto místico al segundo 0
    audio_inputs = ["[voice]"]
    audio_chains = [f"[{voice_idx}:a]volume=1.0[voice]"]

    if has_music:
        fade_out_start = max(total_duration - 1.5, 1.0)
        audio_chains.append(
            f"[{music_idx}:a]volume=0.08,afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start:.1f}:d=1.5[bgm]"
        )
        audio_inputs.append("[bgm]")

    if has_sfx:
        audio_chains.append(f"[{sfx_idx}:a]volume=0.9[sfx]")
        audio_inputs.append("[sfx]")

    if len(audio_inputs) > 1:
        amix_in = "".join(audio_inputs)
        audio_chains.append(
            f"{amix_in}amix=inputs={len(audio_inputs)}:duration=first:normalize=0[aout]"
        )
    else:
        audio_chains = [f"[{voice_idx}:a]volume=1.0[aout]"]

    filter_complex = f"{video_filters};{';'.join(audio_chains)}"

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[vid]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", f"{total_duration:.3f}",
        output_path
    ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        err = res.stderr.decode("utf-8", errors="replace")
        print(f"[FFMPEG ERR] {err[-400:]}")
        cmd_fallback = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", motion_bg,
            "-loop", "1", "-i", card_overlay_path,
            "-i", audio_path,
            "-filter_complex", f"[0:v]scale={width}:{height}[bg];[bg][1:v]overlay=0:0[vid]",
            "-map", "[vid]",
            "-map", "2:a",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total_duration:.3f}",
            output_path
        ]
        subprocess.run(cmd_fallback, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    print(f"[VIDEO ANIMADO] Listo: {output_path}")
    return output_path


def assemble_video(image_paths: list, audio_path: str,
                   script_data: dict, srt_path: str = None,
                   music_path: str = None) -> str:
    if image_paths and os.path.exists(image_paths[0]):
        return assemble_dynamic_video(image_paths[0], audio_path, script_data, srt_path, music_path)
    return ""


def cleanup_temp_files(temp_dir: str = TEMP_DIR):
    for pattern in ["*.png", "*.jpg", "*.mp3", "*.txt", "*.srt"]:
        for f in glob.glob(os.path.join(temp_dir, pattern)):
            try:
                os.remove(f)
            except Exception:
                pass
    print("[LIMPIEZA] Temporales liberados.")
