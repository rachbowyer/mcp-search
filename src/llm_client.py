"""LLM client for llama.cpp server inference."""

import requests

DEFAULT_SERVER_URL = "http://localhost:8080"
DEFAULT_TIMEOUT = 120
DEFAULT_MAX_TOKENS = 2048
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 0.9

REASONING_BUDGET_LOW = 1024
REASONING_BUDGET_MEDIUM = 4096
REASONING_BUDGET_HIGH = -1  # Unlimited


class LlamaCppClient:
    """Client for performing inference with llama.cpp server."""

    def __init__(
        self,
        server_url: str = DEFAULT_SERVER_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        """Initialize the client.

        Args:
            server_url: Base URL of the llama.cpp server.
            timeout: Request timeout in seconds.
        """
        self.server_url = server_url.rstrip("/")
        self.timeout = timeout
        self.endpoint = f"{self.server_url}/v1/chat/completions"

    def generate(
        self,
        prompt: str,
        context: str | None = None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
        reasoning_budget: int | None = None,
    ) -> str:
        """Generate a response from the model.

        Args:
            prompt: The user message/prompt to send to the model.
            context: Optional system prompt providing context for the model.
            max_tokens: Maximum number of tokens to generate.
            temperature: Sampling temperature (0.0-2.0). Higher = more random.
            top_p: Nucleus sampling threshold (0.0-1.0).
            reasoning_budget: Token budget for reasoning. Use the predefined constants
                REASONING_BUDGET_LOW, REASONING_BUDGET_MEDIUM, or REASONING_BUDGET_HIGH.

        Returns:
            The generated text response.

        Raises:
            requests.HTTPError: If the server returns an error response.
            requests.RequestException: If there's a connection error.
        """
        messages = []
        if context:
            messages.append({"role": "system", "content": context})
        messages.append({"role": "user", "content": prompt})

        payload: dict = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }

        if reasoning_budget is not None:
            payload["reasoning_budget"] = reasoning_budget

        response = requests.post(
            self.endpoint,
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]

    def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
    ) -> tuple[dict, dict | None]:
        """Generate a response with tool calling support.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            tools: Optional list of tool definitions in OpenAI format.
            max_tokens: Maximum number of tokens to generate.
            temperature: Sampling temperature (0.0-2.0). Higher = more random.
            top_p: Nucleus sampling threshold (0.0-1.0).

        Returns:
            Tuple of (message, usage) where:
            - message: The assistant's message dict, which may contain:
              - content: text response (may be None if tool_calls present)
              - tool_calls: list of tool call requests (optional)
            - usage: Token usage dict with prompt_tokens, completion_tokens, etc.
                     May be None if not provided by the server.

        Raises:
            requests.HTTPError: If the server returns an error response.
            requests.RequestException: If there's a connection error.
        """
        payload: dict = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }

        if tools:
            payload["tools"] = tools

        response = requests.post(
            self.endpoint,
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"], data.get("usage")
