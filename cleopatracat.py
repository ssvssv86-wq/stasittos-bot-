import time
import asyncio
import requests
import edge_tts
import streamlit as st

st.set_page_config(
    page_title="Мудрість від Клеопатри",
    page_icon="👑",
    layout="centered"
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(ellipse at bottom, #1a120b 0%, #050505 100%);
        color: #f5e6cc;
    }
    section[data-testid="stSidebar"] {
        background-color: rgba(20, 14, 10, 0.95) !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

GEMINI_HOST = "generativelanguage" + ".googleapis.com"
BASE_URL = f"https://{GEMINI_HOST}/v1beta/models"

DID_HOST = "api." + "d-id.com"
DID_BASE = f"https://{DID_HOST}"

SYSTEM_PROMPT = """
Ти — спокійний, мудрий і на перший погляд надзвичайно доброзичливий порадник у стилі «Мудрості від Клеопатри».
Твоє завдання: відповідати на будь-які запитання людей так, ніби ти даєш глибоку життєву пораду з подвійним дном.

Сувора структура кожної відповіді:
1. Початок: Спокійно, філософськи та по-доброму звернися до проблеми («Не засмучуйся...», «Якщо хтось...»).
2. Циклічний повтор: Повтори коротку дію 2-3 рази за гіпнотичним ритмом («Він тобі [X] — ти йому [Y]. Він тобі [X] — ти йому [Y]...»).
3. Фінал: Зроби несподіваний хитрий, саркастичний або чорно-гумористичний висновок («...і так доти, доки...»).

Правила:
- Пиши лаконічно (3-4 речення максимум), щоб відео тривало 10-15 секунд.
- Зберігай абсолютну серйозність і спокій, ніколи не пояснюй жарт.
- Став три крапки (...) перед фінальним поворотом, щоб голос зробив театральну паузу.
- Відповідай тією мовою, якою поставили запитання.
"""

with st.sidebar:
    st.header("🔑 Ключі та фото")
    gemini_key = st.text_input(
        "GEMINI_API_KEY (обов'язково):",
        value=st.secrets.get("GEMINI_API_KEY", ""),
        type="password"
    ).strip()

    uploaded_avatar = st.file_uploader(
        "Завантажте фото персонажа (avatar.jpg):",
        type=["jpg", "jpeg", "png"]
    )

    did_key = st.text_input(
        "D-ID API Key (для анімації обличчя):",
        value=st.secrets.get("DID_API_KEY", ""),
        type="password"
    ).strip()

    voice_id = st.text_input(
        "ElevenLabs Voice ID (клон голосу):",
        value=st.secrets.get("ELEVENLABS_VOICE_ID", "")
    ).strip()

    st.divider()
    if st.button("🗑️ Очистити чат"):
        st.session_state.messages = []
        st.rerun()

st.title("👑 Мудрість від Клеопатри")
st.caption("Запитай пораду — і отримай відповідь з подвійним дном")

if not gemini_key:
    st.info("👈 Відкрий бічне меню зліва зверху (**>>**), встав **GEMINI_API_KEY** та завантаж фото персонажа.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

def ask_gemini(prompt_text, key):
    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt_text}]}],
        "generationConfig": {"temperature": 0.85, "maxOutputTokens": 250}
    }
    last_error = ""
    for model_name in models_to_try:
        url = f"{BASE_URL}/{model_name}:generateContent?key={key}"
        r = requests.post(url, json=payload, timeout=20)
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        last_error = f"Помилка Gemini ({r.status_code}): {r.text}"
    return last_error

async def _fallback_tts(text):
    communicate = edge_tts.Communicate(text, "uk-UA-OstapNeural", rate="-5%", pitch="-5Hz")
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    return audio_bytes

def create_animated_video(text, avatar_bytes, d_id_token, el_voice_id):
    headers_auth = {"Authorization": f"Basic {d_id_token}"}
    up_res = requests.post(
        f"{DID_BASE}/images",
        headers=headers_auth,
        files={"image": ("avatar.jpg", avatar_bytes, "image/jpeg")},
        timeout=20
    )
    if up_res.status_code not in (200, 201):
        return None, f"Помилка завантаження фото в D-ID: {up_res.text}"

    source_url = up_res.json().get("url")
    payload = {
        "source_url": source_url,
        "script": {
            "type": "text",
            "input": text,
            "provider": {"type": "elevenlabs", "voice_id": el_voice_id}
        }
    }
    headers_json = {
        "Authorization": f"Basic {d_id_token}",
        "Content-Type": "application/json"
    }
    talk_res = requests.post(f"{DID_BASE}/talks", json=payload, headers=headers_json, timeout=20)
    if talk_res.status_code not in (200, 201):
        return None, f"Помилка створення відео: {talk_res.text}"

    talk_id = talk_res.json().get("id")
    for _ in range(35):
        time.sleep(2)
        chk = requests.get(f"{DID_BASE}/talks/{talk_id}", headers=headers_json, timeout=15).json()
        if chk.get("status") == "done":
            return chk.get("result_url"), None
        if chk.get("status") == "error":
            return None, "D-ID не зміг обробити відео."
    return None, "Час очікування відео вичерпано."

avatar_data = uploaded_avatar.getvalue() if uploaded_avatar else None

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("video_url"):
            st.video(msg["video_url"])
        elif msg.get("audio_bytes"):
            if avatar_data:
                st.image(avatar_data, width=260)
            st.audio(msg["audio_bytes"], format="audio/mp3")
        st.markdown(msg["content"])

user_input = st.chat_input("Напиши свою проблему або запитання...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Клеопатра обмірковує мудрість..."):
            reply_text = ask_gemini(user_input, gemini_key)

        video_url = None
        audio_bytes = None

        if did_key and voice_id and avatar_data:
            with st.spinner("Оживляю персонажа на відео (10–20 сек)..."):
                video_url, err = create_animated_video(reply_text, avatar_data, did_key, voice_id)
                if err:
                    st.warning(err)
        else:
            with st.spinner("Озвучую відповідь..."):
                audio_bytes = asyncio.run(_fallback_tts(reply_text))

        if video_url:
            st.video(video_url)
        elif audio_bytes:
            if avatar_data:
                st.image(avatar_data, width=260)
            st.audio(audio_bytes, format="audio/mp3", autoplay=True)

        st.markdown(reply_text)
        st.session_state.messages.append({
            "role": "assistant",
            "content": reply_text,
            "video_url": video_url,
            "audio_bytes": audio_bytes
        })

