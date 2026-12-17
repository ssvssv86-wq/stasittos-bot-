import os
import json
import time
import base64
import random
import urllib.parse
import requests
import streamlit as st
import streamlit.components.v1 as components
from pydantic import BaseModel, Field
import asyncio
import edge_tts

st.set_page_config(
    page_title="Зоряний Бот",
    page_icon="🌌",
    layout="wide"
)

st.markdown(
    """
    <style>
    @keyframes twinkleSlow {
        0%, 100% { opacity: 0.25; }
        50% { opacity: 1; }
    }
    @keyframes twinkleFast {
        0%, 100% { opacity: 0.9; }
        50% { opacity: 0.15; }
    }
    .stApp {
        background: radial-gradient(ellipse at bottom, #0d1d31 0%, #050811 100%);
        background-attachment: fixed;
    }
    .stApp::before {
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        z-index: 0;
        background-image:
            radial-gradient(2.5px 2.5px at 12% 18%, #ffffff, transparent),
            radial-gradient(3px 3px at 17% 20%, #cce0ff, transparent),
            radial-gradient(2.5px 2.5px at 21% 19%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 25% 23%, #ffffff, transparent),
            radial-gradient(3px 3px at 31% 22%, #ffe9c4, transparent),
            radial-gradient(2.5px 2.5px at 32% 29%, #ffffff, transparent),
            radial-gradient(3px 3px at 26% 30%, #cce0ff, transparent),
            radial-gradient(2px 2px at 48% 12%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 64% 15%, #cce0ff, transparent),
            radial-gradient(2px 2px at 79% 21%, #ffffff, transparent),
            radial-gradient(3px 3px at 86% 14%, #ffe9c4, transparent),
            radial-gradient(2px 2px at 10% 62%, #cce0ff, transparent),
            radial-gradient(2.5px 2.5px at 42% 82%, #ffe9c4, transparent),
            radial-gradient(2px 2px at 58% 88%, #ffffff, transparent);
        background-size: 100% 100%;
        animation: twinkleSlow 4s infinite ease-in-out;
    }
    .stApp::after {
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        z-index: 0;
        background-image:
            radial-gradient(3px 3px at 73% 34%, #ffe9c4, transparent),
            radial-gradient(2.5px 2.5px at 82% 36%, #cce0ff, transparent),
            radial-gradient(2px 2px at 76% 43%, #ffffff, transparent),
            radial-gradient(2px 2px at 78% 44%, #ffffff, transparent),
            radial-gradient(2px 2px at 80% 45%, #ffffff, transparent),
            radial-gradient(3px 3px at 72% 53%, #cce0ff, transparent),
            radial-gradient(2.5px 2.5px at 83% 52%, #ffffff, transparent),
            radial-gradient(2px 2px at 35% 14%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 53% 28%, #cce0ff, transparent),
            radial-gradient(2px 2px at 15% 44%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 45% 59%, #ffe9c4, transparent),
            radial-gradient(2px 2px at 63% 77%, #ffffff, transparent),
            radial-gradient(2.5px 2.5px at 27% 85%, #cce0ff, transparent),
            radial-gradient(2px 2px at 89% 88%, #ffffff, transparent);
        background-size: 100% 100%;
        animation: twinkleFast 2.8s infinite ease-in-out;
    }
    header[data-testid="stHeader"] {
        background: rgba(5, 8, 17, 0.4) !important;
    }
    section[data-testid="stSidebar"] {
        background-color: rgba(10, 17, 34, 0.9) !important;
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
    image_prompt_en: str = Field(description="Якщо користувач просить намалювати/згенерувати картинку, напиши детальний промпт англійською мовою для генератора зображень, інакше залиш порожнім")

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
        "Основна модель:",
        available_models,
        index=0
    )
    garland_on = st.toggle("🎄 Китайська гірлянда (Jingle Bells)", value=True)
    auto_tts = st.toggle("🔊 Автоозвучка відповіді", value=True)
    default_voice = st.selectbox(
        "Голос автоозвучки:",
        ["uk-UA-PolinaNeural", "uk-UA-OstapNeural"],
        index=0,
        format_func=lambda v: "Поліна (жіночий)" if "Polina" in v else "Остап (чоловічий)"
    )
    temperature = st.slider(
        "Температура (креативність):",
        min_value=0.0, max_value=1.0, value=0.4, step=0.1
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
        export_msgs = [{k: v for k, v in m.items() if k != "image_bytes"} for m in st.session_state.messages]
        st.download_button(
            label="📥 Скачати історію (JSON)",
            data=json.dumps(export_msgs, ensure_ascii=False, indent=2),
            file_name="chat_history.json",
            mime="application/json"
        )

if garland_on:
    components.html(
        """
        <script>
        (function() {
          const pWin = window.parent;
          if (pWin._garlandRunning) return;
          pWin._garlandRunning = true;

          const notes = [
            [1318.5,0.22],[1318.5,0.22],[1318.5,0.44],
            [1318.5,0.22],[1318.5,0.22],[1318.5,0.44],
            [1318.5,0.22],[1568.0,0.22],[1046.5,0.32],[1174.7,0.14],[1318.5,0.75],
            [1396.9,0.22],[1396.9,0.22],[1396.9,0.32],[1396.9,0.14],
            [1396.9,0.22],[1318.5,0.22],[1318.5,0.22],[1318.5,0.22],
            [1318.5,0.22],[1174.7,0.22],[1174.7,0.22],[1318.5,0.22],[1174.7,0.44],[1568.0,0.48]
          ];

          function startGarland() {
            if (pWin._garlandStarted) return;
            const AudioCtx = pWin.AudioContext || pWin.webkitAudioContext;
            if (!AudioCtx) return;
            const ctx = new AudioCtx();
            if (ctx.state === 'suspended') ctx.resume();
            pWin._garlandStarted = true;
            pWin._garlandCtx = ctx;

            function loopMelody() {
              if (!pWin._garlandRunning) return;
              let t = ctx.currentTime + 0.05;
              let total = 0;
              notes.forEach(([freq, dur]) => {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'square';
                osc.frequency.setValueAtTime(freq, t);
                gain.gain.setValueAtTime(0.025, t);
                gain.gain.exponentialRampToValueAtTime(0.0005, t + dur * 0.78);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(t);
                osc.stop(t + dur * 0.82);
                t += dur;
                total += dur;
              });
              pWin._garlandTimer = setTimeout(loopMelody, (total + 0.45) * 1000);
            }
            loopMelody();
          }

          ['pointerdown', 'keydown', 'touchstart', 'click'].forEach(evt => {
            pWin.document.addEventListener(evt, startGarland, { once: true });
          });
          startGarland();
        })();
        </script>
        """,
        height=0
    )
else:
    components.html(
        """
        <script>
        const pWin = window.parent;
        pWin._garlandRunning = false;
        pWin._garlandStarted = false;
        if (pWin._garlandTimer) clearTimeout(pWin._garlandTimer);
        if (pWin._garlandCtx) { try { pWin._garlandCtx.close(); } catch(e){} }
        </script>
        """,
        height=0
    )

st.title("🌌 Зоряний JSON Асистент")

if not api_key:
    st.info("👈 Натисніть стрілку **>>** у верхньому лівому куті екрана та вставте ваш ключ (**AQ...**), щоб почати чат.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

async def _generate_voice(text, voice):
    communicate = edge_tts.Communicate(text, voice)

