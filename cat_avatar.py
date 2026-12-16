import base64
import streamlit.components.v1 as components

def render_talking_cat(audio_bytes=None):
    b64_audio = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else ""
    
    html_code = f"""
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 10px; background: transparent;">
        <svg id="fluffy-cat" width="220" height="210" viewBox="0 0 220 210" xmlns="http://w3.org">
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
                    /* Легке пританцьовування у спокої */
                    @keyframes idleDance {{
                        0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
                        25% {{ transform: translateY(-4px) rotate(-3deg); }}
                        50% {{ transform: translateY(0px) rotate(0deg); }}
                        75% {{ transform: translateY(-4px) rotate(3deg); }}
                    }}
                    /* Енергійний танець, коли кіт говорить */
                    @keyframes activeDance {{
                        0%, 100% {{ transform: translateY(0px) rotate(-6deg) scale(1.02); }}
                        25% {{ transform: translateY(-10px) rotate(0deg) scale(1.05); }}
                        50% {{ transform: translateY(0px) rotate(6deg) scale(1.02); }}
                        75% {{ transform: translateY(-10px) rotate(0deg) scale(1.05); }}
                    }}
                    @keyframes pawLeftDance {{
                        0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
                        50% {{ transform: translateY(-16px) rotate(-18deg); }}
                    }}
                    @keyframes pawRightDance {{
                        0%, 100% {{ transform: translateY(-16px) rotate(18deg); }}
                        50% {{ transform: translateY(0px) rotate(0deg); }}
                    }}

                    #cat-body {{
                        transform-origin: 110px 140px;
                        animation: idleDance 2.4s infinite ease-in-out;
                    }}
                    #cat-body.speaking {{
                        animation: activeDance 0.65s infinite ease-in-out;
                    }}
                    .eye-group {{ transform-origin: 110px 95px; animation: blink 4.5s infinite; }}
                    .ear-left {{ transform-origin: 65px 55px; animation: earTwitch 6s infinite; }}
                    .paw-left {{ transform-origin: 55px 175px; animation: pawLeftDance 1.2s infinite ease-in-out; }}
                    .paw-right {{ transform-origin: 165px 175px; animation: pawRightDance 1.2s infinite ease-in-out; }}
                </style>
            </defs>

            <g id="cat-body">
                <!-- Пухнасті вуха -->
                <g class="ear-left">
                    <path d="M 45 75 L 38 18 L 88 48 Z" fill="url(#furGrad)" filter="url(#fluff)"/>
                    <path d="M 51 68 L 46 30 L 78 50 Z" fill="#d08770" opacity="0.7"/>
                </g>
                <g>
                    <path d="M 175 75 L 182 18 L 132 48 Z" fill="url(#furGrad)" filter="url(#fluff)"/>
                    <path d="M 169 68 L 174 30 L 142 50 Z" fill="#d08770" opacity="0.7"/>
                </g>

                <!-- Пухнаста голова та щоки -->
                <path d="M 50 90 Q 35 115 45 140 Q 65 172 110 172 Q 155 172 175 140 Q 185 115 170 90 Q 165 45 110 45 Q 55 45 50 90 Z" 
                      fill="url(#furGrad)" filter="url(#fluff)"/>
                
                <!-- Пухнаста гривка -->
                <path d="M 95 46 L 105 32 L 112 44 L 122 34 L 126 47 Z" fill="#3b4252" filter="url(#fluff)"/>

                <!-- Очі -->
                <g class="eye-group">
                    <ellipse cx="80" cy="95" rx="15" ry="17" fill="#ebcb8b"/>
                    <ellipse cx="140" cy="95" rx="15" ry="17" fill="#ebcb8b"/>
                    <ellipse cx="80" cy="95" rx="6" ry="13" fill="#0b0e14"/>
                    <ellipse cx="140" cy="95" rx="6" ry="13" fill="#0b0e14"/>
                    <circle cx="76" cy="89" r="3.5" fill="#ffffff"/>
                    <circle cx="136" cy="89" r="3.5" fill="#ffffff"/>
                </g>

                <!-- Носик -->
                <path d="M 102 118 Q 110 115 118 118 L 110 127 Z" fill="#bf616a"/>

                <!-- Рот -->
                <ellipse id="cat-mouth" cx="110" cy="136" rx="11" ry="2" fill="#4c1d24" stroke="#15181e" stroke-width="2"/>
                
                <!-- Мордочка -->
                <path d="M 110 127 Q 98 138 88 131" fill="none" stroke="#88c0d0" stroke-width="2" stroke-linecap="round"/>
                <path d="M 110 127 Q 122 138 132 131" fill="none" stroke="#88c0d0" stroke-width="2" stroke-linecap="round"/>

                <!-- Вуса -->
                <line x1="75" y1="125" x2="25" y2="118" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
                <line x1="75" y1="132" x2="22" y2="134" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
                <line x1="145" y1="125" x2="195" y2="118" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>
                <line x1="145" y1="132" x2="198" y2="134" stroke="#d8dee9" stroke-width="1.5" opacity="0.7"/>

                <!-- Танцюючі лапки -->
                <g class="paw-left">
                    <ellipse cx="52" cy="175" rx="16" ry="13" fill="url(#furGrad)" filter="url(#fluff)"/>
                    <circle cx="46" cy="172" r="3" fill="#d08770" opacity="0.8"/>
                    <circle cx="52" cy="170" r="3" fill="#d08770" opacity="0.8"/>
                    <circle cx="58" cy="172" r="3" fill="#d08770" opacity="0.8"/>
                </g>
                <g class="paw-right">
                    <ellipse cx="168" cy="175" rx="16" ry="13" fill="url(#furGrad)" filter="url(#fluff)"/>
                    <circle cx="162" cy="172" r="3" fill="#d08770" opacity="0.8"/>
                    <circle cx="168" cy="170" r="3" fill="#d08770" opacity="0.8"/>
                    <circle cx="174" cy="172" r="3" fill="#d08770" opacity="0.8"/>
                </g>
            </g>
        </svg>

        {f'<audio id="cat-voice" autoplay controls style="height: 32px; margin-top: 4px; opacity: 0.85;"><source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3"></audio>' if b64_audio else ''}
    </div>

    <script>
        const audio = document.getElementById('cat-voice');
        const mouth = document.getElementById('cat-mouth');
        const catBody = document.getElementById('cat-body');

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
                    catBody.classList.add('speaking');
                    analyser.getByteFrequencyData(dataArray);
                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) {{
                        sum += dataArray[i];
                    }}
                    let avg = sum / dataArray.length;
                    let openRy = Math.min(18, Math.max(2, (avg / 90) * 18));
                    mouth.setAttribute('ry', openRy.toFixed(1));
                }} else {{
                    catBody.classList.remove('speaking');
                    mouth.setAttribute('ry', '2');
                }}
                requestAnimationFrame(animateMouth);
            }}

            audio.onplay = () => {{
                if (ctx.state === 'suspended') ctx.resume();
                animateMouth();
            }};
            audio.onended = () => {{
                catBody.classList.remove('speaking');
                mouth.setAttribute('ry', '2');
            }};
        }}
    </script>
    """
    components.html(html_code, height=260)
    
