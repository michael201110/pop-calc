"""Small local client for the user-enabled Fusion MCP server; no UI guessing."""
import requests,json
URL="http://127.0.0.1:27182/mcp"
class FusionMCP:
 def __init__(self):
  self.s=requests.Session();self.s.trust_env=False
  self.h={"Accept":"application/json, text/event-stream"}
  r=self.rpc("initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"popcalc-Codex","version":"24.0"}})
  self.h["MCP-Protocol-Version"]=r["result"]["protocolVersion"];self.rpc("notifications/initialized",notification=True)
 def rpc(self,method,params=None,notification=False):
  x={"jsonrpc":"2.0","method":method}
  if not notification:x["id"]=1
  if params is not None:x["params"]=params
  r=self.s.post(URL,headers=self.h,json=x,timeout=120);r.raise_for_status()
  if r.headers.get("mcp-session-id"):self.h["Mcp-Session-Id"]=r.headers["mcp-session-id"]
  if not r.content:return {}
  try:return r.json()
  except ValueError:
   data=[json.loads(z[6:]) for z in r.text.splitlines() if z.startswith("data: ")]
   return data[-1] if data else {}
 def call(self,name,args):return self.rpc("tools/call",{"name":name,"arguments":args})
 def read(self,args):return self.call("fusion_mcp_read",args)
