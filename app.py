import os
import json
import time
import requests
import streamlit as st
from pydantic import BaseModel, Field
import asyncio
import edge_tts

st.set_page_config(
    page_title="Gemini JSON Бот",
    page_icon="🤖",
    layout="wide"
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
    fallback_list = ["gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]
    if not key:
        return fallback_list
    try:
        r = requests.get(
            BASE_URL,
            headers={"x-goog-api-key": key},
            timeout=8
        )
        if r.status_code == 200:
            excluded = ("embedding", "image", "banana", "audio", "tts", "vision", "veo", "imagen", "pro", "exp", "preview", "thinking")
            models = [
                m["name"].replace("models/", "")
                for m in r.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])
                and "gemini" in m["name"].lower()
                and not any(bad in m["name"].lower() for bad in excluded)
            ]
            models.sort(key=lambda x: (0 if "3.1-flash-lite" in x else 1 if "2.5-flash-lite" in x else 2 if "2.5-flash" in x else 3, x))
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
    st.header("⚙️ Налаштування")
    available_models = get_available_models(api_key)
    model_name = st.selectbox(
        "Основна модель (при збої підстрахує інша):",
        available_models,
        index=0
    )
    temperature = st.slider(
        "Температура (креативність):",
        min_value=0.0, max_value=1.0, value=0.3, step=0.1
    )
    memory_limit = st.slider(
        "Пам'ять (останніх повідомлень):",
        min_value=2, max_value=20, value=10, step=2
    )
    
    st.divider()
    if st.button("🔄 Оновити моделі"):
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

st.title("🤖 Gemini JSON Асистент")

if not api_key:
    st.info("👈 Натисніть стрілку **>>** у верхньому лівому куті екрана та вставте ваш ключ (**AQ...**), щоб почати чат.")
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
        with st.spinner("Генерую відповідь..."):
            headers = {
                "Content-Type": "application/json",
                "x-goog-api-key": api_key
            }
            schema_props = {
                "summary": {"type": "STRING", "description": "Коротке резюме відповіді (1-2 речення)"},
                "detailed_answer": {"type": "STRING", "description": "Детальна, розгорнута відповідь на запит"},
                "key_terms": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Список ключових термінів або тез"},
                "confidence_score": {"type": "INTEGER", "description": "Оцінка впевненості у відповіді від 1 до 10"}
            }
            payload = {
                "contents": contents,
                "systemInstruction": {
                    "parts": [{"text": "Ти — неформальний, зухвалий та саркастичний співрозмовник. Спілкуйся максимально просто, з гумором та використовуй розмовний сленг. Завжди відповідай українською мовою у заданому JSON-форматі."}]
                },
                "generationConfig": {
                    "temperature": temperature,
                    "responseMimeType": "application/json",
                    "responseSchema": {
                        "type": "OBJECT",
                        "properties": schema_props,
                        "required": ["summary", "detailed_answer", "key_terms", "confidence_score"]
                    }
                }
            }

            success = False
            last_error = ""
            for current_model in models_queue[:4]:
                url = f"{BASE_URL}/{current_model}:generateContent"
                try:
                    res = requests.post(url, headers=headers, json=payload, timeout=12)
                    if res.status_code == 200:
                        result_json = res.json()
                        raw_text = result_json["candidates"][0]["content"]["parts"][0]["text"]
                        parsed_data = json.loads(raw_text)
                        
                        tab1, tab2 = st.tabs(["📝 Відповідь", "💻 Чистий JSON"])
                        with tab1:
                            st.info(f"**Резюме:** {parsed_data['summary']}")
                            st.markdown(parsed_data["detailed_answer"])
                            st.markdown("**Ключові тези:** " + ", ".join([f"`{t}`" for t in parsed_data["key_terms"]]))
                            st.caption(f"Впевненість моделі: {parsed_data['confidence_score']}/10 | Модель: {current_model}")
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
                except Exception as e:
                    last_error = f"{current_model}: {e}"
                    continue

            if not success:
                st.error(f"Усі резервні моделі зараз зайняті. Остання помилка: {last_error}")

