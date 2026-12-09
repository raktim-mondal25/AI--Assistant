import google.generativeai as genai
import eel

from engine.command import speak
from engine.config import ASSISTANT_NAME, LLM_KEY
from engine.helper import markdown_to_text


def geminai(query):
    if not LLM_KEY:
        message = (
            "Gemini is not configured. Set GEMINI_API_KEY in PowerShell "
            "and restart Friday."
        )
        print(message)
        speak(message)
        return

    try:
        query = query.replace(ASSISTANT_NAME, "")
        query = query.replace("search", "")
        genai.configure(api_key=LLM_KEY)
        model = genai.GenerativeModel("gemini-3.6-flash")
        response = model.generate_content(query)
        if not response.text:
            speak("Gemini returned an empty response. Please try again.")
            return
        filtered_text = markdown_to_text(response.text)
        eel.DisplayMessage(filtered_text)
        eel.receiverText(filtered_text)
        eel.speakAssistantResponse(filtered_text)
    except Exception as error:
        print("Gemini error:", error)
        speak("I couldn't get a response from Gemini. Check the API key and internet connection.")
