"""VoiceLedger – voice input/output.

Speech-to-text : the free Google Web Speech API through the SpeechRecognition library
                 (no API key, needs internet). Supports English, Hindi and Telugu.
Text-to-speech : the browser's built-in speechSynthesis (free, works offline).
"""
import io
import json

import streamlit.components.v1 as components

LANGS = {"English (India)": "en-IN", "हिन्दी (Hindi)": "hi-IN", "తెలుగు (Telugu)": "te-IN"}


def transcribe(wav_bytes, lang_code):
    """Returns (text, error). Exactly one of them is None."""
    try:
        import speech_recognition as sr
    except ImportError:
        return None, "The SpeechRecognition library is not installed. Run: pip install SpeechRecognition"
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
    except Exception as exc:
        return None, f"I could not read that recording ({exc}). Please record again."
    try:
        return recognizer.recognize_google(audio, language=lang_code), None
    except sr.UnknownValueError:
        return None, "I couldn't understand the audio. Please speak clearly and try again, or type the command below."
    except sr.RequestError:
        return None, ("The speech service could not be reached. Check your internet connection — "
                      "you can still type commands or tap an example below.")
    except Exception as exc:
        return None, f"Speech recognition failed: {exc}"


def speak(text, auto=True, height=52):
    """Show a 'Hear response' button and (optionally) read the text aloud in the browser."""
    safe = json.dumps(text).replace("</", "<\\/")
    html = f"""
    <div style="font-family:sans-serif">
      <button id="b" style="background:#F0FDFA;color:#0F766E;border:1px solid #99F6E4;border-radius:999px;
        padding:7px 18px;font-size:13.5px;cursor:pointer;font-weight:600;display:inline-flex;align-items:center;gap:6px">🔊 Hear audio response</button>
    </div>
    <script>
      const msg = {safe};
      function say() {{
        try {{
          const u = new SpeechSynthesisUtterance(msg);
          u.lang = 'en-IN'; u.rate = 0.95;
          window.speechSynthesis.cancel(); window.speechSynthesis.speak(u);
        }} catch (e) {{}}
      }}
      document.getElementById('b').onclick = say;
      {"say();" if auto else ""}
    </script>"""
    components.html(html, height=height)
