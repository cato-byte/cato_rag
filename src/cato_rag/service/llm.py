"""The only place that calls a language model.

It speaks the OpenAI format, which Ollama, Azure OpenAI and most gateways understand. Langfuse
records each call if its usual variables are set: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and
LANGFUSE_BASE_URL.
"""

import os

import httpx
from langfuse import Langfuse

TIMEOUT = 120  # a local model can be slow


class LanguageModelError(RuntimeError):
    """The language model did not answer."""


class LanguageModel:
    def __init__(self, url, model, key=None, transport=None, tracer=None):
        self.model = model
        self.tracer = tracer or Langfuse(tracing_enabled="LANGFUSE_PUBLIC_KEY" in os.environ)
        self.client = httpx.Client(
            base_url=url,
            headers={"Authorization": f"Bearer {key}"} if key else {},
            timeout=TIMEOUT,
            transport=transport,
        )

    def complete(self, name, messages):
        """Return the reply to some messages. `name` identifies this kind of call in the traces."""
        with self.tracer.start_as_current_observation(
            as_type="generation", name=name, model=self.model, input=messages
        ) as trace:
            try:
                response = self.client.post(
                    "chat/completions",
                    json={"model": self.model, "messages": messages, "temperature": 0},
                )
                body = response.raise_for_status().json()
                reply = body["choices"][0]["message"]["content"]
            except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
                trace.update(level="ERROR", status_message=type(error).__name__)
                raise LanguageModelError("The language model did not answer.") from error

            usage = body.get("usage") or {}
            tokens = {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")}
            trace.update(output=reply, usage_details={k: v for k, v in tokens.items() if v})
            return reply

    def close(self):
        self.client.close()
        self.tracer.flush()
