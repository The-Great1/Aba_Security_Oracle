import google.generativeai as genai
import json
import requests
import os

from dotenv import load_dotenv; load_dotenv()
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash')

def run_gpt_oss_brain(query):
    # Clearer prompt so Gemini talks about physical crimes, not cyber
    prompt = f"You are a security analyst for Aba city in Nigeria. Focus ONLY on physical street crimes like robbery, kidnapping, vandalism, murder, etc. Use our news tool for real-time data when the query has the word 'latest'. User query: {query}"
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.7),
            safety_settings={
                genai.types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: genai.types.HarmBlockThreshold.BLOCK_NONE,
            }
        )
        response_text = response.text if response.text else ""
    except Exception as e:
        response_text = f"Gemini error: {str(e)}"

    # Call news tool if "latest" is in query
    if "latest" in query.lower():
        try:
            tool_result = requests.post("http://127.0.0.1:8000/tool/web_search", json={"query": query}).json()
            response_text += "\n\nRecent news headlines:\n" + "\n".join(tool_result)
        except:
            response_text += "\n\nNews tool unavailable."

    # Run analysis and append clean JSON
    from engine.engine import run_full_analysis
    analysis = run_full_analysis(query)
    response_text += "\n" + json.dumps(analysis, indent=2)  # Clean JSON, no [] mess

    return response_text