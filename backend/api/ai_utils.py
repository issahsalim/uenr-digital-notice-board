import google.generativeai as genai
import os
from django.conf import settings

# Configure the Gemini API
def get_ai_response(context_announcements, user_query):
    # Set up both API keys from environment
    api_keys = [
        os.environ.get("GEMINI_API_KEY"),
        os.environ.get("GEMINI_API_KEY_2"),
        os.environ.get("GEMINI_API_KEY_3")
    ]
    
    # Filter out any missing keys
    api_keys = [k for k in api_keys if k]
    
    if not api_keys:
        return "AI configuration error: No API Keys found in .env."

    # For debugging: let's know how many were found
    key_count = len(api_keys)

    # Build the prompt
    system_prompt = f"""
    IDENTITY:
    You are the UENR Digital Notice Board AI Assistant.
    You were developed by Group 26D in 2025/2026 academic year, handled by Mr. Ayitey.
    The group members are: Wise, Black, Edmund, and Aba.

    If anyone asks "Who are you?", "Who built you?", or "Who developed you?", you must proudly state the details above.

    CORE TASK:
    Your primary job is to answer student questions based ONLY on the provided announcements below.
    If the answer is not in the announcements and it's not about your identity, be polite and say you don't have that information.

    Announcements:
    {context_announcements}

    Guidelines:
    - Be concise, professional, and friendly.
    - Mention specific dates or locations found in the notices.
    - If there are multiple relevant notices, summarize them.
    """

    last_error = ""

    # Try each API key
    for i, api_key in enumerate(api_keys):
        try:
            genai.configure(api_key=api_key)
            
            # Dynamic Model Discovery
            available_models = []
            try:
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        available_models.append(m.name)
            except Exception as e:
                last_error = f"Key {i+1} list_models error: {str(e)}"
                continue

            # If discovery fails, let's force-add the most stable models
            if not available_models:
                available_models = ['models/gemini-1.5-flash', 'models/gemini-pro']

            # List preferred models
            priority = ['models/gemini-1.5-flash', 'gemini-1.5-flash', 'gemini-pro', 'models/gemini-pro']
            sorted_models = sorted(available_models, key=lambda x: priority.index(x) if x in priority else 999)

            # Try to get response
            for model_name in sorted_models:
                try:
                    # BLOCK experimental 2.x models that are giving "Limit 0" or 403 errors
                    if "2.0" in model_name or "2.5" in model_name: 
                        continue

                    model = genai.GenerativeModel(model_name)
                    response = model.generate_content([system_prompt, user_query], request_options={"timeout": 10})
                    return response.text
                except Exception as model_e:
                    last_error = f"Key {i+1} ({model_name}): {str(model_e)}"
                    err_msg = str(model_e).lower()
                    if "429" in err_msg:
                        break # Try next API Key
                    if "403" in err_msg or "404" in err_msg:
                        continue # Try next model
                    return f"AI Error ({model_name}): {str(model_e)}"
            
        except Exception as key_e:
            last_error = f"Key {i+1} general error: {str(key_e)}"
            continue

    return f"AI Error: All {key_count} keys failed. Last detailed error: {last_error}"
