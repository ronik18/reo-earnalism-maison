"""The Model Context Protocol over Streamable HTTP, cut down to what a public, read-only server needs.

One POST carries one JSON-RPC message and gets one JSON answer: no session, no stream, no state between requests.
Both eras are served: 2026-07-28, where each request carries its own version, and the earlier versions that open with
`initialize`. Nothing here knows about Django or the library; web.agents supplies the tools.

Specification: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
"""
import base64
import binascii
import json
from dataclasses import dataclass, field
from typing import Callable

from jsonschema import Draft202012Validator

MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18")
SUPPORTED = (MODERN, *LEGACY)
LISTS_FRESH_MS = 3600000  # the tools change only with a release

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602
HEADER_MISMATCH, UNSUPPORTED_VERSION = -32020, -32022
META = "io.modelcontextprotocol/"


class ToolError(Exception):
    """A refusal the calling model should read, such as an id that names nothing."""


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str
    input_schema: dict
    output_schema: dict
    run: Callable

    def described(self):
        return {"name": self.name, "title": self.title, "description": self.description,
                "inputSchema": self.input_schema, "outputSchema": self.output_schema,
                "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}}


@dataclass(frozen=True)
class Server:
    name: str
    title: str
    version: str
    instructions: str
    tools: tuple = field(default_factory=tuple)

    @property
    def info(self):
        return {"name": self.name, "title": self.title, "version": self.version}


class _Refused(Exception):
    def __init__(self, status, code, message, data=None):
        super().__init__(message)
        self.status = status
        self.error = {"code": code, "message": message, **({"data": data} if data is not None else {})}


def answer(server, body, headers, context=None, before_call=None):
    """(HTTP status, JSON-RPC answer or None) for one POST body. `headers` is a case-insensitive mapping. `context` is
    handed to the tool, and `before_call` runs once before any tool does, so that it can refuse the call."""
    ident = None
    try:
        message = _message(body)
        if "id" not in message:
            return 202, None  # a notification; none of them changes anything here
        if type(message["id"]) not in (str, int):
            raise _Refused(400, INVALID_REQUEST, "The id must be a string or an integer.")
        ident = message["id"]
        method, params = message["method"], message.get("params", {})
        if not isinstance(params, dict):
            raise _Refused(400, INVALID_PARAMS, "params must be an object.")
        handle = _modern if _is_modern(method, params, headers) else _legacy
        return 200, {"jsonrpc": "2.0", "id": ident, "result": handle(server, method, params, headers, context, before_call)}
    except _Refused as refused:
        return refused.status, {"jsonrpc": "2.0", **({} if ident is None else {"id": ident}), "error": refused.error}


def _not_finite(value):
    raise ValueError(value)


def _message(body):
    try:
        message = json.loads(body, parse_constant=_not_finite)
        json.dumps(message, ensure_ascii=False).encode()  # half a surrogate pair is no text, and could not be sent back
    except (ValueError, RecursionError):
        raise _Refused(400, PARSE_ERROR, "The body is not valid JSON.") from None
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        raise _Refused(400, INVALID_REQUEST, "Send one JSON-RPC 2.0 request or notification.")
    return message


def _meta(params):
    meta = params.get("_meta")
    return meta if isinstance(meta, dict) else {}


def _is_modern(method, params, headers):
    declared = _meta(params).get(META + "protocolVersion")
    if declared is not None:
        return declared not in LEGACY
    return method == "server/discover" or headers.get("MCP-Protocol-Version") == MODERN


def _unsupported(requested):
    return _Refused(400, UNSUPPORTED_VERSION, "Unsupported protocol version", {"supported": list(SUPPORTED), "requested": str(requested)})


def _plain(value):
    """A header value, decoded when it is in the specification's Base64 form."""
    if value and value.startswith("=?base64?") and value.endswith("?="):
        try:
            return base64.b64decode(value[9:-2], validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError):
            return None
    return value


def _modern(server, method, params, headers, context, before_call):
    meta = _meta(params)
    version = meta.get(META + "protocolVersion")
    if not isinstance(version, str):
        raise _Refused(400, INVALID_PARAMS, f"_meta must carry {META}protocolVersion.")
    expected = {"MCP-Protocol-Version": version, "Mcp-Method": method}
    if method == "tools/call":
        expected["Mcp-Name"] = params.get("name")
    for name, value in expected.items():
        sent = headers.get(name)
        if (_plain(sent) if name == "Mcp-Name" else sent) != value or sent is None:
            raise _Refused(400, HEADER_MISMATCH, f"Header mismatch: {name} is missing or does not match the body.")
    if version != MODERN:
        raise _unsupported(version)
    if not isinstance(meta.get(META + "clientCapabilities"), dict):
        raise _Refused(400, INVALID_PARAMS, f"_meta must carry {META}clientCapabilities.")
    if method == "server/discover":
        result = {"supportedVersions": list(SUPPORTED), "capabilities": {"tools": {}}, "instructions": server.instructions, **_fresh()}
    elif method == "tools/list":
        result = {**_listed(server), **_fresh()}
    elif method == "tools/call":
        result = _called(server, params, context, before_call)
    else:
        raise _Refused(404, METHOD_NOT_FOUND, "Method not found")
    return {"resultType": "complete", **result, "_meta": {META + "serverInfo": server.info}}


def _legacy(server, method, params, headers, context, before_call):
    version = headers.get("MCP-Protocol-Version")
    declared = _meta(params).get(META + "protocolVersion")
    if declared is not None and version not in (None, declared):
        raise _Refused(400, HEADER_MISMATCH, "Header mismatch: MCP-Protocol-Version does not match the body.")
    # 2025-03-26 had no such header, and clients of every version leave it off `initialize`.
    if version is not None and version not in (*LEGACY, "2025-03-26") and method != "initialize":
        raise _unsupported(version)
    if method == "initialize":
        wanted = params.get("protocolVersion")
        return {"protocolVersion": wanted if wanted in LEGACY else LEGACY[0], "capabilities": {"tools": {}},
                "serverInfo": server.info, "instructions": server.instructions}
    if method == "ping":
        return {}
    if method == "tools/list":
        return _listed(server)
    if method == "tools/call":
        return _called(server, params, context, before_call)
    raise _Refused(200, METHOD_NOT_FOUND, "Method not found")


def _fresh():
    return {"ttlMs": LISTS_FRESH_MS, "cacheScope": "public"}


def _listed(server):
    return {"tools": [tool.described() for tool in server.tools]}


def _called(server, params, context, before_call):
    tool = next((tool for tool in server.tools if tool.name == params.get("name")), None)
    if tool is None:
        raise _Refused(200, INVALID_PARAMS, "Unknown tool")
    arguments = params.get("arguments")
    arguments = {} if arguments is None else arguments
    if before_call:
        before_call()
    try:
        fault = next(iter(Draft202012Validator(tool.input_schema).iter_errors(arguments)), None)
        if fault:
            where = ".".join(str(part) for part in fault.absolute_path)
            raise ToolError(f"Invalid arguments{f' ({where})' if where else ''}: {fault.message[:300]}")
        data = tool.run(context, **arguments)
    except ToolError as refused:
        return {"content": [{"type": "text", "text": str(refused)}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}], "structuredContent": data, "isError": False}
