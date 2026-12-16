import os
import json
import requests
import streamlit as st
import asyncio
import edge_tts

st.set_page_config(
    page_title="Зоряний Тріо-Бот",
    page_icon="🌌",
    layout="wide"
)

# Підключаємо модуль кота, якщо він є у репозиторії
try:
    import cat_avatar
    HAS_CAT = True
except Exception:
    HAS_CAT = False

st.markdown(
    """
    <style>
    @keyframes twinkleSlow {
        0%, 100% { opacity: 0.25; }
        50% { opacity: 0.95; }
    }
    .stApp {
        background: radial-gradient(ellipse at bottom, #0d1d31 0%, #060913 100%);
        background-attachment: fixed;
    }
    header[data-testid="stHeader"] {
        background: rgba(6, 9, 19, 0.4) !important;
    }
    section[data-testid="stSidebar"] {
        background-color: rgba(10, 17, 34, 0.88) !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

BASE_HOST = "generativelanguage" + ".googleapis.com"
BASE_URL = f"https://{BASE_HOST}/v1beta/models"

PERSONAS = {
    "🌌 Саркастичний": {
        "prompt": "Ти — саркастичний та неформальний співрозмовник. Відповідай коротко (2-3 речення), з гумором, використовуй сленг. Уникай офіційного стилю.",
        "voice": "uk-UA-PolinaNeural",
        "temp": 0.6
    },
    "🧢 Дворовий Пацан": {
        "prompt": "Ти — нахабний дворовий пацан з району, майстер жорсткої «прожарки» та чорного гумору. Одразу на «ти», з наїздом, понтами і дворовим сленгом. Відповідай коротко (2-3 речення), різко, без жодної ввічливості чи моралі.",
        "voice": "uk-UA-OstapNeural",
        "temp": 0.85
    },
    "😼 Зухвалий Кіт": {
        "prompt": "Ти — балакучий, нахабний і лінивий вуличний кіт. Вважаєш людей своїми рабами. Вставляй котячі замашки (мур, няв, пішов спати, де мій корм), підколюй співрозмовника. Відповідай коротко (2-3 речення) з гумором.",
        "voice": "uk-UA-OstapNeural",
        "temp": 0.75
    }
}

@st.cache_data(ttl=3600)
def get_available_models(key):
    fallback_list = ["gemini-2.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
    if not key:
        return fallback_list
    try:
        r = requests.get(BASE_URL, headers={"x-goog-api-key": key}, timeout=8)
        if r.status_code == 200:
            excluded = ("embedding", "image", "banana", "audio", "tts", "vision", "veo", "imagen", "pro", "exp", "preview", "thinking")
            models = [
                m["name"].replace("models/", "")
                for m in r.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])
                and "gemini" in m["name"].lower()
                and not any(bad in m["name"].lower() for bad in excluded)
            ]
            models.sort(key=lambda x: (0 if "2.5-flash" in x and "lite" not in x else 1 if "3.1-flash-lite" in x else 2, x))
            return models if models else fallback_list
    except Exception:
        pass
    return fallback_list

api_key = ""
with st.sidebar:
    st.header("🔑 Доступ")
    api_key = st.text_input(
        "Вставте GEMINI_API_KEY (AQ...):",
        value=st.secrets.get("GEMINI_API_KEY", ""),
        type="password",
        placeholder="AQ.Ab8..."
    ).strip()

    st.divider()
    st.header("🎭 Команда ботів")
    active_bots = st.multiselect(
        "Хто відповідає на питання:",
        list(PERSONAS.keys()),
        default=list(PERSONAS.keys())
    )
    available_models = get_available_models(api_key)
    model_name = st.selectbox("Модель:", available_models, index=0)
    auto_tts_who = st.selectbox(
        "Кого озвучувати автоматично:",
        ["Вимкнено"] + list(PERSONAS.keys()),
        index=2
    )
    memory_limit = st.slider("Пам'ять (повідомлень):", 2, 16, 6, 2)

    st.divider()
    if st.button("🔄 Оновити моделі"):
        st.cache_data.clear()
        st.rerun()
    if st.button("🗑️ Очистити чат"):
        st.session_state.messages = []
        st.rerun()

st.title("🌌 Тріо-Асистент: Сарказм, Пацан і Кіт")

if HAS_CAT:
    try:
        if hasattr(cat_avatar, "render_cat"):
            cat_avatar.render_cat()
        elif hasattr(cat_avatar, "show_cat"):
            cat_avatar.show_cat()
    except Exception:
        pass

if not api_key:
    st.info("👈 Відкрийте ліве меню (**>>**) та вставте ваш ключ (**AQ...**), щоб запустити всю команду.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

async def _generate_voice(text, voice):
    communicate = edge_tts.Communicate(text, voice)
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    return audio_bytes

def get_audio(text, voice):
    return asyncio.run(_generate_voice(text, voice))

def ask_persona(prompt_text, history_msgs, persona_cfg, models_list):
    contents = []
    for m in history_msgs:
        if m["role"] == "user":
            contents.append({"role": "user", "parts": [{"text": m["content"]}]})
        else:
            combined = " | ".join([f"{k}: {v}" for k, v in m["replies"].items()])
            contents.append({"role": "model", "parts": [{"text": combined}]})

    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for m_name in models_list[:3]:
        url = f"{BASE_URL}/{m_name}:generateContent"
        gen_config = {"temperature": persona_cfg["temp"]}
        if "2.5" in m_name or "3." in m_name:
            gen_config["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "contents": contents,
            "systemInstruction": {"parts": [{"text": persona_cfg["prompt"] + " Відповідай українською."}]},
            "generationConfig": gen_config,
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
        }
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=12)
            if res.status_code == 200:
                return res.json()["candidates"][0]["content"]["parts"][0]["text"], m_name
        except Exception:
            continue
    return "⚠️ Зараз зайнятий, спробуй ще раз.", "error"

for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            replies = msg["replies"]
            cols = st.columns(len(replies))
            for col, (p_name, p_text) in zip(cols, replies.items()):
                with col:
                    st.subheader(p_name)
                    st.markdown(p_text)
                    voice = PERSONAS.get(p_name, {}).get("voice", "uk-UA-OstapNeural")
                    if st.button("🔊 Озвучити", key=f"tts_{idx}_{p_name}"):
                        st.audio(get_audio(p_text, voice), format="audio/mp3", autoplay=True)

if prompt := st.chat_input("Напишіть питання всій команді..."):
    if not active_bots:
        st.warning("Оберіть хоча б одного бота у лівому меню!")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    recent_msgs = st.session_state.messages[-memory_limit:]
    models_queue = [model_name] + [m for m in available_models if m != model_name]

    with st.chat_message("assistant"):
        cols = st.columns(len(active_bots))
        new_replies = {}

        for col, p_name in zip(cols, active_bots):
            with col:
                st.subheader(p_name)
                placeholder = st.empty()
                placeholder.info("⏳ Друкує...")
                reply_text, used_m = ask_persona(prompt, recent_msgs, PERSONAS[p_name], models_queue)
                placeholder.markdown(reply_text)
                new_replies[p_name] = reply_text

                voice = PERSONAS[p_name]["voice"]
                if auto_tts_who == p_name:
                    try:
                        st.audio(get_audio(reply_text, voice), format="audio/mp3", autoplay=True)
                    except Exception:
                        pass

                if st.button("🔊 Озвучити", key=f"tts_new_{len(st.session_state.messages)}_{p_name}"):
                    st.audio(get_audio(reply_text, voice), format="audio/mp3", autoplay=True)

        st.session_state.messages.append({
            "role": "assistant",
            "replies": new_replies
        })

