"""
🎙️ Generador de Voz Neural Humana y Subtítulos Sincronizados al Milisegundo
Proveedor principal: Edge-TTS Neural (7.2.8+) con WordBoundary exacto.
Respaldo automático: gTTS → espeak-ng.
"""

import asyncio
import os
import random
import re
import subprocess
import time
from mutagen.mp3 import MP3
from config import TEMP_DIR


NEURAL_VOICES = {
    "es": ["es-CO-SalomeNeural", "es-MX-DaliaNeural", "es-AR-ElenaNeural"],
    "en": ["en-US-JennyNeural", "en-US-AriaNeural"],
    "pt": ["pt-BR-FranciscaNeural"],
    "fr": ["fr-FR-DeniseNeural"],
    "it": ["it-IT-ElsaNeural"],
    "de": ["de-DE-KatjaNeural"],
}


def get_audio_duration(audio_path: str) -> float:
    try:
        return float(MP3(audio_path).info.length)
    except Exception:
        return 16.0


def _srt_timecode(seconds: float) -> str:
    """Convierte segundos a formato SRT hh:mm:ss,mmm"""
    seconds = max(0.0, seconds)
    ms = int(round((seconds % 1) * 1000))
    if ms >= 1000:
        seconds += 1
        ms = 0
    s = int(seconds) % 60
    m = int(seconds // 60) % 60
    h = int(seconds // 3600)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _build_srt_from_word_boundaries(word_events: list, srt_path: str, total_duration: float):
    """Construye subtítulos estilo TikTok/Shorts agrupando 2-3 palabras sincronizadas exactamente."""
    if not word_events:
        return False

    GROUP_SIZE = 3
    segments = []
    for i in range(0, len(word_events), GROUP_SIZE):
        chunk = word_events[i:i + GROUP_SIZE]
        text = " ".join(w["text"] for w in chunk).strip().upper()
        t_start = chunk[0]["start"]
        # Extender hasta el inicio del siguiente bloque para evitar parpadeos
        if i + GROUP_SIZE < len(word_events):
            t_end = max(chunk[-1]["end"], word_events[i + GROUP_SIZE]["start"] - 0.02)
        else:
            t_end = max(chunk[-1]["end"], total_duration - 0.05)
        if text and t_end > t_start:
            segments.append((t_start, t_end, text))

    if not segments:
        return False

    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, (t_start, t_end, text) in enumerate(segments, start=1):
            f.write(f"{idx}\n")
            f.write(f"{_srt_timecode(t_start)} --> {_srt_timecode(t_end)}\n")
            f.write(f"{text}\n\n")

    print(f"[SUBTITULOS SYNC] {len(segments)} bloques exactos -> {srt_path}")
    return True


def _generate_srt_from_audio(text: str, audio_path: str, srt_path: str):
    """Fallback de subtítulos estimados proporcionalmente cuando no hay WordBoundary."""
    total_duration = get_audio_duration(audio_path)
    clean_text = re.sub(r"[*_~`#]", "", text).strip()
    words = clean_text.split()
    if not words:
        open(srt_path, "w", encoding="utf-8").close()
        return

    GROUP_SIZE = 3
    segments = [" ".join(words[i:i + GROUP_SIZE]).upper() for i in range(0, len(words), GROUP_SIZE)]
    seg_duration = total_duration / len(segments)

    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, seg in enumerate(segments, start=1):
            t_start = (idx - 1) * seg_duration
            t_end = idx * seg_duration - 0.03
            f.write(f"{idx}\n")
            f.write(f"{_srt_timecode(t_start)} --> {_srt_timecode(t_end)}\n")
            f.write(f"{seg}\n\n")

    print(f"[SUBTITULOS] {len(segments)} segmentos -> {srt_path}")


async def _edge_tts_async(text: str, voice: str, audio_path: str, rate: str = "+12%") -> list:
    import edge_tts

    comm = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch="-2Hz",
        boundary="WordBoundary",
    )
    word_events = []
    with open(audio_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = chunk.get("offset", 0) / 10_000_000.0
                dur_s = chunk.get("duration", 0) / 10_000_000.0
                word_text = (chunk.get("text") or "").strip()
                if word_text:
                    word_events.append({
                        "start": start_s,
                        "end": start_s + max(dur_s, 0.08),
                        "text": word_text,
                    })
    return word_events


def _edge_tts_generate(text: str, lang_code: str, audio_path: str,
                       retries: int = 3, voice_override: str = None,
                       rate: str = "+12%") -> tuple:
    """Genera audio neural con Edge-TTS rotando voces y devuelve (ok, word_events)."""
    pool = list(NEURAL_VOICES.get(lang_code, NEURAL_VOICES["es"]))
    if voice_override and voice_override in pool:
        pool.remove(voice_override)
        pool.insert(0, voice_override)
    else:
        random.shuffle(pool)

    for attempt in range(1, retries + 1):
        voice = pool[(attempt - 1) % len(pool)]
        try:
            word_events = asyncio.run(_edge_tts_async(text, voice, audio_path, rate=rate))
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 2000:
                print(f"[VOZ NEURAL] Edge-TTS ({voice}) OK: {audio_path}")
                return True, word_events
        except Exception as e:
            print(f"[VOZ NEURAL] Intento {attempt} ({voice}) falló: {e}")
            if attempt < retries:
                time.sleep(2)
    return False, []


def _gtts_generate(text: str, lang_code: str, audio_path: str, retries: int = 3) -> bool:
    """Fallback secundario con gTTS."""
    from gtts import gTTS

    for attempt in range(1, retries + 1):
        try:
            tts = gTTS(text=text, lang=lang_code, slow=False)
            tts.save(audio_path)
            print(f"[VOZ FALLBACK] Audio generado con gTTS (intento {attempt}): {audio_path}")
            return True
        except Exception as e:
            print(f"[VOZ FALLBACK] gTTS intento {attempt}/{retries} falló: {e}")
            if attempt < retries:
                time.sleep(3 * attempt)
    return False


def _ffmpeg_tts_fallback(text: str, audio_path: str) -> bool:
    """Último fallback con espeak-ng en Linux."""
    try:
        wav_path = audio_path.replace(".mp3", ".wav")
        res = subprocess.run(
            ["espeak-ng", "-v", "es", "-s", "150", "-w", wav_path, text[:500]],
            capture_output=True,
            timeout=30,
        )
        if res.returncode == 0 and os.path.exists(wav_path):
            subprocess.run(["ffmpeg", "-y", "-i", wav_path, audio_path], capture_output=True)
            return os.path.exists(audio_path)
    except Exception as e:
        print(f"[VOZ] espeak fallback falló: {e}")
    return False


def _master_audio(audio_path: str, lang: str, output_dir: str, adjust_tempo: bool = False):
    """Masterización cálida de estudio para altavoces móviles sin perder sincronía."""
    try:
        mastered_path = os.path.join(output_dir, f"narration_{lang}_master.mp3")
        filter_chain = (
            "atempo=1.15,bass=g=3:f=110,treble=g=2:f=3200,acompressor,volume=1.18"
            if adjust_tempo
            else "bass=g=3:f=110,treble=g=2:f=3200,acompressor,volume=1.18"
        )
        res = subprocess.run(
            ["ffmpeg", "-y", "-i", audio_path, "-filter:a", filter_chain, "-vn", mastered_path],
            capture_output=True,
            timeout=25,
        )
        if res.returncode == 0 and os.path.exists(mastered_path) and os.path.getsize(mastered_path) > 1000:
            os.replace(mastered_path, audio_path)
            print("[VOZ] Audio masterizado con ecualización oracular y compresión.")
    except Exception as e:
        print(f"[VOZ] Aviso masterizando audio: {e}")


def generate_voice(text: str, lang: str = "es", output_dir: str = TEMP_DIR,
                   filename_prefix: str = "narration", voice_override: str = None,
                   rate: str = "+12%") -> tuple:
    """Genera (audio_mp3_path, srt_path) priorizando voz neural Edge-TTS."""
    os.makedirs(output_dir, exist_ok=True)
    clean_lang = lang.lower().strip()[:2]
    lang_code = clean_lang if clean_lang in NEURAL_VOICES else "es"

    audio_path = os.path.join(output_dir, f"{filename_prefix}_{lang}.mp3")
    srt_path = os.path.join(output_dir, f"{filename_prefix}_{lang}.srt")

    clean_spoken = re.sub(r"[🔮✨⚠️🚨⚡️👁️⚖️💔🃏😱👑📩🕯️💫🛡️♈️*_~`#]", "", text).strip()

    print(f"[VOZ] Generando narración neural ({lang_code})...")
    ok, word_events = _edge_tts_generate(
        clean_spoken, lang_code, audio_path,
        voice_override=voice_override, rate=rate
    )
    used_neural = ok

    if not ok:
        print("[VOZ] Edge-TTS no disponible, usando gTTS...")
        ok = _gtts_generate(clean_spoken, lang_code, audio_path)

    if not ok:
        print("[VOZ] gTTS falló, intentando espeak-ng...")
        ok = _ffmpeg_tts_fallback(clean_spoken, audio_path)

    if not ok or not os.path.exists(audio_path):
        raise RuntimeError("[VOZ] No se pudo generar el audio. Todos los proveedores fallaron.")

    _master_audio(audio_path, f"{filename_prefix}_{lang}", output_dir, adjust_tempo=not used_neural)
    total_dur = get_audio_duration(audio_path)

    if used_neural and _build_srt_from_word_boundaries(word_events, srt_path, total_dur):
        return audio_path, srt_path

    _generate_srt_from_audio(clean_spoken, audio_path, srt_path)
    return audio_path, srt_path
