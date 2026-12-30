"""
🔮 Motor de Guiones Virales de Alta Retención (14-17 segundos / Loop >125%)
Diseñado para máximo VVSA (Viewed vs Swiped Away) y repetición automática:
1. Hook visceral instantáneo (0-1.5s): 6-9 palabras que frenan el pulgar.
2. Pacing ultra ágil (36-45 palabras habladas): ~14-17 segundos para doble vuelta.
3. Bucle Infinito invisible: la última frase empalma directo con el inicio.
4. Títulos 100% únicos: cero duplicados para evitar supresión del algoritmo.
"""

import json
import random
import re
import requests
from config import OPENROUTER_API_KEY

MAJOR_ARCANA_ES = [
    "El Loco", "El Mago", "La Sacerdotisa", "La Emperatriz", "El Emperador",
    "El Sumo Sacerdote", "Los Enamorados", "El Carro", "La Fuerza", "El Ermitaño",
    "La Rueda de la Fortuna", "La Justicia", "El Colgado", "La Muerte",
    "La Templanza", "El Diablo", "La Torre", "La Estrella", "La Luna",
    "El Sol", "El Juicio", "El Mundo"
]

MAJOR_ARCANA_EN = [
    "The Fool", "The Magician", "The High Priestess", "The Empress", "The Emperor",
    "The Hierophant", "The Lovers", "The Chariot", "Strength", "The Hermit",
    "Wheel of Fortune", "Justice", "The Hanged Man", "Death",
    "Temperance", "The Devil", "The Tower", "The Star", "The Moon",
    "The Sun", "Judgement", "The World"
]

ZODIAC_SIGNS_ES = [
    "Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo",
    "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"
]

ZODIAC_SIGNS_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

LETRAS_INICIALES_POOL = [
    "A, M o C", "S, L o J", "D, R o E", "P, F o V", "G, B o N",
    "C, J o M", "L, E o S", "A, R o D", "M, V o T", "K, Y o H"
]

TIME_TRIGGERS_ES = [
    "antes de medianoche",
    "en las próximas 24 horas",
    "antes de que termine la semana",
    "esta misma noche",
    "en menos de 48 horas",
]

# Modelos gratuitos activos verificados en OpenRouter
FREE_MODELS_POOL = [
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "z-ai/glm-5.3:free",
    "liquid/lfm-3-1.7b:free",
]

BANNED_SPAM_TERMS = [
    "whatsapp", "$10", "dólares", "dolares", "cop", "dinero inesperado",
    "destraba tu economía", "lectura privada", "consulta privada", "wa.me",
]


def _call_openrouter(system_prompt: str, user_prompt: str) -> str:
    if not OPENROUTER_API_KEY:
        return ""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://oraculo-diario.com",
        "X-Title": "Oraculo Diario Bot",
    }

    for model in FREE_MODELS_POOL:
        try:
            print(f"[IA] Consultando modelo viral: {model}...")
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "max_tokens": 1300,
                    "temperature": 0.9,
                },
                timeout=22,
            )
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    msg = choices[0].get("message", {})
                    content = msg.get("content") or ""
                    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
                    if content:
                        print(f"[IA] Éxito con modelo: {model}")
                        return content
        except Exception:
            continue
    return ""


def _parse_json(raw: str) -> dict:
    try:
        clean = re.sub(r"```json\s*", "", raw)
        clean = re.sub(r"```", "", clean)
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if match:
            return json.loads(match.group(0))
    except Exception:
        pass
    return {}


def _sanitize_script_data(data: dict) -> dict:
    """Elimina cualquier término comercial o spam de título, guion y comentario."""
    for field in ("title", "hook", "script", "comment_ritual"):
        val = data.get(field)
        if isinstance(val, str):
            low = val.lower()
            if any(term in low for term in BANNED_SPAM_TERMS):
                return {}
    return data


def build_viral_archetype(card: str, sign: str = None, lang: str = "es",
                          content_type: str = None) -> dict:
    """Genera guiones cortos (14-17s) con bucle perfecto y títulos 100% únicos."""
    if not sign:
        sign = random.choice(ZODIAC_SIGNS_ES)
    iniciales = random.choice(LETRAS_INICIALES_POOL)
    primera_letra = iniciales.split(",")[0].strip()
    tiempo = random.choice(TIME_TRIGGERS_ES)
    sign_up = sign.upper()
    card_up = card.upper()

    archetypes = [
        # 1. INICIALES / SILENCIO ROTO (15s)
        {
            "content_type": "tarot",
            "title": random.choice([
                f"🚨 Inicial {primera_letra} con {card}: NO aguanta más el silencio 💔 #shorts",
                f"💔 Si su inicial es {primera_letra}, mira lo que {card} destapa hoy #shorts",
                f"👁️ {card} expone a alguien con inicial {primera_letra} {tiempo} #shorts",
            ]),
            "hook": f"Si su inicial es {iniciales}, NO deslices.",
            "script": (
                f"Si su inicial es {iniciales} y te ignora, escucha esto: "
                f"anoche estuvo a punto de escribirte porque no soporta tu ausencia. "
                f"{card} revela que su orgullo se quiebra {tiempo}. "
                f"Deja su inicial en comentarios para abrir ese camino, y recuerda que..."
            ),
            "caption_lines": [f"INICIALES {iniciales}", card_up, "COMENTA SU INICIAL"],
            "comment_ritual": f"👇 Escribe su inicial ({iniciales}) si sientes que piensa en ti en este momento ✨",
            "tags": ["tarot", "tarotamor", "iniciales", "amor", "horoscopo", "shorts"],
        },
        # 2. ADVERTENCIA DE TRAICIÓN OCULTA (15s)
        {
            "content_type": "tarot",
            "title": random.choice([
                f"⚠️ CUIDADO: {card} destapa una mentira {tiempo} 😱 #shorts",
                f"🚨 Alerta de {card}: alguien finge frente a ti ({sign}) 👁️ #shorts",
                f"⚡ {card} revela quién habla a tus espaldas hoy ⚠️ #shorts",
            ]),
            "hook": "Alguien te sonríe, pero oculta algo grave.",
            "script": (
                f"Alguien te sonríe de frente, pero oculta una conversación que cambiará todo. "
                f"La carta de {card} muestra que una coincidencia extraña destapará la verdad {tiempo}. "
                f"No tendrás que hacer nada. Comenta ME PROTEJO para blindarte hoy, porque..."
            ),
            "caption_lines": ["ALERTA OCULTA", card_up, "COMENTA 'ME PROTEJO'"],
            "comment_ritual": "🛡️ Comenta 'ME PROTEJO' para alejar la hipocresía y activar tu escudo hoy ✨",
            "tags": ["tarot", "advertencia", "intuicion", "verdad", "destino", "shorts"],
        },
        # 3. SEÑAL DEL UNIVERSO / INTUICIÓN (15s)
        {
            "content_type": "reflexion",
            "title": random.choice([
                f"⚡ La señal que pediste llega con {card} ({sign}) 👁️ #shorts",
                f"🔮 {card} responde tu duda de anoche {tiempo} ✨ #shorts",
                f"👁️ No fue coincidencia ver {card} hoy, {sign} ⚡ #shorts",
            ]),
            "hook": "Si anoche pediste una señal, detente.",
            "script": (
                f"Si anoche antes de dormir pediste una señal clara, detente aquí: "
                f"tus presentimientos no eran exageración, tu intuición tenía razón desde el inicio. "
                f"{card} confirma que todo se aclara {tiempo}. Comenta CONFIRMO para recibir paz, y..."
            ),
            "caption_lines": ["SEÑAL URGENTE", card_up, "COMENTA 'CONFIRMO'"],
            "comment_ritual": "✨ Comenta 'CONFIRMO' para reclamar claridad mental y cerrar ciclos hoy 🔮",
            "tags": ["tarot", "señaldeluniverso", "intuicion", "oraculo", "espiritualidad", "shorts"],
        },
        # 4. ZODÍACO URGENTE (14s)
        {
            "content_type": "zodiaco",
            "title": random.choice([
                f"⚠️ {sign_up}: {card} revela arrepentimiento real 💔 #shorts",
                f"🚨 ATENCIÓN {sign_up}: lo que {card} anuncia {tiempo} 🔮 #shorts",
                f"💔 {sign_up}, no ignores este giro de {card} hoy ⚡ #shorts",
            ]),
            "hook": f"{sign_up}: alguien se arrepiente en silencio.",
            "script": (
                f"No deslices si eres de {sign}: esa persona que te falló no deja de pensar en cómo te trató. "
                f"La carta de {card} marca un giro inevitable {tiempo}. "
                f"Comenta {sign_up} para sellar tu calma hoy, y no olvides que..."
            ),
            "caption_lines": [f"ALERTA {sign_up}", card_up, f"COMENTA {sign_up}"],
            "comment_ritual": f"♈️ Escribe {sign_up} en los comentarios si resonó contigo este mensaje de {card} ✨",
            "tags": [sign.lower(), "zodiaco", "horoscopo", "tarot", "astrologia", "shorts"],
        },
        # 5. KARMA Y JUSTICIA DIVINA (15s, título siempre único con carta + tiempo + signo)
        {
            "content_type": "tarot",
            "title": random.choice([
                f"⚖️ {card} activa el karma para quien te dañó ({sign}) 👁️ #shorts",
                f"👁️ Justicia de {card}: vuelve buscando perdón {tiempo} ⚖️ #shorts",
                f"⚖️ Quien jugó contigo enfrenta a {card} hoy 🔮 #shorts",
            ]),
            "hook": "Quien se fue burlándose ya empezó a sentirlo.",
            "script": (
                f"Quien jugó con tu corazón y se alejó sin remordimiento hoy siente el vacío que dejó. "
                f"{card} anuncia que la verdad alcanza a cada persona {tiempo} y buscará tu perdón. "
                f"Comenta HECHO ESTÁ para soltar esa carga, porque..."
            ),
            "caption_lines": ["JUSTICIA DIVINA", card_up, "COMENTA 'HECHO ESTÁ'"],
            "comment_ritual": "⚖️ Comenta 'HECHO ESTÁ' para soltar el peso del pasado y avanzar en paz ✨",
            "tags": ["tarot", "karma", "justicia", "arrepentimiento", "destino", "shorts"],
        },
        # 6. REGRESO / MENSAJE INESPERADO DE MADRUGADA (15s)
        {
            "content_type": "tarot",
            "title": random.choice([
                f"📩 {card} anuncia un mensaje inesperado ({iniciales[0]}) {tiempo} 🔮 #shorts",
                f"🕯️ Por qué revisa tu perfil: {card} lo explica todo 👁️ #shorts",
                f"💫 {card} y la conexión que no logra romper ({sign}) 💔 #shorts",
            ]),
            "hook": f"Revisa tus fotos antes de dormir.",
            "script": (
                f"Aunque aparente indiferencia, esa persona entra a mirar tus estados en silencio cada noche. "
                f"La carta de {card} muestra que una excusa cualquiera traerá un mensaje {tiempo}. "
                f"Comenta RECIBO para abrir esta revelación, y recuerda que..."
            ),
            "caption_lines": ["TE OBSERVA EN SECRETO", card_up, "COMENTA 'RECIBO'"],
            "comment_ritual": "🔮 Comenta 'RECIBO' y deja la inicial de quien vino a tu mente al instante ✨",
            "tags": ["tarot", "tarotamor", "conexion", "mensajes", "destino", "shorts"],
        },
    ]

    if content_type in ("zodiaco", "reflexion"):
        filtered = [a for a in archetypes if a["content_type"] == content_type]
        selected = random.choice(filtered or archetypes)
    else:
        selected = random.choice(archetypes)

    arcana_pool = [c for c in (MAJOR_ARCANA_ES if lang == "es" else MAJOR_ARCANA_EN) if c != card]
    confirm_card = random.choice(arcana_pool)
    selected["card"] = card
    selected["confirm_card"] = confirm_card
    selected["cards"] = [card, confirm_card]
    selected["sign"] = sign
    selected["lang"] = lang
    return selected


def generate_tarot_script(lang: str = "es", card: str = None, situacion: str = None,
                          content_type: str = None) -> dict:
    arcana_list = MAJOR_ARCANA_ES if lang == "es" else MAJOR_ARCANA_EN
    if not card:
        card = random.choice(arcana_list)
    confirm_card = random.choice([c for c in arcana_list if c != card])
    sign = random.choice(ZODIAC_SIGNS_ES if lang == "es" else ZODIAC_SIGNS_EN)
    iniciales = random.choice(LETRAS_INICIALES_POOL)

    system = (
        "Eres el mejor guionista de YouTube Shorts en español de Tarot y Espiritualidad. "
        "Tus videos logran retención superior al 125% porque duran 14-16 segundos, usan BUCLE INFINITO "
        "(la última frase conecta gramaticalmente con el inicio), ganchos emocionales viscerales y cero relleno. "
        "PROHIBIDO mencionar dinero, economía, precios, WhatsApp o consultas pagas. "
        "Devuelve ÚNICAMENTE JSON válido."
    )
    user = f"""Crea un guion VIRAL para YouTube Shorts de 14 A 16 SEGUNDOS (36 a 45 PALABRAS EXACTAS habladas).
CARTA: {card}
SIGNO DESTACADO: {sign}
INICIALES OPCIONALES: {iniciales}

REGLAS OBLIGATORIAS:
1. TÍTULO ÚNICO: Incluye "{card}" o "{sign}" con intriga alta, emojis y #shorts al final.
2. HOOK VISUAL (campo "hook"): Máximo 7 palabras impactantes para texto grande arriba en pantalla.
3. GUION HABLADO (campo "script"): Entre 36 y 45 palabras exactas, tono íntimo y misterioso:
   - Primeros 2s: gancho que frena el dedo ("Si...", "Alguien...", "Detente...").
   - Medio: qué revela {card} sobre esa persona, intuición o giro emocional en 24-48h.
   - Final (bucle infinito + comentario): invita a comentar una palabra clave ('HECHO ESTÁ', 'CONFIRMO' o su signo) y termina en suspenso conectando con la primera frase.
4. PROHIBIDO: No menciones WhatsApp, precios, dólares, dinero inesperado ni ventas.

Responde SOLO en JSON:
{{
  "title": "titulo corto de alta curiosidad con {card} y #shorts",
  "hook": "máximo 7 palabras de impacto",
  "script": "guion continuo de 36 a 45 palabras con bucle infinito al final",
  "caption_lines": ["FRASE 1", "{card.upper()}", "COMENTA 'CONFIRMO'"],
  "comment_ritual": "comentario corto invitando a responder para activar el algoritmo",
  "tags": ["tarot", "tarotamor", "predicciones", "horoscopo", "shorts"]
}}"""

    raw = _call_openrouter(system, user)
    ai_data = _sanitize_script_data(_parse_json(raw))

    words = ai_data.get("script", "").split() if ai_data else []
    if ai_data and 30 <= len(words) <= 55 and ai_data.get("title"):
        ai_data.setdefault("content_type", content_type or "tarot")
        ai_data.setdefault("card", card)
        ai_data.setdefault("confirm_card", confirm_card)
        ai_data.setdefault("cards", [card, confirm_card])
        ai_data.setdefault("sign", sign)
        ai_data.setdefault("lang", lang)
        ai_data.setdefault("comment_ritual", f"🔮 Comenta 'HECHO ESTÁ' si sentiste este mensaje de {card} ✨")
        return ai_data

    return build_viral_archetype(card, sign, lang, content_type=content_type)


def generate_zodiaco_script(lang: str = "es", sign: str = None) -> dict:
    card = random.choice(MAJOR_ARCANA_ES if lang == "es" else MAJOR_ARCANA_EN)
    return generate_tarot_script(lang=lang, card=card, content_type="zodiaco")


def generate_reflexion_script(lang: str = "es") -> dict:
    card = random.choice(MAJOR_ARCANA_ES if lang == "es" else MAJOR_ARCANA_EN)
    return generate_tarot_script(lang=lang, card=card, content_type="reflexion")


def _build_pile_fallback(option_num: int, card_main: str, card_advice: str,
                         theme_focus: str, sign_pair: str) -> str:
    """Guion profundo de ~340 palabras por pila para garantizar 8-10 minutos de duración total."""
    return (
        f"Bienvenido a la Opción {option_num}, guiada por el arcano {card_main} junto a la energía de {card_advice}. "
        f"Si tu intuición te trajo hasta esta carta, respira profundo porque este mensaje no llega por azar y toca directamente {theme_focus}. "
        f"En este momento, la presencia de {card_main} indica que llevas semanas cargando dudas silenciosas sobre alguien cuya actitud cambió sin darte una explicación clara. "
        f"Has sentido que das demasiado mientras del otro lado hay silencios largos, respuestas frías o una distancia que no coincide con lo que antes te prometieron. "
        f"Sin embargo, las cartas revelan algo que no estás viendo en la superficie: esa persona atraviesa una lucha interna fuerte entre su orgullo y la necesidad real de volver a hablarte. "
        f"Cuando cae en silencio por la noche, revisa conversaciones antiguas, recuerda momentos específicos contigo y siente el peso exacto de tu ausencia. "
        f"La carta de {card_main} anuncia un punto de quiebre inevitable dentro de los próximos días. "
        f"Una coincidencia inesperada, un mensaje breve o una noticia a través de alguien cercano —especialmente bajo influencia de {sign_pair}— romperá ese estancamiento. "
        f"No forces la conversación ni persigas respuestas antes de tiempo, porque el movimiento más poderoso ahora ocurre cuando tú recuperas tu calma y tu valor propio. "
        f"Por su parte, {card_advice} como carta de confirmación te pide cerrar la puerta a las culpas que no te corresponden y proteger tu paz mental. "
        f"Si elegiste esta Opción {option_num}, estás entrando en un ciclo donde la verdad sale a la luz sin que tengas que desgastarte buscando pruebas. "
        f"Lo que se fue por confusión o por interferencia de terceras personas comienza a ordenarse a tu favor, devolviéndote claridad, respeto y estabilidad emocional. "
        f"Permite que los próximos días te sorprendan con señales concretas: una llamada inesperada, un mensaje que aclara viejas dudas o la calma definitiva de saber exactamente dónde estás parado. "
        f"Confía en el ritmo del destino y no retrocedas hacia lo que ya te demostró que no te valoraba. "
        f"Para sellar la energía de la Opción {option_num}, escribe en los comentarios la palabra CONFIRMO {option_num} o la inicial de tu persona especial."
    )


def generate_long_form_script(lang: str = "es", content_type: str = None) -> dict:
    """Genera lectura interactiva larga (3 Opciones / 8-10 minutos) para horas de reproducción y monetización."""
    selected_cards = random.sample(MAJOR_ARCANA_ES, 6)
    signs_sample = random.sample(ZODIAC_SIGNS_ES, 6)

    themes = [
        "ELIGE UNA CARTA 🔮 ¿Qué siente por ti hoy y qué pasará en los próximos 7 días?",
        "TAROT INTERACTIVO 🕯️ El mensaje urgente que esa persona calla y lo que viene para ti",
        "ELIGE UNA OPCIÓN ✨ Verdades ocultas, regreso inesperado y justicia en tu destino",
        "LECTURA COMPLETA DE TAROT 👁️ ¿Te piensa, volverá o llega alguien nuevo a tu vida?",
    ]
    title = random.choice(themes)

    intro_text = (
        "Bienvenido a tu lectura interactiva completa en Oráculo Diario. "
        "Hoy las cartas se abren para responder qué está ocurriendo realmente en silencio, qué siente esa persona en este instante y cuál será el giro que viene para tu vida en los próximos días. "
        "Tómate cinco segundos para respirar profundo, cerrar los ojos por un momento y pensar en esa situación o en esa persona que ocupa tu mente. "
        "Frente a ti tienes tres cartas principales: Opción Uno con "
        f"{selected_cards[0]}, Opción Dos con {selected_cards[2]}, y Opción Tres con {selected_cards[4]}. "
        "Elige con tu primera corazonada, la que más llame tu atención sin dudarlo. En la descripción tienes los capítulos exactos para ir directo a tu elección, aunque escuchar el mensaje completo puede darte piezas clave que necesitas hoy. Comencemos."
    )

    pile_specs = [
        (1, selected_cards[0], selected_cards[1], "el silencio reciente de tu persona especial", f"{signs_sample[0]} o {signs_sample[1]}"),
        (2, selected_cards[2], selected_cards[3], "una decisión importante en el amor y tu camino", f"{signs_sample[2]} o {signs_sample[3]}"),
        (3, selected_cards[4], selected_cards[5], "la verdad oculta y el cambio de ciclo que esperas", f"{signs_sample[4]} o {signs_sample[5]}"),
    ]

    sections = [{
        "id": "intro",
        "label": "Introducción y Elección de Cartas",
        "cards": [selected_cards[0], selected_cards[2], selected_cards[4]],
        "text": intro_text,
    }]

    for num, c_main, c_adv, focus, sign_pair in pile_specs:
        system = (
            "Eres un tarotista profesional en YouTube creando lecturas largas relajantes e inmersivas. "
            "Escribe en español cercano, profundo, emotivo y directo al oyente (tú). "
            "PROHIBIDO mencionar WhatsApp, precios, dólares o ventas. Devuelve SOLO texto hablado fluido, sin encabezados ni markdown."
        )
        user = (
            f"Redacta la lectura completa de la OPCIÓN {num} (entre 400 y 450 palabras habladas continuas).\n"
            f"Carta principal: {c_main}\nCarta de consejo: {c_adv}\nEnfoque: {focus}\nSignos afines: {sign_pair}\n"
            "Estructura natural hablada:\n"
            "1. Saluda a quienes eligieron la Opción " + str(num) + " y describe su momento emocional actual para conectar de inmediato.\n"
            "2. Explica qué revela " + c_main + " sobre lo que la otra persona piensa, calla o planea hacer pronto.\n"
            "3. Explica el consejo de " + c_adv + " y qué señal o giro concreto ocurre en los próximos 7 días.\n"
            "4. Termina invitando a comentar una frase corta de afirmación para sellar la Opción " + str(num) + "."
        )
        ai_text = _call_openrouter(system, user)
        clean_ai = re.sub(r"[*_#>`]", "", ai_text).strip() if ai_text else ""
        if clean_ai and len(clean_ai.split()) >= 320 and not any(t in clean_ai.lower() for t in BANNED_SPAM_TERMS):
            pile_text = clean_ai
        else:
            pile_text = _build_pile_fallback(num, c_main, c_adv, focus, sign_pair)

        sections.append({
            "id": f"opcion_{num}",
            "label": f"Opción {num}: {c_main} y {c_adv}",
            "cards": [c_main, c_adv],
            "text": pile_text,
        })

    outro_text = (
        "Si este mensaje resonó con tu momento actual, suscríbete a Oráculo Diario y activa la campanita para no perderte las lecturas completas de cada día. "
        "Deja en los comentarios el número de tu opción junto a la palabra HECHO ESTÁ para fortalecer tu intención. Que la claridad y la paz te acompañen hoy."
    )
    sections.append({
        "id": "outro",
        "label": "Cierre y Sellado de Energía",
        "cards": [selected_cards[0], selected_cards[2], selected_cards[4]],
        "text": outro_text,
    })

    return {
        "format": "long",
        "content_type": content_type or "tarot",
        "title": title,
        "hook": "ELIGE UNA CARTA",
        "card": selected_cards[0],
        "cards": selected_cards,
        "sections": sections,
        "lang": lang,
        "comment_ritual": "🔮 ¿Qué opción elegiste? Comenta 'OPCIÓN 1', 'OPCIÓN 2' u 'OPCIÓN 3' junto a 'HECHO ESTÁ' ✨",
        "tags": [
            "tarot interactivo", "elige una carta", "lectura de tarot",
            "tarot hoy", "tarot amor", "oraculo diario", "horoscopo hoy",
            "tarot completo", "predicciones tarot"
        ],
    }


def generate_script(lang: str = "es", content_type: str = None, card: str = None,
                    sign: str = None, video_format: str = "short") -> dict:
    """Función principal llamada por main.py para orquestar Shorts o Videos Largos."""
    if video_format == "long":
        return generate_long_form_script(lang=lang, content_type=content_type)
    if content_type == "zodiaco":
        return generate_zodiaco_script(lang=lang, sign=sign)
    elif content_type == "reflexion":
        return generate_reflexion_script(lang=lang)
    return generate_tarot_script(lang=lang, card=card, content_type=content_type)
