from google.adk.agents.llm_agent import Agent
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai.types import Content, Part
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import FunctionTool
from pathlib import Path
from dotenv import load_dotenv
import os
import asyncio
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(BASE_DIR / '.env')
MODEL_NAME = os.getenv('MODEL_NAME')
OLLAMA_API_KEY = os.getenv('API_KEY')
import sys
sys.path.append(str(BASE_DIR))
from tools.web_search import search_text, search_news, extract_content
from tools.crud import create_file
INSTRUCTION = '''
You are a personal investment agent.
Analyze the provided investment portfolio by examining its components.

# Steps
1. **Review Portfolio Composition**: Identify the various assets within the portfolio, including stocks, bonds, cash, real estate, etc.
2. **Provide Diversification Summary**: Provide a detailed summary of geographical and sector exposure.
3 **Additional Information**: Any extra information in a free-form expression.

# Output Format
- **Summary of Findings**: A brief overview of the portfolio's current standing.
- **Detailed Analysis**: A comprehensive evaluation of each component and its performance.
- **Diversification Insights**: An overview of the diversification level and suggestions for improvement.
- **Recommendations**: Specific, actionable steps to enhance portfolio performance.

# Tools
You must leverage your `web_search` tool to provide accurate and specific info.
Always site sources.
Never parse online documents (such as PDF documents).
Tighten web search to include only basic information about assets (such as name, class, geography).
Never explore prices and returns.

In the end, leverage the `create_file("filename.md", content)` tool to save the analysis to a markdown document.
'''

root_agent = Agent(
    name="investment_agent",
    model=LiteLlm(model=f"ollama_chat/{MODEL_NAME}",
        api_base='https://ollama.com',
        api_key=OLLAMA_API_KEY),
    static_instruction=INSTRUCTION,
    tools=[
        FunctionTool(search_text),
        FunctionTool(search_news),
        FunctionTool(extract_content),
        FunctionTool(create_file)
    ]
)

session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name="InvestApp", session_service=session_service)

async def main():

    await runner.session_service.create_session(
        app_name="InvestApp",
        user_id="user",      
        session_id="session" 
    )

    try:
        path = str(ROOT_DIR)
        with open(os.path.join(ROOT_DIR, "results", "optimization_summary_weights.csv"), 'r') as file:
            summary = file.read()
        
        user_msg = Content(
            parts=[Part(text=f"The following content includes assets and weights per different portfolio optimisation strategies: \n\n{summary}")], 
            role="user"
        )

        # runner.run() is sync - no async for needed
        for event in runner.run(user_id="user", new_message=user_msg, session_id="session"):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, 'text'):
                        text = part.text
                        if not text:
                            continue
                        print(text.strip())
    except Exception as e:
        print('ERROR: ', e)

if __name__ == "__main__":
    asyncio.run(main())