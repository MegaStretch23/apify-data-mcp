import json, sys, io, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import apify_data_mcp as m

class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): pass

def call(msg, token="t", opener=None):
    return m.handle(msg, token, opener or (lambda *a, **k: R(b"[]")))

def test_init():
    assert call({"id": 1, "method": "initialize"})["result"]["serverInfo"]["name"] == "apify-data-mcp"

def test_list_five_tools_with_schema():
    t = call({"id": 1, "method": "tools/list"})["result"]["tools"]
    assert len(t) == 5 and all(x["inputSchema"]["type"] == "object" and len(x["description"]) > 60 for x in t)

def test_notification_no_reply():
    assert call({"method": "notifications/initialized"}) is None

def test_unknown_tool():
    assert "error" in call({"id": 2, "method": "tools/call", "params": {"name": "x"}})

def test_no_token():
    r = call({"id": 2, "method": "tools/call", "params": {"name": "telegram_channel_posts", "arguments": {}}}, token=None)
    assert r["result"]["isError"]

def test_call_builds_url_and_returns_rows():
    seen = {}
    def op(req, timeout=0):
        seen["url"] = req.full_url; seen["body"] = json.loads(req.data)
        return R(json.dumps([{"text": "hi"}]).encode())
    r = call({"id": 3, "method": "tools/call", "params": {"name": "telegram_channel_posts", "arguments": {"channels": ["durov"], "maxMessagesPerChannel": 3}}}, opener=op)
    assert "johnveds15~telegram-channel-scraper/run-sync-get-dataset-items" in seen["url"] and "limit=3" in seen["url"]
    assert json.loads(r["result"]["content"][0]["text"]) == [{"text": "hi"}]

def test_http_error_reported():
    def op(req, timeout=0): raise urllib.error.HTTPError("u", 402, "x", {}, io.BytesIO(b"limit"))
    r = call({"id": 4, "method": "tools/call", "params": {"name": "us_building_permits", "arguments": {"cities": ["austin"]}}}, opener=op)
    assert r["result"]["isError"] and "402" in r["result"]["content"][0]["text"]

def _capture(name, args):
    seen = {}
    def op(req, timeout=0):
        seen.update(url=req.full_url, body=json.loads(req.data), auth=req.get_header("Authorization"))
        return R(b"[]")
    call({"id": 5, "method": "tools/call", "params": {"name": name, "arguments": args}}, opener=op)
    return seen

def test_permit_cap_reaches_the_actor():
    assert _capture("us_building_permits", {"cities": ["austin"]})["body"]["maxResults"] == 50
    got = _capture("us_building_permits", {"cities": ["austin"], "maxItems": 3})
    assert got["body"]["maxResults"] == 3 and "maxItems" not in got["body"]

def test_token_in_header_and_sec_cost_cap_passed_through():
    got = _capture("sec_8k_material_events", {"secContactEmail": "a@example.com", "maxFilings": 20})
    assert got["auth"] == "Bearer t" and "token=" not in got["url"] and got["body"]["maxFilings"] == 20
