"""The protocol behind /mcp, on its own: what each era of the Model Context Protocol asks and what it must be told."""
import base64
import json
import unittest

from .mcp_protocol import LEGACY, MODERN, SUPPORTED, Server, Tool, ToolError, answer

CALLED = []


def _double(context, number, unit="x"):
    CALLED.append((context, number))
    if number > 99:
        raise ToolError("Too large to double.")
    return {"doubled": number * 2}


SERVER = Server("com.example/sums", "Sums", "1.2.3", "Doubles.", (Tool(
    "double", "Double it", "Doubles a number.",
    {"type": "object", "properties": {"number": {"type": "integer"}, "unit": {"type": "string"}}, "required": ["number"], "additionalProperties": False},
    {"type": "object", "properties": {"doubled": {"type": "integer"}}, "required": ["doubled"]}, _double),))


class Headers(dict):
    def get(self, name, default=None):
        return super().get(name.lower(), default)


class ProtocolCase(unittest.TestCase):
    def setUp(self):
        CALLED.clear()

    def raw(self, body, headers=(), **more):
        return answer(SERVER, body if isinstance(body, (bytes, str)) else json.dumps(body), Headers({k.lower(): v for k, v in dict(headers).items()}), "IN", **more)

    def legacy(self, method, params=None, version=LEGACY[0], **more):
        return self.raw({"jsonrpc": "2.0", "id": 7, "method": method, **({"params": params} if params is not None else {})},
                        {"MCP-Protocol-Version": version} if version else {}, **more)

    def modern(self, method, params=None, headers=None, meta=None, version=MODERN, **more):
        meta = {"io.modelcontextprotocol/protocolVersion": version, "io.modelcontextprotocol/clientCapabilities": {}} if meta is None else meta
        sent = {"MCP-Protocol-Version": version, "Mcp-Method": method, **({"Mcp-Name": params["name"]} if params and "name" in params else {})}
        return self.raw({"jsonrpc": "2.0", "id": "a", "method": method, "params": {**(params or {}), "_meta": meta}},
                        sent if headers is None else headers, **more)


class MessageTests(ProtocolCase):
    def test_what_is_not_one_request_is_refused(self):
        for body, code in ((b"{", -32700), (b"\xff", -32700), ('{"a": NaN}', -32700), ("[" * 100000, -32700), ([], -32600), ("null", -32600),
                           ({"id": 1, "method": "ping"}, -32600), ({"jsonrpc": "2.0", "id": 1, "result": {}}, -32600),
                           ('{"jsonrpc": "2.0", "id": "\\ud800", "method": "ping"}', -32700), ({"jsonrpc": "2.0", "id": None, "method": "ping"}, -32600), ({"jsonrpc": "2.0", "id": True, "method": "ping"}, -32600),
                           ({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": []}, -32602)):
            with self.subTest(str(body)[:60]):
                status, reply = self.raw(body)
                self.assertEqual((status, reply["error"]["code"]), (400, code))

    def test_a_notification_is_accepted_without_an_answer(self):
        self.assertEqual(self.raw({"jsonrpc": "2.0", "method": "notifications/initialized"}), (202, None))


class ModernTests(ProtocolCase):
    def test_discover_names_the_versions_and_the_server(self):
        status, reply = self.modern("server/discover")
        self.assertEqual((status, reply["id"]), (200, "a"))
        result = reply["result"]
        self.assertEqual(result["supportedVersions"], list(SUPPORTED))
        self.assertEqual((result["resultType"], result["capabilities"], result["cacheScope"]), ("complete", {"tools": {}}, "public"))
        self.assertEqual(result["_meta"]["io.modelcontextprotocol/serverInfo"]["version"], "1.2.3")

    def test_list_and_call(self):
        listed = self.modern("tools/list")[1]["result"]
        self.assertEqual([tool["name"] for tool in listed["tools"]], ["double"])
        self.assertTrue(listed["tools"][0]["annotations"]["readOnlyHint"])
        self.assertIsInstance(listed["ttlMs"], int)
        result = self.modern("tools/call", {"name": "double", "arguments": {"number": 4}})[1]["result"]
        self.assertEqual((result["structuredContent"], result["isError"], json.loads(result["content"][0]["text"])), ({"doubled": 8}, False, {"doubled": 8}))
        self.assertEqual(CALLED, [("IN", 4)])

    def test_the_headers_must_repeat_the_body(self):
        call = {"name": "double", "arguments": {"number": 4}}
        good = {"MCP-Protocol-Version": MODERN, "Mcp-Method": "tools/call", "Mcp-Name": "double"}
        for name in good:
            for headers in ({key: value for key, value in good.items() if key != name}, {**good, name: "other"}):
                with self.subTest(name=name, headers=headers):
                    status, reply = self.modern("tools/call", call, headers)
                    self.assertEqual((status, reply["error"]["code"]), (400, -32020))
        self.assertEqual(CALLED, [])
        encoded = f"=?base64?{base64.b64encode(b'double').decode()}?="
        self.assertEqual(self.modern("tools/call", call, {**good, "Mcp-Name": encoded})[0], 200)
        self.assertEqual(self.modern("tools/call", call, {**good, "Mcp-Name": "=?base64?%%?="})[0], 400)

    def test_an_unknown_version_is_told_the_known_ones(self):
        status, reply = self.modern("tools/list", version="1900-01-01")
        self.assertEqual((status, reply["error"]["code"]), (400, -32022))
        self.assertEqual(reply["error"]["data"], {"supported": list(SUPPORTED), "requested": "1900-01-01"})

    def test_missing_metadata_and_an_unknown_method(self):
        for meta in ({}, {"io.modelcontextprotocol/protocolVersion": MODERN}, {"io.modelcontextprotocol/protocolVersion": 5}):
            with self.subTest(meta):
                status, reply = self.modern("tools/list", meta=meta)
                self.assertEqual((status, reply["error"]["code"]), (400, -32602))
        self.assertEqual((self.modern("resources/list")[0], self.modern("resources/list")[1]["error"]["code"]), (404, -32601))


class LegacyTests(ProtocolCase):
    def test_initialize_agrees_on_a_version_both_know(self):
        for asked, agreed in ((LEGACY[0], LEGACY[0]), (LEGACY[1], LEGACY[1]), ("2024-11-05", LEGACY[0]), (None, LEGACY[0])):
            with self.subTest(asked):
                status, reply = self.legacy("initialize", {"protocolVersion": asked, "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}, version=None)
                self.assertEqual((status, reply["result"]["protocolVersion"], reply["result"]["serverInfo"]["name"]), (200, agreed, "com.example/sums"))

    def test_ping_list_call_and_an_unknown_method(self):
        self.assertEqual(self.legacy("ping"), (200, {"jsonrpc": "2.0", "id": 7, "result": {}}))
        self.assertEqual(set(self.legacy("tools/list")[1]["result"]), {"tools"})
        self.assertEqual(self.legacy("tools/call", {"name": "double", "arguments": {"number": 2}})[1]["result"]["structuredContent"], {"doubled": 4})
        self.assertEqual(self.legacy("resources/list")[1]["error"]["code"], -32601)
        self.assertEqual(self.legacy("tools/list", version="1900-01-01")[0], 400)
        mixed = self.legacy("tools/list", {"_meta": {"io.modelcontextprotocol/protocolVersion": LEGACY[0]}}, version=MODERN)
        self.assertEqual((mixed[0], mixed[1]["error"]["code"]), (400, -32020))

    def test_a_fault_in_a_call_is_told_to_the_model_and_an_unknown_tool_to_the_client(self):
        for arguments in ({}, {"number": "4"}, {"number": 4, "extra": 1}, [], "x", {"number": 100}):
            with self.subTest(str(arguments)):
                status, reply = self.legacy("tools/call", {"name": "double", "arguments": arguments})
                self.assertEqual((status, reply["result"]["isError"]), (200, True))
                self.assertNotIn("structuredContent", reply["result"])
        for name in ("halve", None, ["double"]):
            self.assertEqual(self.legacy("tools/call", {"name": name})[1]["error"]["code"], -32602)

    def test_the_gate_runs_once_before_a_tool_and_can_refuse(self):
        gate = []
        self.legacy("tools/list", before_call=lambda: gate.append(1))
        self.legacy("tools/call", {"name": "double", "arguments": {"number": 2}}, before_call=lambda: gate.append(1))
        self.assertEqual(gate, [1])
        CALLED.clear()

        def refuse():
            raise PermissionError
        with self.assertRaises(PermissionError):
            self.legacy("tools/call", {"name": "double", "arguments": {"number": 2}}, before_call=refuse)
        self.assertEqual(CALLED, [])
