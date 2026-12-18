"""End-to-end test: start server.py over stdio, list tools, call them."""
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BAD = "【Lumora】 LED Striscia 5M 16.4ft Waterproof with Remote - Beste Kwaliteit!! Lumora"
GOOD = "Lumora LED-strip 5 meter - RGB - Met afstandsbediening - Waterdicht IP65"

async def main():
    params = StdioServerParameters(command=sys.executable, args=["server.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            for t in (BAD, GOOD):
                res = await s.call_tool("check_listing", {"title": t, "brand": "Lumora"})
                data = res.structured_content or json.loads(res.content[0].text)
                data = data.get("result", data)
                print(f"\n{data['score']} {data['verdict']}: {t}")
                for i in data["issues"]:
                    print(f"  [{i['severity']}] {i['rule']}: {i['found']}")
            res = await s.call_tool("check_titles", {"titles": [BAD, GOOD, "Lamp"], "brand": "Lumora"})
            data = res.structured_content or {}
            rows = data.get("result", data)
            res = await s.call_tool("check_gpsr", {"manufacturer_name": "Shenzhen Lumora Lighting Co., Ltd",
                "manufacturer_address": "Building 5, 88 Gaoxin Road, Nanshan District, Shenzhen 518057, China",
                "manufacturer_contact": "https://www.lumora.cn", "warnings_nl": "Keep away from children"})
            g = res.structured_content or json.loads(res.content[0].text)
            g = g.get("result", g)
            print("\ngpsr ready:", g["ready"], "in_eu:", g["manufacturer_in_eu"], "missing:", g["missing"])
            for c in g["checks"]:
                if not c["ok"]: print("  -", c["role"], c["check"], "->", c["fix"])
            print("\nbatch order:", [(r["score"], r["title"][:20]) for r in rows])
asyncio.run(main())
