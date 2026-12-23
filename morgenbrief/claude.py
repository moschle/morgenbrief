"""The only place that talks to Claude. Sends the reading passage, never calendar or mail."""
from __future__ import annotations

import json
import sys

import anthropic


class ClaudeError(Exception):
    pass


def _schema(node: dict) -> dict:
    """Every object closed and all its fields required, as structured outputs demand."""
    if node.get("type") == "object":
        return {**node, "properties": {k: _schema(v) for k, v in node["properties"].items()},
                "required": list(node["properties"]), "additionalProperties": False}
    if node.get("type") == "array":
        return {**node, "items": _schema(node["items"])}
    return node


def ask(prompt: str, fields: dict, c: dict, client=None) -> dict:
    """One question, one JSON object with the given fields."""
    try:
        client = client or anthropic.Anthropic(timeout=300)
        answer = client.beta.messages.create(
            model=c["claude"]["model"], max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",   # another model if one declines
            output_config={"effort": c["claude"]["effort"],
                           "format": {"type": "json_schema",
                                      "schema": _schema({"type": "object", "properties": fields})}},
            messages=[{"role": "user", "content": prompt}])
    except anthropic.AuthenticationError as e:
        raise ClaudeError("the API key was not accepted") from e
    except anthropic.RateLimitError as e:
        raise ClaudeError("rate limit reached") from e
    except anthropic.APIStatusError as e:
        raise ClaudeError(f"HTTP {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ClaudeError("no connection") from e
    except anthropic.AnthropicError as e:
        raise ClaudeError(str(e)) from e
    except TypeError as e:          # the SDK reports a missing key this way when it sends
        raise ClaudeError("no API key (ANTHROPIC_API_KEY)") from e
    if answer.stop_reason != "end_turn":
        raise ClaudeError(f"answer not usable ({answer.stop_reason})")
    print(f"Claude: {answer.usage.input_tokens} tokens in, {answer.usage.output_tokens} out", file=sys.stderr)
    try:
        return json.loads("".join(b.text for b in answer.content if b.type == "text"))
    except ValueError as e:
        raise ClaudeError("answer was not JSON") from e
