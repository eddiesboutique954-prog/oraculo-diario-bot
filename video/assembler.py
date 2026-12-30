"""
🎬 Ensamblador de Video Dual: Shorts Virales (3 Actos) + Videos Largos 16:9
Shorts (9:16):
- Acto 1 (0 - 3.6s): Reverso oculto con suspenso + impacto SFX
- Acto 2 (3.6s - fin-4.2s): Revelación de carta principal + campana armónica
- Acto 3 (últimos 4.2s): Doble carta + llamada visual a comentar
Videos Largos (16:9, 8-10 min):
- Lectura interactiva de 3 Opciones con capítulos automáticos para acumular horas de reproducción.
"""

import glob
import os
import random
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


def _format_chapter_ts(seconds: float) -> str:
    total_s = max(0, int(seconds))
    m, s = divmod(total_s, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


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


def _generate_reveal_chime(chime_path: str) -> bool:
    """Sintetiza una campana cristalina suave para el cambio de escena/revelación."""
    try:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "sine=frequency=639:duration=0.9",
            "-filter_complex",
            "[0:a]afade=t=in:st=0:d=0.02,afade=t=out:st=0.08:d=0.82,volume=0.11[c]",
            "-map", "[c]", chime_path
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return res.returncode == 0 and os.path.exists(chime_path)
    except Exception:
        return False


def assemble_dynamic_video(card_overlay_path: str, audio_path: str,
                           script_data: dict, srt_path: str = None,
                           music_path: str = None) -> str:
    lang = script_data.get("lang", "es")
    title = script_data.get("title", "Tarot")
    duration = get_audio_duration_seconds(audio_path)
    total_duration = max(min(duration + 0.6, 58.0), 10.0)

    reveal_t = min(3.6, total_duration * 0.28)
    climax_t = max(reveal_t + 2.5, total_duration - 4.2)

    width = VIDEO_CONFIG["width"]
    height = VIDEO_CONFIG["height"]
    fps = VIDEO_CONFIG["fps"]

    print(f"[VIDEO ANIMADO] Ensamblando Short multi-escena ({total_duration:.1f}s)...")

    motion_bg = generate_cosmic_motion_loop(width, height)

    safe_title = "".join(c for c in title if c.isalnum() or c in " _-")[:30].strip() or "tarot_lectura"
    output_filename = f"short_{lang}_{safe_title.replace(' ', '_')}.mp4"
    output_path = os.path.join(OUTPUT_DIR, output_filename)

    overlay_dir = os.path.dirname(card_overlay_path)
    card_back_path = os.path.join(overlay_dir, "card_back.png")
    card_float_path = os.path.join(overlay_dir, "card_float.png")
    card_climax_path = os.path.join(overlay_dir, "card_climax.png")
    hook_top_path = os.path.join(overlay_dir, "hook_top.png")

    has_3beats = all(
        os.path.exists(p) for p in (card_back_path, card_float_path, card_climax_path, hook_top_path)
    )
    has_split_layers = os.path.exists(card_float_path) and os.path.exists(hook_top_path)

    music = music_path or (MUSIC_PATH if os.path.exists(MUSIC_PATH) else None)
    has_music = bool(music and os.path.exists(music))

    sfx_path = os.path.join(overlay_dir, "intro_sfx.mp3")
    has_sfx = _generate_intro_sfx(sfx_path)

    chime_path = os.path.join(overlay_dir, "reveal_chime.mp3")
    has_chime = has_3beats and _generate_reveal_chime(chime_path)

    sub_filter = ""
    if srt_path and os.path.exists(srt_path):
        escaped_srt = _escape_path_for_ffmpeg(srt_path)
        sub_style = (
            "force_style='Alignment=2,FontSize=15,PrimaryColour=&H0000FFFF,"
            "OutlineColour=&H00000000,BackColour=&H90000000,Bold=1,"
            "MarginV=36,MarginL=18,MarginR=18,Outline=2,Shadow=1'"
        )
        sub_filter = f",subtitles='{escaped_srt}':{sub_style}"

    hue_shift = random.choice([0, 28, -35, 55])

    inputs = ["-stream_loop", "-1", "-i", motion_bg]
    idx = 1

    if has_3beats:
        inputs += ["-loop", "1", "-i", card_back_path]
        back_idx = idx
        idx += 1
        inputs += ["-loop", "1", "-i", card_float_path]
        card_idx = idx
        idx += 1
        inputs += ["-loop", "1", "-i", card_climax_path]
        climax_idx = idx
        idx += 1
        inputs += ["-loop", "1", "-i", hook_top_path]
        hook_idx = idx
        idx += 1
    elif has_split_layers:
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

    chime_idx = None
    if has_chime:
        inputs += ["-i", chime_path]
        chime_idx = idx
        idx += 1

    bg_tint = f",hue=h={hue_shift}" if hue_shift != 0 else ""

    if has_3beats:
        video_filters = (
            f"[0:v]scale={width}:{height},setsar=1,fps={fps}{bg_tint}[bg];"
            f"[{back_idx}:v]scale={width}:{height}[cback];"
            f"[{card_idx}:v]scale={width}:{height}[cmain];"
            f"[{climax_idx}:v]scale={width}:{height}[cclimax];"
            f"[{hook_idx}:v]scale={width}:{height}[hook];"
            f"[bg][cback]overlay=x=0:y='12*sin(2*PI*t/2.4)':enable='lt(t,{reveal_t:.2f})'[v1];"
            f"[v1][cmain]overlay=x=0:y='14*sin(2*PI*t/3.0)':enable='between(t,{reveal_t:.2f},{climax_t:.2f})'[v2];"
            f"[v2][cclimax]overlay=x=0:y='10*sin(2*PI*t/2.8)':enable='gte(t,{climax_t:.2f})'[v3];"
            f"[v3][hook]overlay=0:0{sub_filter}[vid]"
        )
    elif has_split_layers:
        video_filters = (
            f"[0:v]scale={width}:{height},setsar=1,fps={fps}{bg_tint}[bg];"
            f"[{card_idx}:v]scale={width}:{height}[card];"
            f"[{hook_idx}:v]scale={width}:{height}[hook];"
            f"[bg][card]overlay=x=0:y='14*sin(2*PI*t/3.0)'[v1];"
            f"[v1][hook]overlay=0:0{sub_filter}[vid]"
        )
    else:
        video_filters = (
            f"[0:v]scale={width}:{height},setsar=1,fps={fps}{bg_tint}[bg];"
            f"[{card_idx}:v]scale={width}:{height}[fg];"
            f"[bg][fg]overlay=x=0:y='10*sin(2*PI*t/3.0)'{sub_filter}[vid]"
        )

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

    if has_chime:
        delay_ms = int(reveal_t * 1000)
        audio_chains.append(f"[{chime_idx}:a]adelay={delay_ms}|{delay_ms},volume=0.95[rchime]")
        audio_inputs.append("[rchime]")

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


def assemble_long_form_video(section_assets: list, script_data: dict,
                             music_path: str = None) -> str:
    """
    Ensambla un video horizontal 16:9 (1280x720) de 8-10 minutos a partir de capítulos.
    section_assets: [{"id": str, "label": str, "scene_path": str, "audio_path": str}, ...]
    Genera y guarda automáticamente los capítulos exactos en script_data["chapters_text"].
    """
    lang = script_data.get("lang", "es")
    title = script_data.get("title", "Lectura Completa de Tarot")
    safe_title = "".join(c for c in title if c.isalnum() or c in " _-")[:32].strip() or "tarot_largo"
    output_path = os.path.join(OUTPUT_DIR, f"long_{lang}_{safe_title.replace(' ', '_')}.mp4")

    music = music_path or (MUSIC_PATH if os.path.exists(MUSIC_PATH) else None)
    has_music = bool(music and os.path.exists(music))

    part_files = []
    chapters = []
    cursor = 0.0

    bg_16x9 = generate_cosmic_motion_loop(1280, 720, total_frames=60, fps=24)

    print(f"[VIDEO LARGO 16:9] Renderizando {len(section_assets)} capítulos en modo bucle turbo...")

    for i, sec in enumerate(section_assets):
        dur = get_audio_duration_seconds(sec["audio_path"]) + 0.8
        chapters.append(f"{_format_chapter_ts(cursor)} {sec['label']}")
        cursor += dur

        loop_clip = os.path.join(TEMP_DIR, f"long_loop_{i:02d}.mp4")
        # 1) Renderizar un solo ciclo perfecto de 2.5s (60 cuadros) con fondo animado + levitación
        cmd_loop = [
            "ffmpeg", "-y",
            "-i", bg_16x9,
            "-loop", "1", "-framerate", "24", "-i", sec["scene_path"],
            "-filter_complex", "[0:v]scale=1280:720,fps=24[bg];[1:v]scale=1280:720[fg];[bg][fg]overlay=x=0:y='6*sin(2*PI*t/2.5)':shortest=1[vid]",
            "-map", "[vid]",
            "-c:v", "libx264", "-preset", "fast",
            "-pix_fmt", "yuv420p", "-crf", "20", "-g", "30",
            "-t", "2.500",
            loop_clip
        ]
        res_l = subprocess.run(cmd_loop, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res_l.returncode != 0:
            raise RuntimeError(f"Error creando loop capítulo {sec['id']}: {res_l.stderr.decode('utf-8', 'replace')[-300:]}")

        part_path = os.path.join(TEMP_DIR, f"long_part_{i:02d}.mp4")
        # 2) Extender al audio completo con stream-copy instantáneo (-c:v copy)
        cmd_part = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", loop_clip,
            "-i", sec["audio_path"],
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-t", f"{dur:.3f}",
            part_path
        ]
        res = subprocess.run(cmd_part, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res.returncode != 0:
            raise RuntimeError(f"Error ensamblando capítulo {sec['id']}: {res.stderr.decode('utf-8', 'replace')[-300:]}")
        part_files.append(part_path)

    concat_list_path = os.path.join(TEMP_DIR, "long_concat.txt")
    with open(concat_list_path, "w", encoding="utf-8") as f:
        for pf in part_files:
            escaped = os.path.abspath(pf).replace("\\", "/")
            f.write(f"file '{escaped}'\n")

    merged_raw = os.path.join(TEMP_DIR, "long_merged_raw.mp4")
    cmd_concat = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list_path,
        "-c", "copy", merged_raw
    ]
    res_c = subprocess.run(cmd_concat, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res_c.returncode != 0:
        raise RuntimeError(f"Error concatenando capítulos: {res_c.stderr.decode('utf-8', 'replace')[-300:]}")

    if has_music:
        fade_out_st = max(cursor - 3.0, 2.0)
        cmd_mix = [
            "ffmpeg", "-y",
            "-i", merged_raw,
            "-stream_loop", "-1", "-i", music,
            "-filter_complex",
            f"[0:a]volume=1.0[voice];"
            f"[1:a]volume=0.055,afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out_st:.1f}:d=3.0[bgm];"
            f"[voice][bgm]amix=inputs=2:duration=first:normalize=0[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            output_path
        ]
        res_m = subprocess.run(cmd_mix, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res_m.returncode != 0:
            os.replace(merged_raw, output_path)
    else:
        os.replace(merged_raw, output_path)

    script_data["chapters_text"] = "\n".join(chapters)
    script_data["duration_seconds"] = round(cursor, 1)
    print(f"[VIDEO LARGO 16:9] Listo ({cursor / 60:.1f} min): {output_path}")
    return output_path


def assemble_video(image_paths: list, audio_path: str,
                   script_data: dict, srt_path: str = None,
                   music_path: str = None) -> str:
    if image_paths and os.path.exists(image_paths[0]):
        return assemble_dynamic_video(image_paths[0], audio_path, script_data, srt_path, music_path)
    return ""


def cleanup_temp_files(temp_dir: str = TEMP_DIR):
    for pattern in ["*.png", "*.jpg", "*.mp3", "*.txt", "*.srt", "*.mp4"]:
        for f in glob.glob(os.path.join(temp_dir, pattern)):
            try:
                os.remove(f)
            except Exception:
                pass
    print("[LIMPIEZA] Temporales liberados.")
