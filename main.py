"""
🚀 Orquestador Principal — Oráculo Diario Bot v5 (Shorts Virales + Videos Largos 16:9)
"""

import sys
import os
import time
import argparse
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import ACTIVE_LANGUAGES
from generators.script_generator import generate_script
from generators.card_overlay import create_card_overlay, create_long_form_scene
from generators.voice_generator import generate_voice
from thumbnail.creator import create_tarot_thumbnail
from video.assembler import (
    assemble_dynamic_video,
    assemble_long_form_video,
    cleanup_temp_files,
)


def check_recent_upload_cooldown(min_minutes=45) -> bool:
    """
    Verifica si se ha subido un video recientemente para evitar publicaciones duplicadas
    provocadas por retrasos en los crons de GitHub Actions (cuesta solo 2 unidades de cuota).
    """
    try:
        from youtube.uploader import get_youtube_service
        from datetime import timezone
        yt = get_youtube_service()
        ch = yt.channels().list(part='contentDetails', mine=True).execute()
        uploads_id = ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        pl = yt.playlistItems().list(part='snippet', playlistId=uploads_id, maxResults=1).execute()
        items = pl.get('items', [])
        if items:
            pub_str = items[0]['snippet']['publishedAt'].replace('Z', '+00:00')
            pub_time = datetime.fromisoformat(pub_str)
            now = datetime.now(timezone.utc)
            diff_minutes = (now - pub_time).total_seconds() / 60.0
            if diff_minutes < min_minutes:
                print(f"🛑 [CANDADO ANTI-DUPLICADO] Se publicó un video hace solo {diff_minutes:.1f} minutos.")
                print(f"   Último video: '{items[0]['snippet']['title']}'.")
                print("   Saltando ejecución para proteger el canal de saturación.")
                return True
    except Exception as e:
        print(f"⚠️ [AVISO] No se pudo verificar cooldown de subida: {e}")
    return False


def _execute_long_form(language="es", content_type=None, upload=False):
    print("\n" + "=" * 60)
    print(f"[BOT MONETIZACIÓN] GENERANDO LECTURA LARGA 16:9 [{language.upper()}]")
    print(f"[BOT MONETIZACIÓN] Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    script_data = generate_script(lang=language, content_type=content_type, video_format="long")
    title = script_data["title"]
    lead_card = script_data["card"]

    print(f"[TITULO LARGO] {title}")

    import random
    from generators.voice_generator import NEURAL_VOICES
    lang_key = language.lower().strip()[:2]
    long_voice = random.choice(NEURAL_VOICES.get(lang_key, NEURAL_VOICES["es"]))
    print(f"[VOZ LARGO] Narrador único seleccionado: {long_voice}")

    section_assets = []
    for idx, sec in enumerate(script_data["sections"]):
        print(f"[CAPÍTULO {idx + 1}/{len(script_data['sections'])}] {sec['label']}")
        audio_path, _ = generate_voice(
            sec["text"],
            lang=language,
            filename_prefix=f"long_{sec['id']}",
            voice_override=long_voice,
            rate="-3%",
        )
        scene_path = create_long_form_scene(
            section_id=sec["id"],
            label=sec["label"],
            cards=sec["cards"],
        )
        section_assets.append({
            "id": sec["id"],
            "label": sec["label"],
            "scene_path": scene_path,
            "audio_path": audio_path,
        })

    thumbnail_path = create_tarot_thumbnail(
        title=title,
        lang=language,
        card_name=lead_card,
        cards=[script_data["cards"][0], script_data["cards"][2], script_data["cards"][4]],
        video_format="long",
    )

    video_path = assemble_long_form_video(section_assets, script_data)

    if upload:
        from youtube.uploader import upload_video_to_youtube
        result = upload_video_to_youtube(video_path, thumbnail_path, script_data)
        print(f"[YOUTUBE LARGO] Publicado exitosamente: {result.get('url', 'OK')}")
    else:
        print("\n" + "*" * 60)
        print(f"[COMPLETADO LARGO] Video 16:9: {video_path}")
        print(f"[COMPLETADO LARGO] Miniatura:  {thumbnail_path}")
        print(f"[CAPÍTULOS]\n{script_data.get('chapters_text', '')}")
        print("*" * 60)

    cleanup_temp_files()
    return video_path, thumbnail_path


def _execute_pipeline_once(language="es", content_type=None, card=None, sign=None,
                           upload=False, force=False, video_format="short"):
    if upload and not force:
        if check_recent_upload_cooldown(min_minutes=45):
            return "SKIPPED_COOLDOWN", ""

    if video_format == "long":
        return _execute_long_form(language=language, content_type=content_type, upload=upload)

    print("\n" + "=" * 60)
    print(f"[BOT VIRAL V5] GENERANDO SHORT MULTI-ESCENA [{language.upper()}]")
    print(f"[BOT VIRAL V5] Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 1. Generar guion viral con 2 cartas y hook magnético
    print("[GUION] Generando guion con hook magnético...")
    script_data = generate_script(lang=language, content_type=content_type,
                                  card=card, sign=sign, video_format="short")

    cards = script_data.get("cards", ["La Estrella"])
    lead_card = cards[0]
    confirm_card = cards[1] if len(cards) > 1 else lead_card
    title = script_data.get("title", "Mensaje del Universo")
    hook = script_data.get("hook", "No fue casualidad que vieras esto")
    ctype = script_data.get("content_type", "tarot")
    cap_lines = script_data.get("caption_lines", [])
    cta_badge = cap_lines[-1] if cap_lines else "COMENTA PARA SELLAR"

    print(f"[TIPO]   {ctype.upper()}")
    print(f"[TITULO] {title}")
    print(f"[HOOK]   {hook}")
    print(f"[CARTAS] {lead_card} + {confirm_card}")

    # 2. Voz neural y subtítulos sincronizados
    audio_path, srt_path = generate_voice(script_data["script"], lang=language)

    # 3. Capas transparentes multi-escena (reverso -> carta 1 -> combo 2 cartas)
    print("[OVERLAY] Creando capas multi-escena con aura resplandeciente...")
    overlay_path = create_card_overlay(
        lead_card,
        hook_text=hook,
        confirm_card=confirm_card,
        cta_text=cta_badge,
    )

    # 4. Miniatura de alto CTR
    thumbnail_path = create_tarot_thumbnail(
        title=title,
        lang=language,
        card_name=lead_card,
        cards=cards,
        video_format="short",
    )

    # 5. Ensamblaje con progresión de 3 actos y SFX
    video_path = assemble_dynamic_video(
        card_overlay_path=overlay_path,
        audio_path=audio_path,
        script_data=script_data,
        srt_path=srt_path
    )

    # 6. Subida a YouTube
    if upload:
        from youtube.uploader import upload_video_to_youtube
        result = upload_video_to_youtube(video_path, thumbnail_path, script_data)
        print(f"[YOUTUBE] Publicado exitosamente: {result.get('url', 'OK')}")
    else:
        print("\n" + "*" * 60)
        print(f"[COMPLETADO] Video Dinámico: {video_path}")
        print(f"[COMPLETADO] Miniatura:       {thumbnail_path}")
        print("*" * 60)

    cleanup_temp_files()
    return video_path, thumbnail_path


def run_pipeline_with_self_healing(language="es", content_type=None, card=None, sign=None,
                                   upload=False, force=False, video_format="short", max_attempts=3):
    """
    Ejecuta el pipeline con auto-recuperación interna:
    Si algún paso falla, limpia archivos temporales y reintenta automáticamente.
    """
    for attempt in range(1, max_attempts + 1):
        try:
            print(f"\n🔄 [SELF-HEALING] Intento {attempt} de {max_attempts}...")
            return _execute_pipeline_once(
                language=language, content_type=content_type,
                card=card, sign=sign, upload=upload, force=force,
                video_format=video_format,
            )
        except Exception as e:
            print(f"\n⚠️ [ERROR EN INTENTO {attempt}]: {e}")
            cleanup_temp_files()
            if "invalid_grant" in str(e):
                print("❌ [CRÍTICO] Token OAuth de YouTube expirado o revocado (invalid_grant). Renueva el token con RENOVAR_CANAL.bat.")
                raise e
            if attempt < max_attempts:
                wait_time = 10 * attempt
                print(f"⏳ Reintentando automáticamente en {wait_time}s con regeneración limpia...")
                time.sleep(wait_time)
            else:
                print("❌ [CRÍTICO] Se agotaron todos los intentos de auto-recuperación.")
                raise e


def main():
    parser = argparse.ArgumentParser(description="Oráculo Diario Bot v5 (Shorts + Videos Largos)")
    parser.add_argument("--lang", choices=["es", "en", "all"], default="es")
    parser.add_argument("--type", choices=["tarot", "zodiaco", "reflexion"], default=None,
                        dest="content_type", help="Tipo de contenido")
    parser.add_argument("--format", choices=["short", "long"], default="short",
                        dest="video_format", help="Formato: short (9:16) o long (16:9 8-10m)")
    parser.add_argument("--card", type=str, default=None, help="Carta específica")
    parser.add_argument("--sign", type=str, default=None, help="Signo zodiacal")
    parser.add_argument("--upload", action="store_true", help="Subir a YouTube")
    parser.add_argument("--force", action="store_true", help="Forzar subida ignorando cooldown anti-duplicado")

    args = parser.parse_args()
    languages = ACTIVE_LANGUAGES if args.lang == "all" else [args.lang]

    for lang in languages:
        run_pipeline_with_self_healing(
            language=lang,
            content_type=args.content_type,
            card=args.card,
            sign=args.sign,
            upload=args.upload,
            force=args.force,
            video_format=args.video_format,
            max_attempts=3
        )


if __name__ == "__main__":
    main()
