"""Exercise the public JSON CLI and optional local stdio MCP adapter."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "tolerance" / "stack.json"


def invoke(*args, data=b""):
    return subprocess.run(
        [sys.executable, "-B", "-m", "dimsift.tolerance", *args],
        cwd=ROOT,
        input=data,
        capture_output=True,
        timeout=15,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_file_and_stdin(self):
        original = invoke(str(EXAMPLE), "--pretty")
        echoed = invoke("-", data=b"\xef\xbb\xbf" + EXAMPLE.read_bytes())
        self.assertEqual(original.returncode, 0, original.stderr)
        self.assertEqual(echoed.returncode, 0, echoed.stderr)
        self.assertEqual(json.loads(original.stdout), json.loads(echoed.stdout))
        self.assertFalse(json.loads(echoed.stdout)["result"]["within_limits"])

    def test_minute_overrun_survives_input_parsing(self):
        raw = (
            b'{"tool":"stack","data":{"variables":{"x":[3,1000000.000000000001]},'
            b'"terms":{"x":1},"limits":[1,1000000]}}'
        )
        result = json.loads(invoke("-", data=raw).stdout)["result"]
        self.assertEqual(result["upper_margin"], -1e-12)
        self.assertFalse(result["within_limits"])

    def test_tool_inventory(self):
        inventory = json.loads(invoke("--list").stdout)
        self.assertIn("witness", inventory)
        self.assertIn("gdt", inventory)

    def test_invalid_json_does_not_emit_partial_findings(self):
        for data in [
            b'{"tool":"fit","data":{},"data":{}}',
            b'{"tool":[],"data":{}}',
            b'{"tool":"fit","data":true}',
            b"\xff",
            b"{",
            b"1e999999999999999999999999",
            b" " * 1048577,
        ]:
            with self.subTest(length=len(data)):
                result = invoke("-", data=data)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertNotIn(b"Traceback", result.stderr)


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK missing")
class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_round_trip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from dimsift.tolerance import calculate, descriptions

        server = StdioServerParameters(
            command=sys.executable, args=["-B", "-m", "dimsift.tolerance.mcp"], cwd=str(ROOT)
        )
        async with stdio_client(server) as (reader, writer):
            async with ClientSession(reader, writer) as client:
                await client.initialize()
                tools = await client.list_tools()
                self.assertEqual(
                    {t.name for t in tools.tools}, {"tolerance_" + k for k in descriptions()}
                )
                for source in sorted(EXAMPLE.parent.glob("*.json")):
                    with self.subTest(example=source.name):
                        request = json.loads(source.read_text(encoding="utf-8"))
                        reply = await client.call_tool(
                            "tolerance_" + request["tool"], {"data": request["data"]}
                        )
                        self.assertFalse(reply.isError)
                        self.assertEqual(json.loads(reply.content[0].text), calculate(request))
                bad = await client.call_tool("tolerance_stack", {"data": {"file": "case.json"}})
                self.assertTrue(bad.isError)


if __name__ == "__main__":
    unittest.main()
