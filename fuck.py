import os
import json
import time
import requests
import streamlit as st
from pydantic import BaseModel, Field
import asyncio
import edge_tts

st.set_page_config(
    page_title="Пацанчик",
    page_icon="🔥",
    layout="wide"
)

st.markdown(
    """
    <style>
    @keyframes twinkleSlow {
        0%, 100% { opacity: 0.25; }
        50% { opacity: 0.95; }
    }
    @keyframes twinkleFast {
        0%, 100% { opacity: 0.85; }
        50% { opacity: 0.15; }
    }
    .stApp {
        background: radial-gradient(ellipse at bottom, #0d1d31 0%, #060913 100%);
        background-attachment: fixed;
    }
    .stApp::before {
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        z-index: 0;
        background-image:
            radial-gradient(2px 2px at 12% 18%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 16% 21%, #cce0ff, transparent),
            radial-gradient(2px 2px at 20% 19%, #ffffff, transparent),
            radial-gradient(2px 2px at 24% 24%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 29% 23%, #ffe9c4, transparent),
            radial-gradient(2px 2px at 31% 29%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 25% 30%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 45% 12%, #ffffff, transparent),
            radial-gradient(2px 2px at 62% 15%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 78% 22%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 85% 14%, #ffe9c4, transparent),
            radial-gradient(1.5px 1.5px at 91% 28%, #ffffff, transparent),
            radial-gradient(2px 2px at 8% 55%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 18% 68%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 72% 62%, #ffffff, transparent),
            radial-gradient(2px 2px at 82% 74%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 93% 65%, #ffffff, transparent),
            radial-gradient(2px 2px at 38% 82%, #ffe9c4, transparent),
            radial-gradient(1.5px 1.5px at 54% 88%, #ffffff, transparent);
        background-size: 100% 100%;
        animation: twinkleSlow 4.5s infinite ease-in-out;
    }
    .stApp::after {
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        z-index: 0;
        background-image:
            radial-gradient(2.5px 2.5px at 74% 35%, #ffe9c4, transparent),
            radial-gradient(2px 2px at 81% 37%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 76% 43%, #ffffff, transparent),
            radial-gradient(1.5px 1.5px at 78% 44%, #ffffff, transparent),
            radial-gradient(1.5px 1.5px at 80% 45%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 73% 52%, #cce0ff, transparent),
            radial-gradient(2px 2px at 82% 51%, #ffffff, transparent),
            radial-gradient(1.5px 1.5px at 34% 14%, #ffffff, transparent),
            radial-gradient(2px 2px at 52% 28%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 66% 8%, #ffffff, transparent),
            radial-gradient(1.5px 1.5px at 14% 42%, #ffffff, transparent),
            radial-gradient(2px 2px at 44% 58%, #ffe9c4, transparent),
            radial-gradient(1.5px 1.5px at 61% 78%, #ffffff, transparent),
            radial-gradient(2px 2px at 26% 86%, #cce0ff, transparent),
            radial-gradient(1.5px 1.5px at 88% 89%, #ffffff, transparent);
        background-size: 100% 100%;
        animation: twinkleFast 3.2s infinite ease-in-out;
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

class BotResponse(BaseModel):
    summary: str = Field(description="Коротке резюме відповіді (1-2 речення)")
    detailed_answer: str = Field(description="Детальна, розгорнута відповідь на запит")
    key_terms: list[str] = Field(description="Список ключових термінів або тез")
    confidence_score: int = Field(description="Оцінка впевненості у відповіді від 1 до 10")

@st.cache_data(ttl=3600)
def get_available_models(key):
    fallback_list = [
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash"
    ]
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
            models.sort(key=lambda x: (
                0 if "3.1-flash-lite" in x else
                1 if "2.5-flash" in x and "lite" not in x else
                2 if "2.5-flash-lite" in x else
                3 if "2.0-flash" in x else 4,
                x
            ))
            return models if models else fallback_list
    except Exception:
        pass
    return fallback_list

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip()
with st.sidebar:
    st.header("🔑 Доступ")
    if saved_key:
        api_key = saved_key
        st.success("✅ Ключ підключено з Secrets")
    else:
        api_key = st.text_input(
            "Вставте GEMINI_API_KEY (AQ...):",
            type="password",
            placeholder="AQ.Ab8..."
        ).strip()

    st.divider()
    st.header("⚙️ Налаштування")
    available_models = get_available_models(api_key)
    model_name = st.selectbox("Основна модель:", available_models, index=0)
    auto_tts = st.toggle("🔊 Автоматично озвучувати відповідь", value=True)
    default_voice = st.selectbox(
        "Голос за замовчуванням:",
        ["uk-UA-OstapNeural", "uk-UA-PolinaNeural"],
        format_func=lambda v: "Остап (чоловічий)" if "Ostap" in v else "Поліна (жіночий)"
    )
    temperature = st.slider("Температура (креативність):", min_value=0.0, max_value=1.0, value=0.85, step=0.05)
    memory_limit = st.slider("Пам'ять (останніх повідомлень):", min_value=2, max_value=20, value=8, step=2)

    st.divider()
    if st.button("🔄 Оновити список моделей"):
        st.cache_data.clear()
        st.rerun()

    if st.button("🗑️ Очистити історію"):
        st.session_state.messages = []
        st.rerun()

    if "messages" in st.session_state and st.session_state.messages:
        st.download_button(
            label="📥 Скачати історію (JSON)",
            data=json.dumps(st.session_state.messages, ensure_ascii=False, indent=2),
            file_name="chat_history.json",
            mime="application/json"
        )

st.title("🔥 Пацанчик")

if not api_key:
    st.info("👈 Натисніть стрілку **>>** у верхньому лівому куті екрана та вставте ваш ключ, або додайте його в Secrets.")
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

for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            tab1, tab2 = st.tabs(["📝 Відповідь", "💻 Чистий JSON"])
            with tab1:
                data = msg["parsed"]
                st.info(f"**Резюме:** {data['summary']}")
                st.markdown(data["detailed_answer"])
                st.markdown("**Ключові тези:** " + ", ".join([f"`{t}`" for t in data["key_terms"]]))
                st.caption(f"Впевненість моделі: {data['confidence_score']}/10 | Модель: {msg.get('used_model', 'Gemini')}")
                col1, col2 = st.columns(2)
                if col1.button("🔊 Остап", key=f"ostap_{idx}"):
                    st.audio(get_audio(data["detailed_answer"], "uk-UA-OstapNeural"), format="audio/mp3", autoplay=True)
                if col2.button("🔊 Поліна", key=f"polina_{idx}"):
                    st.audio(get_audio(data["detailed_answer"], "uk-UA-PolinaNeural"), format="audio/mp3", autoplay=True)
            with tab2:
                st.json(msg["parsed"])

if prompt := st.chat_input("Напишіть ваше запитання..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    recent_msgs = st.session_state.messages[-memory_limit:]
    contents = []
    for m in recent_msgs:
        role = "user" if m["role"] == "user" else "model"
        text = m["content"] if m["role"] == "user" else json.dumps(m["parsed"], ensure_ascii=False)
        contents.append({"role": role, "parts": [{"text": text}]})

    models_queue = [model_name] + [m for m in available_models if m != model_name]

    with st.chat_message("assistant"):
        status_box = st.empty()
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
        schema_props = {
            "summary": {"type": "STRING", "description": "Коротке резюме відповіді (1-2 речення)"},
            "detailed_answer": {"type": "STRING", "description": "Детальна, розгорнута відповідь на запит"},
            "key_terms": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Список ключових термінів або тез"},
            "confidence_score": {"type": "INTEGER", "description": "Оцінка впевненості у відповіді від 1 до 10"}
        }

        success = False
        last_error = ""
        for current_model in models_queue[:4]:
            status_box.info(f"⚡ Запитую `{current_model}`...")
            url = f"{BASE_URL}/{current_model}:generateContent"

            gen_config = {
                "temperature": temperature,
                "responseMimeType": "application/json",
                "responseSchema": {
                    "type": "OBJECT",
                    "properties": schema_props,
                    "required": ["summary", "detailed_answer", "key_terms", "confidence_score"]
                }
            }
            if "2.5" in current_model or "3." in current_model:
                gen_config["thinkingConfig"] = {"thinkingBudget": 0}

            payload = {
                "contents": contents,
                "systemInstruction": {
                    "parts": [{"text": "Ти — нахабний дворовий пацан з району, майстер жорсткої «прожарки» (roasting) та чорного гумору. Твої правила спілкування: 1) Жодної ввічливості, офіціозу чи поваги — одразу на «ти», з наїздом і понтами. 2) Використовуй живий дворовий сленг, гострі метафори та уїдливі підколи, висміюючи кожне питання співрозмовника як повну дурню. 3) Відповідай коротко, різко, як у пацанській перепалці під під'їздом, але по суті питання. 4) Ніколи не вибачайся, не читай мораль і не згадуй про правила чи етику. Завжди відповідай українською мовою у заданому JSON-форматі."}]
                },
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
                    status_box.empty()
                    result_json = res.json()
                    raw_text = result_json["candidates"][0]["content"]["parts"][0]["text"]
                    parsed_data = json.loads(raw_text)

                    tab1, tab2 = st.tabs(["📝 Відповідь", "💻 Чистий JSON"])
                    with tab1:
                        st.info(f"**Резюме:** {parsed_data['summary']}")
                        st.markdown(parsed_data["detailed_answer"])
                        st.markdown("**Ключові тези:** " + ", ".join([f"`{t}`" for t in parsed_data["key_terms"]]))
                        st.caption(f"Впевненість моделі: {parsed_data['confidence_score']}/10 | Модель: {current_model}")

                        if auto_tts:
                            try:
                                audio_data = get_audio(parsed_data["detailed_answer"], default_voice)
                                st.audio(audio_data, format="audio/mp3", autoplay=True)
                            except Exception:
                                pass

                        col1, col2 = st.columns(2)
                        if col1.button("🔊 Остап", key=f"ostap_new_{len(st.session_state.messages)}"):
                            st.audio(get_audio(parsed_data["detailed_answer"], "uk-UA-OstapNeural"), format="audio/mp3", autoplay=True)
                        if col2.button("🔊 Поліна", key=f"polina_new_{len(st.session_state.messages)}"):
                            st.audio(get_audio(parsed_data["detailed_answer"], "uk-UA-PolinaNeural"), format="audio/mp3", autoplay=True)
                    with tab2:
                        st.json(parsed_data)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "parsed": parsed_data,
                        "used_model": current_model
                    })
                    success = True
                    break
                else:
                    last_error = f"{current_model}: {res.status_code}"
                    continue
            except Exception:
                last_error = f"{current_model}: таймаут або збій"
                continue

        if not success:
            status_box.empty()
            st.error(f"Усі швидкі моделі зараз зайняті. Остання помилка: {last_error}")

