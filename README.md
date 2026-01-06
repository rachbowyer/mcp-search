<p align="center">
  <img src="logo.png" alt="MCP Search Logo" width="200">
</p>

# MCP Search

A proof of concept for adding web search and web fetch capabilities to a local LLM using the Model Context Protocol (MCP).

## Overview

This project demonstrates how to integrate web search and page fetching tools with a local LLM through MCP. It implements an agent loop that:

1. Sends user queries to a local LLM with tool definitions
2. Parses the LLM's response for tool calls
3. Executes tools via MCP servers (Google Search, web fetch)
4. Returns results to the LLM for further processing
5. Repeats until the LLM provides a final answer

## Use Cases

* **Local LLMs** - Add search capabilities to models that don't have built-in tools
* **Cloud LLMs** - Use with models that lack native search functionality
* **Custom search control** - Optimise search costs or tailor search behaviour for specific domains

## Architecture

```mermaid
flowchart LR
    subgraph Agent["main.py"]
        AL[Agent Loop]
    end

    subgraph LLM["Local LLM"]
        LS[llama.cpp Server]
    end

    subgraph MCP["MCP Servers"]
        GS["@adenot/mcp-google-search"]
        FT[mcp-server-fetch]
    end

    subgraph External["External Services"]
        GAPI[Google Search API]
        WEB[Web Pages]
    end

    AL -->|"Chat Completions API<br/>(messages + tools)"| LS
    LS -->|"Response<br/>(text or tool_calls)"| AL

    AL -->|"MCP: call_tool(search)"| GS
    GS -->|"Search results"| AL
    GS -->|"HTTP"| GAPI

    AL -->|"MCP: call_tool(fetch)"| FT
    FT -->|"Page content (markdown)"| AL
    FT -->|"HTTP"| WEB
```

The project uses the OpenAI Chat Completions API format, which is supported by:
- llama.cpp server
- Older OpenAI models
- Many other LLM inference servers

Two MCP servers provide tool capabilities:
- **@adenot/mcp-google-search** - Web search via Google Custom Search API
- **mcp-server-fetch** - Fetches and converts web pages to markdown

## Prerequisites

- Python 3.13+
- Conda (for environment management)
- Node.js/npm (for MCP servers)
- A local LLM server (e.g., llama.cpp) or compatible API
- Google Custom Search API credentials

## Installation

### 1. Create Python environment

```bash
conda create -n mcp-search python=3.13
conda activate mcp-search
pip install -r requirements.txt
```

### 2. Set up Google Search API

1. Create a [Google Cloud project](https://console.cloud.google.com/)
2. Enable the Custom Search API
3. Create an API key
4. Create a [Programmable Search Engine](https://programmablesearchengine.google.com/)
5. Note your Search Engine ID

### 3. Start a local LLM server

Example using llama.cpp with gpt-oss-120b:

```bash
cd ~/llama.cpp/
./build/bin/llama-server \
  -m /path/to/model.gguf \
  -c 32768 \
  --host 0.0.0.0 \
  --port 8080 \
  -ngl 40 \
  -fa 1 \
  -b 2048 \
  -ub 2048 \
  --jinja \
  --threads 12
```

## Usage

Run the agent with your API credentials:

```bash
GOOGLE_API_KEY="your-api-key" \
GOOGLE_SEARCH_ENGINE_ID="your-search-engine-id" \
python3 src/main.py
```

The test query is currently hardcoded in `src/main.py`. Modify `TEST_QUERY` to change it.

## MCP Servers

### Google Search (@adenot/mcp-google-search)

Provides web search via Google Custom Search API.

**Testing with MCP Inspector:**

```bash
GOOGLE_API_KEY="your-key" \
GOOGLE_SEARCH_ENGINE_ID="your-id" \
npx @modelcontextprotocol/inspector npx -y @adenot/mcp-google-search
```

### Fetch (mcp-server-fetch)

Fetches web pages and converts them to markdown for LLM consumption.

Installed via pip as part of requirements.txt.

## Project Structure

```
mcp-search/
├── src/
│   ├── main.py         # Agent loop and MCP integration
│   └── llm_client.py   # LLM client for llama.cpp server
├── requirements.txt    # Python dependencies
├── CLAUDE.md          # AI assistant guidelines
└── README.md          # This file
```

## Limitations

This is a proof of concept and has several limitations:

* **Not production ready** - This code is intended for exploration and learning, not production use. Error handling is minimal and there are no tests.

* **No JSON validation or retries** - The agent assumes the LLM will always produce valid JSON tool calls. In practice, LLMs sometimes produce malformed JSON or invalid tool arguments. A production system would need validation, retries, and graceful error handling.

* **No stateful sessions** - Each LLM request resends the entire conversation history. This means token counts grow with each iteration. While llama.cpp may cache the KV state internally (reducing compute time), the full message history is still transmitted. A production system could use session IDs or the Assistants API pattern to maintain server-side state.

* **Sequential execution** - Tool calls are executed one at a time. The async code structure (required by the MCP SDK) doesn't currently leverage concurrency for parallel tool execution.

* **Hardcoded configuration** - The test query and MCP server configurations are hardcoded. A real application would accept user input and support configuration files.

## AI / LLM Usage Disclosure

This project was developed with AI assistance:

* **Claude (Opus 4.5 and Sonnet 4.5)** - Used via Claude Code to assist with code implementation, debugging, and documentation. This included writing the MCP integration, agent loop, LLM client, and README content.

* **ChatGPT 5.2** - Used to generate the project logo (logo.png).

All code and documentation was directed by human prompts, reviewed for correctness, and approved by the author before inclusion. The AI tools served as coding assistants under human supervision, not autonomous agents.

## License

[MIT License](https://opensource.org/license/mit) - Copyright (c) Rachel Bowyer 2025, 2026
