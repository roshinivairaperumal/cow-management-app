import streamlit as st
import os
import tempfile
import requests
import speech_recognition as sr
from deep_translator import GoogleTranslator
from gtts import gTTS

# Set page configuration
st.set_page_config(
    page_title="DairyPro Assistant",
    page_icon="🐮",
    layout="wide"
)

# --- Language map ---
LANG_CODES = {
    "English": "en", "Tamil": "ta", "Hindi": "hi",
    "Telugu": "te", "Kannada": "kn", "Marathi": "mr", "Bengali": "bn"
}

# --- Check if Ollama is running ---
def check_ollama():
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            return True
        else:
            st.sidebar.error(f"Ollama returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        st.sidebar.error("Cannot connect to Ollama. Running in demo mode.")
        return False
    except Exception as e:
        st.sidebar.error(f"Error checking Ollama: {str(e)}")
        return False

# --- Translator ---
def translate_text(text, src_lang='auto', dest_lang='en'):
    try:
        if src_lang == dest_lang or not text.strip():
            return text
        return GoogleTranslator(source=src_lang, target=dest_lang).translate(text)
    except Exception as e:
        st.error(f"Translation error: {str(e)}")
        return text

# --- Session State ---
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'ui_language' not in st.session_state:
    st.session_state.ui_language = "English"
if 'answer_language' not in st.session_state:
    st.session_state.answer_language = "English"

# --- Dairy Expert Prompt ---
DAIRY_EXPERT = {
    "English": "You are DairyPro, an expert in cattle breeds, milk production, nutrition, and farm management. Provide concise, accurate answers.",
    "Tamil": "நீங்கள் பால் மாடுகள், பால் உற்பத்தி, ஊட்டச்சத்து மற்றும் பண்ணை மேலாண்மை குறித்த நிபுணர். துல்லியமான மற்றும் சுருக்கமான பதில்களை வழங்கவும்.",
    "Hindi": "आप डेयरी विशेषज्ञ हैं, जो पशु नस्लों, दूध उत्पादन, पोषण और खेत प्रबंधन में माहिर हैं। संक्षिप्त, सटीक उत्तर प्रदान करें।",
    "Telugu": "మీరు పశువుల జాతులు, పాలు ఉత్పత్తి, పోషణ మరియు పొలం నిర్వహణలో నిపుణుడు. సంక్షిప్తమైన, ఖచ్చితమైన సమాధానాలను అందించండి.",
    "Kannada": "ನೀವು ಡೈರಿ ಪರಿಣಿತರು, ಜಾನುವಾರು ಜಾತಿಗಳು, ಹಾಲು ಉತ್ಪಾದನೆ, ಪೋಷಣೆ ಮತ್ತು ಫಾರ್ಮ್ ನಿರ್ವಹಣೆಯಲ್ಲಿ ನಿಪುಣರು. ಸಂಕ್ಷಿಪ್ತ, ನಿಖರವಾದ ಉತ್ತರಗಳನ್ನು ನೀಡಿ.",
    "Marathi": "तुम्ही डेअरी तज्ज्ञ आहात, जो गुरेढोरे, दूध उत्पादन, पोषण आणि शेत व्यवस्थापनात निपुण आहे. संक्षिप्त, अचूक उत्तरे द्या.",
    "Bengali": "আপনি একজন ডেয়রি বিশেষজ্ঞ, যিনি গবাদি পশুর জাত, দুধ উৎপাদন, পুষ্টি এবং খামার ব্যবস্থাপনায় দক্ষ। সংক্ষিপ্ত, সঠিক উত্তর প্রদান করুন।"
}

# --- Welcome Message ---
if not st.session_state.messages:
    welcome_msg = {
        "English": "Welcome to DairyMate! Ask me anything about cows or dairy farming.",
        "Tamil": "டெயரிமேட்டுக்கு வரவேற்கிறோம்! பசுக்கள் அல்லது பால் விவசாயம் பற்றி எதையும் என்னிடம் கேளுங்கள்.",
        "Hindi": "डेयरीमेट में आपका स्वागत है! गायों या डेयरी फार्मिंग के बारे में कुछ भी पूछें।",
        "Telugu": "డెయిరీమేట్‌కు స్వాగతం! ఆవులు లేదా పాల పెంపకం గురించి ఏదైనా నన్ను అడగండి.",
        "Kannada": "ಡೈರಿಮೇಟ್ಗೆ ಸುಸ್ವಾಗತ! ಹಸುಗಳು ಅಥವಾ ಡೈರಿ ಫಾರ್ಮಿಂಗ್ ಬಗ್ಗೆ ಏನಾದರೂ ನನ್ನನ್ನು ಕೇಳಿ.",
        "Marathi": "डेअरीमेट मध्ये आपले स्वागत आहे! गायी किंवा डेअरी फार्मिंग बद्दल काहीही विचारा.",
        "Bengali": "ডেয়রিমেটে আপনাকে স্বাগতম! গরু বা ডেয়রি ফার্মিং সম্পর্কে কিছু জিজ্ঞাসা করুন।"
    }
    lang = st.session_state.ui_language
    st.session_state.messages.append({"role": "assistant", "content": welcome_msg.get(lang, welcome_msg["English"])})

# --- TTS ---
def tts_play(text: str, lang_code: str):
    try:
        if not text.strip():
            return None
        tts = gTTS(text=text, lang=lang_code)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            tts.save(fp.name)
            return fp.name
    except Exception as e:
        st.error(f"TTS Error: {str(e)}")
        return None

# --- Voice Input ---
def voice_to_text(lang):
    try:
        r = sr.Recognizer()
        with sr.Microphone() as source:
            st.info("Listening... (Speak now)")
            # Adjust for ambient noise and set timeout
            r.adjust_for_ambient_noise(source, duration=1)
            audio = r.listen(source, timeout=10, phrase_time_limit=5)
            st.info("Processing your speech...")
            
            # Use appropriate language code for recognition
            lang_code = 'ta-IN' if lang == "Tamil" else 'hi-IN' if lang == "Hindi" else 'en-US'
            return r.recognize_google(audio, language=lang_code)
    except sr.WaitTimeoutError:
        st.error("Listening timed out. Please try again.")
        return None
    except sr.UnknownValueError:
        st.error("Sorry, I couldn't understand what you said.")
        return None
    except sr.RequestError as e:
        st.error(f"Could not request results from Google Speech Recognition service; {e}")
        return None
    except Exception as e:
        st.error(f"Voice Input Error: {str(e)}")
        return None

# --- Get Response from Llama via Ollama ---
def get_dairy_response(query, lang):
    try:
        # Translate query to English for processing if needed
        translated_query = translate_text(query, dest_lang='en') if lang != "English" else query
        
        # Prepare the prompt for Llama
        prompt = f"{DAIRY_EXPERT.get('English', DAIRY_EXPERT['English'])}\n\nUser: {translated_query}\nAssistant:"
        
        # Call Ollama API with correct endpoint and format
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama2",
                "prompt": prompt,
                "stream": False
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get('response', 'No response received')
            
            # Translate answer back to the requested language if needed
            if lang != "English":
                answer = translate_text(answer, src_lang='en', dest_lang=LANG_CODES.get(lang, 'en'))
            
            return answer
        else:
            return f"Error: Ollama API returned status code {response.status_code}."
            
    except requests.exceptions.Timeout:
        return "Error: Request to Ollama timed out. Please try again."
    except requests.exceptions.ConnectionError:
        return "Error: Cannot connect to Ollama. Please make sure it's running on localhost:11434"
    except Exception as e:
        return f"Error: {str(e)}"

# --- UI ---
st.title("🐮 DairyPro Multilingual Assistant")

# Check if Ollama is available
ollama_available = check_ollama()

if not ollama_available:
    st.warning("Running in demo mode without Ollama. Some features may be limited.")

# Sidebar for settings
with st.sidebar:
    st.header("Settings")
    st.session_state.ui_language = st.selectbox("UI Language", list(LANG_CODES.keys()))
    st.session_state.answer_language = st.selectbox("Answer Language", list(LANG_CODES.keys()))
    
    st.divider()
    st.header("Input Method")
    input_method = st.radio("Choose input method", ["Text", "Voice"], horizontal=True)
    
    st.divider()
    if st.button("🗑️ Clear Conversation"):
        st.session_state.messages = []
        welcome_msg = {
            "English": "Welcome to DairyMate! Ask me anything about cows or dairy farming.",
            "Tamil": "டெயரிமேட்டுக்கு வரவேற்கிறோம்! பசுக்கள் அல்லது பால் விவசாயம் பற்றி எதையும் என்னிடம் கேளுங்கள்.",
            "Hindi": "डेयरीमेट में आपका स्वागत है! गायों या डेयरी फार्मिंग के बारे में कुछ भी पूछें।",
            "Telugu": "డెయిరీమేట్‌కు స్వాగతం! ఆవులు లేదా పాల పెంపకం గురించి ఏదైనా నన్ను అడగండి.",
            "Kannada": "ಡೈरಿಮೇಟ್ಗೆ ಸುಸ్వಾಗತ! ಹಸುಗಳು ಅಥವಾ ಡೈरি ಫಾರ್ಮಿಂಗ್ ಬಗ್ಗೆ ಏನಾದರೂ ನನ್ನನ್ನು ಕೇಳಿ.",
            "Marathi": "डेअरीमेट मध्ये आपले स्वागत आहे! गायी किंవा डेअरी फार्मिंग बद्दल काहीही विचारा.",
            "Bengali": "ডেয়রিমেটে আপনাকে স্বাগতম! গরু বা ডেয়রি ফার্মিং সম্পর্কে কিছু জিজ্ঞাসা করুন।"
        }
        lang = st.session_state.ui_language
        st.session_state.messages.append({"role": "assistant", "content": welcome_msg.get(lang, welcome_msg["English"])})
        st.rerun()

# Display chat messages
chat_container = st.container()
with chat_container:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

# Input section
if input_method == "Voice":
    if st.button("🎤 Speak Question", use_container_width=True):
        user_query = voice_to_text(st.session_state.answer_language)
        if user_query:
            st.session_state.messages.append({"role": "user", "content": user_query})
            with st.spinner("Thinking..."):
                if ollama_available:
                    answer = get_dairy_response(user_query, st.session_state.answer_language)
                else:
                    # Demo response if Ollama is not available
                    demo_responses = {
                        "English": "I'd be happy to help with your dairy farming question! In a real setup, I would provide a detailed answer from the Llama model.",
                        "Tamil": "உங்கள் பால் விவசாய கேள்விக்கு நான் உதவ மகிழ்ச்சியடைவேன்! ஒரு உண்மையான அமைப்பில், லாமா மாதிரியிலிருந்து நான் ஒரு விரிவான பதிலை வழங்குவேன்.",
                        "Hindi": "मैं आपके डेयरी फार्मिंग प्रश्न में आपकी सहायता करके खुश होऊंगा! वास्तविक सेटअप में, मैं लामा मॉडल से एक विस्तृत उत्तर प्रदान करूंगा।",
                        "Telugu": "మీ డెయిరీ ఫార్మింగ్ ప్రశ్నకు నేను సహాయం చేయడానికి సంతోషిస్తాను! నిజమైన సెటప్‌లో, నేను లామా మోడల్ నుండి వివరణాత్మక సమాధానాన్ని అందిస్తాను.",
                        "Kannada": "ನಿಮ್ಮ ಡೈरಿ ಫಾರ್ಮಿಂಗ್ ಪ್ರಶ್ನೆಗೆ ನಾನು ಸಹಾಯ ಮಾಡಲು ಸಂತೋಷಪಡುತ್ತೇನೆ! ನೈಜ ಸೆटಪ್‌ನಲ್ಲಿ, ನಾನು ಲಾಮಾ ಮಾದರಿಯಿಂದ ವಿವರವಾದ ಉತ್ತರವನ್ನು ನೀಡುತ್ತೇನೆ.",
                        "Marathi": "मी तुमच्या डेअरी फार्मिंग प्रश्नात मदत करून आनंदी होईन! वास्तविक सेटअपमध्ये, मी लामा मॉडेलमधून तपशीलवार उत्तर देईन.",
                        "Bengali": "আপনার ডেয়রি ফার্মিং প্রশ্নে আপনাকে সাহায্য করতে আমি খুশি হব! একটি বাস্তব সেটআপে, আমি লামা মডেল থেকে একটি বিস্তৃত উত্তর প্রদান করব।"
                    }
                    answer = demo_responses.get(st.session_state.answer_language, demo_responses["English"])
                st.session_state.messages.append({"role": "assistant", "content": answer})
            st.rerun()
else:
    user_query = st.chat_input("Ask your dairy question...")
    if user_query:
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.spinner("Thinking..."):
            if ollama_available:
                answer = get_dairy_response(user_query, st.session_state.answer_language)
            else:
                # Demo response if Ollama is not available
                demo_responses = {
                    "English": "I'd be happy to help with your dairy farming question! In a real setup, I would provide a detailed answer from the Llama model.",
                    "Tamil": "உங்கள் பால் விவசாய கேள்விக்கு நான் உதவ மகிழ்ச்சியடைவேன்! ஒரு உண்மையான அமைப்பில், லாமா மாதிரியிலிருந்து நான் ஒரு விரிவான பதிலை வழங்குவேன்.",
                    "Hindi": "मैं आपके डेयरी फार्मिंग प्रश्न में आपकी सहायता करके खुश होऊंगा! वास्तविक सेटअप में, मैं लामा मॉडल से एक विस्तृत उत्तर प्रदान करूंगा।",
                    "Telugu": "మీ డెయిరీ ఫార్మింగ్ ప్రశ్నకు నేను సహాయం చేయడానికి సంతోషిస్తాను! నిజమైన సెटప్‌లో, నేను లామా మోడల్ నుండి వివరణాత्मక సమాధానాన్ని అందిస్తాను.",
                    "Kannada": "ನಿಮ್ಮ ಡೈरಿ ಫಾರ್ಮಿಂಗ್ ಪ್ರಶ್ನೆಗೆ ನಾನು ಸಹಾಯ ಮಾಡಲು ಸಂತೋಷಪಡುತ್ತೇನೆ! ನೈಜ ಸೆಟಪ್‌ನಲ್ಲಿ, ನಾನು ಲಾಮಾ ಮಾದರಿಯಿಂದ ವಿವರವಾದ ಉತ್ತರವನ್ನು ನೀಡುತ್ತೇನೆ.",
                    "Marathi": "मी तुमच्या डेअरी फार्मिंग प्रश्नात मदत करून आनंदी होईन! वास्तविक सेटअपमध्ये, मी लामा मॉडेलमधून तपशीलवार उत्तर देईन.",
                    "Bengali": "আপনার ডেয়রি ফার্মিং প্রশ্নে আপনাকে সাহায্য করতে আমি খুশি হব! একটি বাস্তব সেটআপে, আমি লামা মডেল থেকে একটি বিস্তৃত উত্তর প্রদান করব।"
                }
                answer = demo_responses.get(st.session_state.answer_language, demo_responses["English"])
            st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

# Add audio playback for the last response
if st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
    if st.button("🔊 Read Last Response", use_container_width=True):
        audio_file = tts_play(
            st.session_state.messages[-1]["content"], 
            LANG_CODES.get(st.session_state.answer_language, "en")
        )
        if audio_file:
            st.audio(audio_file, format='audio/mp3')

# Add instructions for setting up Ollama
with st.sidebar.expander("Setup Instructions"):
    st.markdown("""
    ### To use the full features of this app:
    
    1. **Install Ollama**: Download from [ollama.ai](https://ollama.ai/)
    2. **Run Ollama**: Open a terminal and run `ollama serve`
    3. **Pull the Llama2 model**: Run `ollama pull llama2`
    4. **Refresh this page** after completing the setup
    
    ### Without Ollama:
    The app will work in demo mode with limited functionality.
    """)