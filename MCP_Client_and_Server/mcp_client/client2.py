
import os
import json
import asyncio
import streamlit as st

from dotenv import load_dotenv

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="MCP AI Agent",
    page_icon="🤖",
    layout="wide"
)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


# ==========================================
# 2. MCP SERVER CONFIGURATION
# ==========================================

SERVERS = {

    "math": {
        "transport": "stdio",
        "command": (
            r"C:\Users\PRATHAMESH PATIL\AppData\Local"
            r"\Programs\Python\Python311\Scripts\uv.exe"
        ),
        "args": [
            "run",
            "fastmcp",
            "run",
            r"D:\Bajarang\MCP\MCP_Client_and_Server"
            r"\mcp_math_server\main.py"
        ]
    },

    "expense": {
        "transport": "streamable_http",
        "url": "https://splendid-gold-dingo.fastmcp.app/mcp"
    },

    "manim-server": {
        "transport": "stdio",

        "command": (
            r"C:\Users\PRATHAMESH PATIL\AppData\Local"
            r"\Programs\Python\Python311\python.exe"
        ),

        "args": [
            r"C:\Users\PRATHAMESH PATIL\OneDrive\Desktop"
            r"\manim-mcp-server\src\manim_server.py"
        ],

        "env": {
            "MANIM_EXECUTABLE": (
                r"C:\Users\PRATHAMESH PATIL\AppData\Local"
                r"\Programs\Python\Python311\Scripts\manim.exe"
            )
        }
    }
}


# ==========================================
# 3. EXTRACT CLEAN TEXT FROM MCP RESPONSE
# ==========================================

def extract_text(content):

    if content is None:
        return ""

    # Direct string response
    if isinstance(content, str):
        return content

    # List response
    if isinstance(content, list):

        results = []

        for item in content:

            extracted = extract_text(item)

            if extracted:
                results.append(extracted)

        return "\n".join(results)

    # Dictionary response
    if isinstance(content, dict):

        if content.get("type") == "text":
            return str(content.get("text", ""))

        if "text" in content:
            return str(content["text"])

        # Ignore metadata and signatures
        return json.dumps(content, default=str)

    return str(content)


# ==========================================
# 4. SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ==========================================
# 5. MCP + GEMINI AGENT
# ==========================================

async def run_agent(user_prompt, conversation_history):

    if not GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is missing. "
            "Please configure your .env file."
        )

    # Initialize MCP client
    client = MultiServerMCPClient(SERVERS)

    # Get all MCP tools
    tools = await client.get_tools()

    if not tools:
        raise RuntimeError("No MCP tools were found.")

    named_tools = {
        tool.name: tool
        for tool in tools
    }

    # Initialize Gemini
    llm = ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0
    )

    # Bind tools to Gemini
    llm_with_tools = llm.bind_tools(tools)

    tool_names = list(named_tools.keys())

    # Prepare conversation history
    messages = conversation_history.copy()

    messages.append(
        HumanMessage(content=user_prompt)
    )

    executed_tools = []

    # Tool calling loop
    max_iterations = 5

    for iteration in range(max_iterations):

        response = await llm_with_tools.ainvoke(messages)

        messages.append(response)

        # No tool requested
        if not response.tool_calls:

            final_answer = extract_text(response.content)

            return (
                final_answer,
                executed_tools,
                tool_names,
                messages
            )

        # Execute MCP tools
        for tc in response.tool_calls:

            selected_tool = tc["name"]

            selected_tool_args = tc.get("args") or {}

            selected_tool_id = tc["id"]

            executed_tools.append(selected_tool)

            try:

                if selected_tool not in named_tools:

                    raise ValueError(
                        f"Tool {selected_tool} not found."
                    )

                # Execute selected MCP tool
                result = await named_tools[
                    selected_tool
                ].ainvoke(selected_tool_args)

                # Extract only clean text
                tool_result = extract_text(result)

                if not tool_result:
                    tool_result = "Tool executed successfully."

            except Exception as e:

                tool_result = f"Tool execution error: {str(e)}"

            # Send clean result to Gemini
            messages.append(
                ToolMessage(
                    tool_call_id=selected_tool_id,
                    content=tool_result
                )
            )

    return (
        "Maximum tool execution iterations reached.",
        executed_tools,
        tool_names,
        messages
    )


# ==========================================
# 6. STREAMLIT UI
# ==========================================

st.title("🤖 MCP AI Agent")

st.caption(
    "Powered by Google Gemini, LangChain, "
    "FastMCP and Streamlit"
)

st.divider()


# ==========================================
# 7. SIDEBAR
# ==========================================

with st.sidebar:

    st.title("⚙️ MCP Configuration")

    if GOOGLE_API_KEY:

        st.success("Gemini configuration loaded")

    else:

        st.error("Gemini API key missing")

    st.markdown("### Connected MCP Servers")

    st.write("🧮 Math MCP Server")
    st.write("💰 Expense MCP Server")
    st.write("🎬 Manim MCP Server")

    st.divider()

    st.markdown("### Actions")

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.chat_history = []

        st.rerun()

    st.markdown("---")

    st.caption("MCP AI Agent | Built with Streamlit")


# ==========================================
# 8. DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("tools"):

            with st.expander("🔧 Tools executed"):

                for tool_name in message["tools"]:

                    st.write(f"✅ {tool_name}")


# ==========================================
# 9. CHAT INPUT
# ==========================================

user_prompt = st.chat_input(
    "Ask me anything... Math, Expenses, Manim..."
)


if user_prompt:

    # Display user message
    with st.chat_message("user"):

        st.markdown(user_prompt)

    st.session_state.messages.append({
        "role": "user",
        "content": user_prompt
    })

    # Generate assistant response
    with st.chat_message("assistant"):

        with st.spinner(
            "Gemini is processing your request..."
        ):

            try:

                (
                    response,
                    executed_tools,
                    tool_names,
                    updated_history
                ) = asyncio.run(
                    run_agent(
                        user_prompt,
                        st.session_state.chat_history
                    )
                )

                # Extract final clean answer
                response_text = extract_text(response)

                # Display only actual answer
                st.markdown(response_text)

                # Show executed tools
                if executed_tools:

                    with st.expander("🔧 Tools executed"):

                        for tool in executed_tools:

                            st.write(f"✅ {tool}")

                # Save conversation history
                st.session_state.chat_history = updated_history

                st.session_state.messages.append({

                    "role": "assistant",

                    "content": response_text,

                    "tools": executed_tools

                })

            except Exception as e:

                error_message = f"Error: {str(e)}"

                st.error(error_message)

                st.session_state.messages.append({

                    "role": "assistant",

                    "content": error_message

                })
