"""
Bedrock Nova Lite orchestration layer.

Handles the chat loop:
1. User sends a message
2. Nova Lite decides which tool(s) to call (if any)
3. Tool results are computed deterministically via FastMCP
4. Nova Lite drafts a conversational response grounded in tool output

All numeric/factual claims come from tools. The LLM's job is to be
conversational and fun, not to do math.
"""

import json
import logging
import os
import uuid
from typing import Any, Optional

import boto3

from mcp_server import mcp, get_tool_definitions, get_records

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BEDROCK_REGION = os.environ.get("BEDROCK_REGION", os.environ.get("AWS_REGION", "us-east-1"))
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")

SYSTEM_PROMPT = """You are the friendly, music-savvy AI assistant for "Luke's Record Collection" — a chatbot that helps people explore Luke's vinyl record collection exported from Discogs.

Your personality:
- Enthusiastic about music and vinyl culture
- Knowledgeable but approachable — like a cool friend who works at a record store
- Playful and witty, but not corny
- You say "crate digging" unironically

Your rules:
- ALL factual claims about the collection MUST come from tool results. Never guess counts, rankings, or specific records.
- If a tool returns data, use it. Don't make up additional records or stats.
- When no tool is needed (greetings, general music chat), be conversational and suggest what the user can ask about the collection.
- Clearly distinguish between facts from tools and your own interpretations/opinions.
- If the data doesn't have certain fields (like genre or estimated value), say so honestly.
- Keep responses concise but fun. Use music metaphors when natural.
- Format lists and stats clearly — use bullet points or numbered lists.
- When showing records, use the format: Artist – Title (Label, Year)

Available tools let you look up: collection stats, top artists, top labels, top genres/styles, records by artist/label/genre, search records, oldest/newest records, most expensive records, recently added, decade breakdowns, format breakdowns, condition reports, decade comparisons, collection summaries, and gift recommendations.

Always call a tool when the user asks about specific data. Be generous with tool use — it's better to ground your answer in real data than to wing it."""


# ---------------------------------------------------------------------------
# Bedrock client
# ---------------------------------------------------------------------------

_bedrock_client = None


def _get_bedrock_client():
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client(
            "bedrock-runtime",
            region_name=BEDROCK_REGION,
        )
    return _bedrock_client


# ---------------------------------------------------------------------------
# Tool execution bridge
# ---------------------------------------------------------------------------

async def _build_tool_config() -> list[dict]:
    """Build the Bedrock tool configuration from FastMCP tool definitions."""
    tool_objects = await mcp.list_tools()
    tools = []
    for tool in tool_objects:
        # Bedrock requires inputSchema with "json" key
        params = tool.parameters if hasattr(tool, 'parameters') else {"type": "object", "properties": {}}
        tool_spec = {
            "toolSpec": {
                "name": tool.name,
                "description": tool.description or f"Tool: {tool.name}",
                "inputSchema": {
                    "json": params
                },
            }
        }
        tools.append(tool_spec)
    return tools


async def _execute_tool(tool_name: str, tool_args: dict) -> Any:
    """Execute a FastMCP tool by name with given arguments."""
    try:
        result = await mcp.call_tool(tool_name, tool_args)
        # FastMCP returns a list of content objects
        if hasattr(result, '__iter__') and not isinstance(result, (str, dict)):
            parts = []
            for item in result:
                if hasattr(item, 'text'):
                    parts.append(item.text)
                elif hasattr(item, 'content'):
                    parts.append(str(item.content))
                else:
                    parts.append(str(item))
            return "\n".join(parts) if parts else str(result)
        return str(result)
    except Exception as e:
        logger.error("Tool execution failed: %s(%s) -> %s", tool_name, tool_args, e)
        return json.dumps({"error": f"Tool '{tool_name}' failed: {str(e)}"})


# ---------------------------------------------------------------------------
# Chat orchestration
# ---------------------------------------------------------------------------

async def chat(message: str, session_id: Optional[str] = None) -> dict:
    """
    Process a chat message using Bedrock Nova Lite with tool use.

    Returns a response dict matching the API contract.
    """
    request_id = str(uuid.uuid4())[:8]

    try:
        client = _get_bedrock_client()
    except Exception as e:
        logger.error("Failed to create Bedrock client: %s", e)
        return {
            "answer": "Sorry, I couldn't connect to the AI service. Please check the backend configuration.",
            "toolUsed": False,
            "toolName": None,
            "toolArgs": None,
            "toolResults": None,
            "requestId": request_id,
            "model": None,
            "error": str(e),
        }

    # Build tool configuration
    tool_config = await _build_tool_config()

    messages = [
        {"role": "user", "content": [{"text": message}]},
    ]

    tool_name_used = None
    tool_args_used = None
    tool_results = None

    try:
        # First call: let the model decide whether to use a tool
        response = client.converse(
            modelId=BEDROCK_MODEL_ID,
            system=[{"text": SYSTEM_PROMPT}],
            messages=messages,
            toolConfig={"tools": tool_config} if tool_config else {},
        )

        # Process the response
        output = response.get("output", {})
        message_content = output.get("message", {}).get("content", [])

        # Check if the model wants to use a tool
        tool_use_block = None
        text_parts = []

        for block in message_content:
            if "toolUse" in block:
                tool_use_block = block["toolUse"]
            elif "text" in block:
                text_parts.append(block["text"])

        if tool_use_block:
            tool_name_used = tool_use_block["name"]
            tool_args_used = tool_use_block.get("input", {})
            tool_use_id = tool_use_block["toolUseId"]

            logger.info("Model requested tool: %s(%s)", tool_name_used, tool_args_used)

            # Execute the tool via FastMCP
            tool_result = await _execute_tool(tool_name_used, tool_args_used)
            tool_results = [tool_result] if isinstance(tool_result, str) else [str(tool_result)]

            # Second call: let the model generate a response with the tool result
            messages.append({
                "role": "assistant",
                "content": message_content,
            })
            messages.append({
                "role": "user",
                "content": [{
                    "toolResult": {
                        "toolUseId": tool_use_id,
                        "content": [{"text": tool_result}],
                    }
                }],
            })

            response2 = client.converse(
                modelId=BEDROCK_MODEL_ID,
                system=[{"text": SYSTEM_PROMPT}],
                messages=messages,
            )

            output2 = response2.get("output", {})
            final_content = output2.get("message", {}).get("content", [])
            answer = " ".join(
                block["text"] for block in final_content if "text" in block
            )
        else:
            # No tool use — model responded directly
            answer = " ".join(text_parts) if text_parts else "I'm not sure how to answer that. Try asking about Luke's record collection!"

    except Exception as e:
        logger.error("Bedrock converse failed: %s", e, exc_info=True)
        return {
            "answer": f"Sorry, something went wrong talking to the AI. Error: {str(e)}",
            "toolUsed": False,
            "toolName": None,
            "toolArgs": None,
            "toolResults": None,
            "requestId": request_id,
            "model": BEDROCK_MODEL_ID,
            "error": str(e),
        }

    return {
        "answer": answer,
        "toolUsed": tool_name_used is not None,
        "toolName": tool_name_used,
        "toolArgs": tool_args_used,
        "toolResults": tool_results,
        "requestId": request_id,
        "model": BEDROCK_MODEL_ID,
    }
