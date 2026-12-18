# bol-listing-mcp

An MCP server that lets Claude check Dutch product listings for bol.com and Amazon.nl.

Since 2026 bol.com takes items offline when GPSR product-safety data is missing. And machine-translated listings are everywhere on bol.com: Italian or English words left in the title, sizes in inches, 【brackets】, the brand twice, "Beste kwaliteit!!". This server gives Claude three tools to catch that:

| Tool | What it does |
|------|--------------|
| `check_listing` | Scores one title (and optional description) from 0 to 100 and lists every issue |
| `check_titles` | Checks a whole list of titles, worst first |
| `check_gpsr` | Checks a product's GPSR data the way bol.com asks for it: full manufacturer address, e-mail or contact link (a general website is not enough), an EU responsible operator when the maker is outside the EU, warnings in Dutch |
| `list_rules` | Shows every rule and its severity |

All tools are read-only and work offline. No API keys.

## Example

```
check_listing("【Lumora】 LED Striscia 5M 16.4ft Waterproof with Remote - Beste Kwaliteit!! Lumora", brand="Lumora")
```

Score **37, rewrite**: words that are not Dutch (striscia, waterproof, with, remote), feet instead of metres, Asian brackets, a superlative, repeated punctuation, brand not first and brand twice.

```
check_listing("Lumora LED-strip 5 meter - RGB - Met afstandsbediening - Waterdicht IP65", brand="Lumora")
```

Score **100, ready**.

## Install

```
python -m venv .venv
.venv\Scripts\pip install "mcp[cli]"
```

### Claude Code

```
claude mcp add bol-listing-checker -- C:\path\to\.venv\Scripts\python.exe C:\path\to\server.py
```

### Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "bol-listing-checker": {
      "command": "C:\\path\\to\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\server.py"]
    }
  }
}
```

Then ask Claude: "Check these bol titles and rewrite the bad ones in natural Dutch."

## Test

`python test_client.py` starts the server over stdio, lists the tools and calls them.

## Note

The rules summarise bol.com's public content guidelines and common translation mistakes. It is a checklist, not bol's own content score, which is not public.

Built by Manu Digital. Need a custom MCP server for your own tools? Contact via Fiverr.

MIT licence.
