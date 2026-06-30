import os
from dotenv import load_dotenv
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

load_dotenv()
api_key = os.environ.get("GOOGLE_API_KEY")
genai.configure(api_key=api_key)

def search_tool(query: str):
    """A simple tool to test tool calling."""
    return f"Result for {query}"

models = [
    'gemini-2.5-flash', 
    'gemini-2.0-flash', 
    'gemini-2.0-flash-lite',
    'gemini-2.5-flash-lite', 
    'gemini-3.5-flash',
    'gemini-flash-latest',
    'gemini-pro-latest'
]

print("Testing models...")
working_models = []
for m in models:
    print(f"\n--- Testing {m} ---")
    try:
        llm = ChatGoogleGenerativeAI(
            model=m,
            google_api_key=api_key,
            temperature=0,
            max_retries=0
        )
        llm_with_tools = llm.bind_tools([search_tool])
        msg = llm_with_tools.invoke([HumanMessage(content="Search for apple")])
        print(f"Success! Tool calls: {msg.tool_calls}")
        working_models.append(m)
        break
    except Exception as e:
        err_msg = str(e)
        if "429" in err_msg or "Quota" in err_msg:
            print(f"Error: Quota Exceeded (429)")
        elif "thought_signature" in err_msg:
            print(f"Error: thought_signature missing")
        elif "404" in err_msg:
            print(f"Error: Model not found (404)")
        else:
            print(f"Error: {e}")

print(f"\nWorking models found: {working_models}")
