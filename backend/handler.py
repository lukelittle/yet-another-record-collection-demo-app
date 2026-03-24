"""
AWS Lambda handler for the Record Collection chatbot API.

Routes:
  POST /chat    - Chat with the collection
  GET  /health  - Health check
  GET  /tools   - List available MCP tools
"""

import asyncio
import json
import logging
import os
import traceback

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

DISCOGS_BUCKET = os.environ.get("DISCOGS_BUCKET", "")
DISCOGS_KEY = os.environ.get("DISCOGS_KEY", "discogs.csv")

# ---------------------------------------------------------------------------
# Lazy initialization
# ---------------------------------------------------------------------------

_initialized = False


def _ensure_initialized():
    """Load CSV data on first invocation (cold start)."""
    global _initialized
    if _initialized:
        return

    from data_loader import load_from_s3, load_from_file
    from mcp_server import set_records

    if DISCOGS_BUCKET:
        logger.info("Loading CSV from S3: %s/%s", DISCOGS_BUCKET, DISCOGS_KEY)
        records = load_from_s3(DISCOGS_BUCKET, DISCOGS_KEY)
    else:
        # Local dev: try loading from a local file
        local_path = os.environ.get("DISCOGS_LOCAL_PATH", "data/discogs.csv")
        logger.info("Loading CSV from local path: %s", local_path)
        records = load_from_file(local_path)

    set_records(records)
    logger.info("Loaded %d records", len(records))
    _initialized = True


# ---------------------------------------------------------------------------
# Response helpers
# ---------------------------------------------------------------------------

def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        },
        "body": json.dumps(body, default=str),
    }


def _cors_preflight() -> dict:
    return {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        },
        "body": "",
    }


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------

def _handle_health() -> dict:
    from mcp_server import get_records
    records = get_records()
    return _response(200, {
        "status": "ok",
        "records_loaded": len(records),
        "service": "lukes-record-collection",
    })


async def _handle_tools() -> dict:
    from mcp_server import get_tool_definitions
    tools = await get_tool_definitions()
    return _response(200, {"tools": tools})


async def _handle_chat(body: dict) -> dict:
    message = body.get("message", "").strip()
    if not message:
        return _response(400, {"error": "Missing 'message' field"})

    session_id = body.get("sessionId")

    from orchestrator import chat
    result = await chat(message, session_id=session_id)
    return _response(200, result)


# ---------------------------------------------------------------------------
# Lambda entry point
# ---------------------------------------------------------------------------

def lambda_handler(event, context):
    """AWS Lambda handler for API Gateway HTTP API (v2 payload format)."""
    try:
        _ensure_initialized()

        # Handle both API Gateway v1 and v2 payload formats
        http_method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method", "GET")
        path = event.get("path") or event.get("rawPath", "/")

        logger.info("Request: %s %s", http_method, path)

        # CORS preflight
        if http_method == "OPTIONS":
            return _cors_preflight()

        # Route
        if path.endswith("/health") and http_method == "GET":
            return _handle_health()

        elif path.endswith("/tools") and http_method == "GET":
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(_handle_tools())
            finally:
                loop.close()

        elif path.endswith("/chat") and http_method == "POST":
            body_str = event.get("body", "{}")
            if event.get("isBase64Encoded"):
                import base64
                body_str = base64.b64decode(body_str).decode("utf-8")
            body = json.loads(body_str) if isinstance(body_str, str) else body_str

            # Run async handler
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(_handle_chat(body))
            finally:
                loop.close()

        else:
            return _response(404, {"error": f"Not found: {http_method} {path}"})

    except Exception as e:
        logger.error("Unhandled error: %s\n%s", e, traceback.format_exc())
        return _response(500, {"error": "Internal server error", "detail": str(e)})


# ---------------------------------------------------------------------------
# Local development server
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    """Run a local dev server using Flask for testing without AWS."""
    import sys
    sys.path.insert(0, os.path.dirname(__file__))

    try:
        from flask import Flask, request, jsonify
        from flask_cors import CORS
    except ImportError:
        print("Install Flask for local dev: pip install flask flask-cors")
        sys.exit(1)

    app = Flask(__name__)
    CORS(app)

    # Initialize with local data
    os.environ.setdefault("DISCOGS_LOCAL_PATH", os.path.join(
        os.path.dirname(__file__), "..", "data", "discogs.csv"
    ))
    _ensure_initialized()

    @app.route("/health", methods=["GET"])
    def health():
        from mcp_server import get_records
        return jsonify({
            "status": "ok",
            "records_loaded": len(get_records()),
            "service": "lukes-record-collection",
        })

    @app.route("/tools", methods=["GET"])
    def tools():
        from mcp_server import get_tool_definitions
        loop = asyncio.new_event_loop()
        try:
            defs = loop.run_until_complete(get_tool_definitions())
        finally:
            loop.close()
        return jsonify({"tools": defs})

    @app.route("/chat", methods=["POST"])
    def chat_endpoint():
        body = request.get_json(force=True)
        message = body.get("message", "").strip()
        if not message:
            return jsonify({"error": "Missing 'message' field"}), 400

        from orchestrator import chat as do_chat
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(do_chat(message, session_id=body.get("sessionId")))
        finally:
            loop.close()
        return jsonify(result)

    print("\n🎵 Luke's Record Collection API — Local Dev Server")
    print("   http://localhost:8000/health")
    print("   http://localhost:8000/tools")
    print("   http://localhost:8000/chat  (POST)\n")
    app.run(host="0.0.0.0", port=8000, debug=True)
