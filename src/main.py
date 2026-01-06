"""MCP agent loop for search tasks."""

import asyncio
import json
import os
import time
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from llm_client import LlamaCppClient

# MCP server configurations
# Each server provides different tools
MCP_SERVERS = [
    {
        "name": "google-search",
        # Workaround: this server prints a non-JSON startup message to stdout.
        # Use stdbuf to disable buffering and tail to skip the first line.
        "command": "stdbuf",
        "args": ["-oL", "bash", "-c", "npx -y @adenot/mcp-google-search | tail -n +2"],
        "env_vars": ["GOOGLE_API_KEY", "GOOGLE_SEARCH_ENGINE_ID"],
    },
    {
        "name": "fetch",
        "command": "python3",
        "args": ["-m", "mcp_server_fetch"],
        "env_vars": [],
    },
]

MAX_ITERATIONS = 10
TEST_QUERY = "Who is the current President of the USA?"

SYSTEM_PROMPT = """You are a helpful assistant with access to search tools.
Use the available tools to find information and answer user questions.
When you have enough information to answer, respond directly without using tools.
Aim to use no more than 3 web page fetches.
"""


def mcp_tool_to_openai(mcp_tool) -> dict:
    """Convert an MCP tool definition to OpenAI format.

    Args:
        mcp_tool: MCP tool object with name, description, and inputSchema.

    Returns:
        Tool definition in OpenAI function calling format.
    """
    return {
        "type": "function",
        "function": {
            "name": mcp_tool.name,
            "description": mcp_tool.description or "",
            "parameters": mcp_tool.inputSchema,
        },
    }


async def create_mcp_clients() -> tuple[dict[str, ClientSession], AsyncExitStack]:
    """Create and initialize MCP client connections for all configured servers.

    Returns:
        Tuple of (tool_to_session_map, exit_stack) for the MCP connections.
        The map allows looking up which session to use for each tool.
        The exit_stack must be closed when done.

    Raises:
        RuntimeError: If required environment variables are not set.
    """
    exit_stack = AsyncExitStack()
    tool_to_session = {}

    for server_config in MCP_SERVERS:
        print(f"Connecting to MCP server: {server_config['name']}...")

        env_dict = {}
        for env_var in server_config["env_vars"]:
            value = os.environ.get(env_var)
            if not value:
                raise RuntimeError(f"{env_var} environment variable must be set")
            env_dict[env_var] = value

        server_params = StdioServerParameters(
            command=server_config["command"],
            args=server_config["args"],
            env=env_dict if env_dict else None,
        )

        print(f"  Starting server process...")
        stdio_transport = await exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        print(f"  Initializing session...")
        session = await exit_stack.enter_async_context(ClientSession(*stdio_transport))
        await session.initialize()

        print(f"  Listing tools...")
        # Get tools from this session and map them
        tools_response = await session.list_tools()
        for tool in tools_response.tools:
            tool_to_session[tool.name] = session

        print(f"  ✓ Connected to MCP server: {server_config['name']}")

    return tool_to_session, exit_stack


async def execute_tool(
    tool_to_session: dict[str, ClientSession], tool_name: str, arguments: dict
) -> str:
    """Execute a tool via MCP and return the result as a string.

    Args:
        tool_to_session: Map of tool names to their sessions.
        tool_name: Name of the tool to execute.
        arguments: Arguments to pass to the tool.

    Returns:
        The tool result as a string.

    Raises:
        RuntimeError: If the tool is not found in the mapping.
    """
    session = tool_to_session.get(tool_name)
    if not session:
        raise RuntimeError(f"Tool '{tool_name}' not found in any MCP server")

    result = await session.call_tool(tool_name, arguments)

    print(f"\n--- RAW TOOL RESPONSE ---")
    print(f"Result type: {type(result)}")
    print(f"Result content: {result.content}")
    print(f"Content items: {len(result.content)}")

    content_parts = []
    for i, content in enumerate(result.content):
        print(f"  Item {i}: type={type(content)}, hasattr(text)={hasattr(content, 'text')}")
        if hasattr(content, "text"):
            text = content.text
            print(f"  Text preview: {text[:200]}...")
            content_parts.append(text)
        else:
            content_parts.append(str(content))

    return "\n".join(content_parts)


async def run_agent_loop(user_query: str) -> None:
    """Run the agent loop for a user query.

    Args:
        user_query: The user's question or task.
    """
    print(f"Query: {user_query}\n")

    tool_to_session, exit_stack = await create_mcp_clients()

    try:
        # Build the list of all tools by querying each unique session once
        all_tools = []
        seen_sessions = set()
        for tool_name, session in tool_to_session.items():
            if session not in seen_sessions:
                tools_response = await session.list_tools()
                all_tools.extend(tools_response.tools)
                seen_sessions.add(session)

        # Filter out read_webpage to force LLM to use fetch tool instead
        filtered_tools = [tool for tool in all_tools if tool.name != "read_webpage"]
        openai_tools = [mcp_tool_to_openai(tool) for tool in filtered_tools]

        print(f"\n--- AVAILABLE TOOLS ---")
        for tool in openai_tools:
            func = tool["function"]
            print(f"\n{func['name']}:")
            print(f"  Description: {func['description']}")
            print(f"  Parameters: {json.dumps(func['parameters'], indent=4)}")
        # exit()

        llm = LlamaCppClient()

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query},
        ]

        for iteration in range(MAX_ITERATIONS):
            print(f"\n{'='*60}")
            print(f"ITERATION {iteration + 1}")
            print(f"{'='*60}")

            print(f"\n--- PROMPT ---")
            for msg in messages:
                role = msg.get("role", "unknown")
                if role == "tool":
                    content = msg.get("content", "")
                    preview = content[:200] + "..." if len(content) > 200 else content
                    print(f"[{role}] (tool_call_id={msg.get('tool_call_id')}): {preview}")
                elif role == "assistant" and msg.get("tool_calls"):
                    print(f"[{role}] tool_calls: {json.dumps(msg.get('tool_calls'), indent=2)}")
                else:
                    print(f"[{role}]: {msg.get('content', '')}")

            llm_start = time.perf_counter()
            response, usage = llm.generate_with_tools(messages, tools=openai_tools)
            llm_elapsed = time.perf_counter() - llm_start

            print(f"\n--- RESPONSE (took {llm_elapsed:.2f}s) ---")
            if usage:
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                reasoning_tokens = usage.get("reasoning_tokens", 0)
                total_tokens = usage.get("total_tokens", 0)
                print(f"Tokens: input={prompt_tokens}, output={completion_tokens}, reasoning={reasoning_tokens}, total={total_tokens}")
            print(json.dumps(response, indent=2))

            tool_calls = response.get("tool_calls")

            if not tool_calls:
                print(f"\n{'='*60}")
                print("FINAL ANSWER")
                print(f"{'='*60}")
                print(response.get("content", ""))
                return

            messages.append(response)

            for tool_call in tool_calls:
                function = tool_call["function"]
                tool_name = function["name"]
                arguments_str = function.get("arguments", "{}")

                if isinstance(arguments_str, str):
                    arguments = json.loads(arguments_str)
                else:
                    arguments = arguments_str

                print(f"\n--- TOOL CALL ---")
                print(f"Tool: {tool_name}")
                print(f"Arguments: {json.dumps(arguments, indent=2)}")

                tool_start = time.perf_counter()
                tool_result = await execute_tool(tool_to_session, tool_name, arguments)
                tool_elapsed = time.perf_counter() - tool_start

                print(f"\n--- TOOL RESULT (took {tool_elapsed:.2f}s) ---")
                print(tool_result[:500] + "..." if len(tool_result) > 500 else tool_result)

                tool_call_id = tool_call.get("id", f"call_{iteration}_{tool_name}")
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": tool_result,
                })

        print(f"\nMax iterations ({MAX_ITERATIONS}) reached without completion.")

    finally:
        await exit_stack.aclose()


def main() -> None:
    """Entry point for the agent."""
    asyncio.run(run_agent_loop(TEST_QUERY))


if __name__ == "__main__":
    main()
