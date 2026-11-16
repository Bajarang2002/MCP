
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import ToolMessage
import json

load_dotenv()


SERVERS = {
    "math": {
        "transport": "stdio",
        "command": "C://Users//PRATHAMESH PATIL//AppData//Local//Programs//Python//Python311//Scripts//uv.exe",
        "args": [
            "run",
            "fastmcp",
            "run",
            "D://Bajarang//MCP//MCP_Client_and_Server//mcp_math_server//main.py"
        ]
    },

    "expense": {
        "transport": "streamable_http",
        "url": "https://splendid-gold-dingo.fastmcp.app/mcp"
    },

    "manim-server": {
        "transport": "stdio",
        "command": "C://Users//PRATHAMESH PATIL//AppData//Local//Programs//Python//Python311//python.exe",
        "args": [
            "C://Users//PRATHAMESH PATIL//OneDrive//Desktop//manim-mcp-server//src//manim_server.py"
        ],
        "env": {
            "MANIM_EXECUTABLE": "C://Users//PRATHAMESH PATIL//AppData//Local//Programs//Python//Python311//Scripts//manim.exe"
        }
    }
}


# Extract only text from MCP and LLM responses
def extract_text(content):

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        results = []

        for item in content:
            results.append(extract_text(item))

        return "\n".join(filter(None, results))

    if isinstance(content, dict):

        if content.get("type") == "text":
            return content.get("text", "")

        if "text" in content:
            return str(content["text"])

    return ""


async def main():

    # Initialize MCP client
    client = MultiServerMCPClient(SERVERS)

    # Get all available tools
    tools = await client.get_tools()

    named_tools = {
        tool.name: tool
        for tool in tools
    }

    print("Available tools:", list(named_tools.keys()))

    # Initialize Gemini
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite"
    )

    llm_with_tools = llm.bind_tools(tools)

    # User prompt
    prompt = "Please draw the triangle rotating in one place using Manim."

    # Get LLM response
    response = await llm_with_tools.ainvoke(prompt)

    # Check whether LLM selected any tools
    if not getattr(response, "tool_calls", None):

        print("\nAnswer:")
        print(extract_text(response.content))
        return

    # Execute selected MCP tools
    tool_messages = []

    for tc in response.tool_calls:

        selected_tool = tc["name"]
        selected_tool_args = tc.get("args") or {}
        selected_tool_id = tc["id"]

        print(f"\nExecuting tool: {selected_tool}")

        result = await named_tools[selected_tool].ainvoke(
            selected_tool_args
        )

        # Extract only text from MCP response
        clean_result = extract_text(result)

        # Pass clean result to Gemini
        tool_messages.append(
            ToolMessage(
                tool_call_id=selected_tool_id,
                content=clean_result
            )
        )

    # Get final response from Gemini
    final_response = await llm_with_tools.ainvoke(
        [prompt, response, *tool_messages]
    )

    # Display only the final answer
    print("\nFinal Answer:")
    print(extract_text(final_response.content))


if __name__ == "__main__":
    asyncio.run(main())
