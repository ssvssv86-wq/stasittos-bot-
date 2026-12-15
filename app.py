import os
import json
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

st.set_page_config(
    page_title="Gemini JSON Бот",
    page_icon="🤖",
    layout="wide"
)

class BotResponse(BaseModel):
    summary: str = Field(description="Коротке резюме відповіді (1-2 речення)")
    detailed_answer: str = Field(description="Детальна, розгорнута відповідь на запит")
    key_terms: list[str] = Field(description="Список ключових термінів або тез")
    confidence_score: int = Field(description="Оцінка впевненості у відповіді від 1 до 10")

with st.sidebar:
    st.header("🔑 Доступ")
    saved_key = st.secrets.get("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Вставте GEMINI_API_KEY:",
        value=saved_key,
        type="password",
        placeholder="AIzaSy..."
    ).strip()

    st.divider()
    st.header("⚙️ Налаштування")
    model_name = st.selectbox(
        "Оберіть модель:",
        ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.5-pro"],
        ],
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
    st.info("👈 Натисніть стрілку **>>** у верхньому лівому куті екрана та вставте ваш **GEMINI_API_KEY**, щоб почати чат.")
    st.stop()

client = genai.Client(api_key=api_key)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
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
                st.caption(f"Впевненість моделі: {data['confidence_score']}/10")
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
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))

    with st.chat_message("assistant"):
        with st.spinner("Генерую відповідь..."):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        response_mime_type="application/json",
                        response_schema=BotResponse,
                        system_instruction="Ти корисний ШІ-асистент. Завжди відповідай українською мовою у заданому JSON-форматі."
                    )
                )
                parsed_data = json.loads(response.text)
                
                tab1, tab2 = st.tabs(["📝 Відповідь", "💻 Чистий JSON"])
                with tab1:
                    st.info(f"**Резюме:** {parsed_data['summary']}")
                    st.markdown(parsed_data["detailed_answer"])
                    st.markdown("**Ключові тези:** " + ", ".join([f"`{t}`" for t in parsed_data["key_terms"]]))
                    st.caption(f"Впевненість моделі: {parsed_data['confidence_score']}/10")
                with tab2:
                    st.json(parsed_data)

                st.session_state.messages.append({
                    "role": "assistant",
                    "parsed": parsed_data
                })
            except Exception as e:
                st.error(f"Помилка при зверненні до Gemini: {e}")
