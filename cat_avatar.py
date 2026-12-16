import base64
import streamlit.components.v1 as components

def render_talking_cat(audio_bytes=None):
    b64_audio = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else ""
    
    html_code = f"""
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 10px; background: transparent;">
        <svg id="fluffy-cat" width="180" height="170" viewBox="0 0 200 190" xmlns="http://w3.org">
            <defs>
                <radialGradient id="furGrad" cx="50%" cy="45%" r="55%">
                    <stop offset="0%" stop-color="#3b4252"/>
                    <stop offset="70%" stop-color="#242933"/>
                    <stop offset="100%" stop-color="#15181e"/>
                </radialGradient>
                <filter id="fluff" x="-10%" y="-10%" width="120%" height="120%">
                    <feTurbulence type="fractalNoise" baseFrequency="0.08" numOctaves="3" result="noise"/>
                    <feDisplacementMap in="SourceGraphic" in2="noise" scale="5" xChannelSelector="R" yChannelSelector="G"/>
                </filter>
                <style>
                    @keyframes blink {{
                        0%, 94%, 100% {{ transform: scaleY(1); }}
                        97% {{ transform: scaleY(0.08); }}
                    }}
                    @keyframes earTwitch {{
                        0%, 90%, 100% {{ transform: rotate(0deg); }}
                        93% {{ transform: rotate(-6deg); }}
                        96% {{ transform: rotate(3deg); }}
                    }}
                    .eye-group {{ transform-origin: 100px 95px; animation: blink 4.5s infinite; }}
                    .ear-left {{ transform-origin: 55px 55px; animation: earTwitch 6s infinite; }}
                </style>
            </defs>

            <!-- Пухнасті вуха -->
            <g class="ear-left">
                <path d="M 35 75 L 28 18 L 78 48 Z" fill="url(#furGrad)" filter="url(#fluff)"/>
                <path d="M 41 68 L 36 30 L 68 50 Z" fill="#d08770" opacity="0.7"/>
            </g>
            <g>
                <path d="M 165 75 L 172 18 L 122 48 Z" fill="url(#furGrad)" filter="url(#fluff)"/>
                <path d="M 159 68 L 164 30 L 132 50 Z" fill="#d08770" opacity="0.7"/>
            </g>

            <!-- Пухнаста голова та щоки -->
            <path d="M 40 90 Q 25 115 35 140 Q 55 172 100 172 Q 145 172 165 140 Q 175 115 160 90 Q 155 45 100 45 Q 45 45 40 90 Z" 
                  fill="url(#furGrad)" filter="url(#fluff)"/>
            
            <!-- Пухнаста гривка на маківці -->
            <path d="M 85 46 L 95 32 L 102 44 L 112 34 L 116 47 Z" fill="#3b4252" filter="url(#fluff)"/>

            <!-- Очі -->
            <g class="eye-group">
                <ellipse cx="70" cy="95" rx="15" ry="17" fill="#ebcb8b"/>
                <ellipse cx="130" cy="95" rx="15" ry="17" fill="#ebcb8b"/>
                <ellipse cx="70" cy="95" rx="6" ry="13" fill="#0b0e14"/>
                <ellipse cx="130" cy="95" rx="6" ry="13" fill="#0b0e14"/>
                <circle cx="66" cy="89" r="3.5" fill="#ffffff"/>
                <circle cx="126" cy="89" r="3.5" fill="#ffffff"/>
            </g>

            <!-- Носик -->
            <path d="M 92 118 Q 100 115 108 118 L 100 127 Z" fill="#bf616a"/>

            <!-- Рот (анімується голосом) -->
            <ellipse id="cat-mouth" cx="100" cy="136" rx="11" ry="2" fill="#4c1d24" stroke="#15181e" stroke-width="2"/>
            
            <!-- Мордочка (щічки) -->
            <path d="M 100 127 Q 88 138 78 131" fill="none" stroke="#88c0d0" stroke-width="2" stroke-linecap="round"/>
            <path d="M 100 127 Q 112 138 122 131" fill="none" stroke="#88c0d0" stroke-width="2" stroke-linecap="round"/>

            <!-- Вуса -->
            <line x1="65" y1="125" x2="15" y2="118" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
            <line x1="65" y1="132" x2="12" y2="134" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
            <line x1="135" y1="125" x2="185" y2="118" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
            <line x1="135" y1="132" x2="188" y2="134" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
        </svg>

        {f'<audio id="cat-voice" autoplay controls style="height: 32px; margin-top: 6px; opacity: 0.85;"><source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3"></audio>' if b64_audio else ''}
    </div>

    <script>
        const audio = document.getElementById('cat-voice');
        const mouth = document.getElementById('cat-mouth');

        if (audio && mouth) {{
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            const ctx = new AudioContext();
            const src = ctx.createMediaElementSource(audio);
            const analyser = ctx.createAnalyser();
            src.connect(analyser);
            analyser.connect(ctx.destination);
            analyser.fftSize = 64;
            const dataArray = new Uint8Array(analyser.frequencyBinCount);

            function animateMouth() {{
                if (!audio.paused && !audio.ended) {{
                    analyser.getByteFrequencyData(dataArray);
                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) {{
                        sum += dataArray[i];
                    }}
                    let avg = sum / dataArray.length;
                    let openRy = Math.min(18, Math.max(2, (avg / 90) * 18));
                    mouth.setAttribute('ry', openRy.toFixed(1));
                }} else {{
                    mouth.setAttribute('ry', '2');
                }}
                requestAnimationFrame(animateMouth);
            }}

            audio.onplay = () => {{
                if (ctx.state === 'suspended') ctx.resume();
                animateMouth();
            }};
            audio.onended = () => mouth.setAttribute('ry', '2');
        }}
    </script>
    """
    components.html(html_code, height=225)
  
