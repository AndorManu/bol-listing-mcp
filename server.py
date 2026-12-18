"""bol-listing-mcp: an MCP server that lets Claude check Dutch bol.com listings.

Run: python server.py   (stdio transport, for Claude Desktop or Claude Code)
"""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

import checks
import gpsr

server = MCPServer(
    name="bol-listing-checker",
    instructions=(
        "Checks Dutch product listings for bol.com and Amazon.nl. Call check_listing with a title, "
        "and optionally the description and brand. Explain each issue in plain words and offer a "
        "corrected title in natural Dutch."
    ),
)

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


@server.tool(annotations=READ_ONLY)
def check_listing(title: str, description: str = "", brand: str = "") -> dict:
    """Check one product listing. Returns a 0-100 score, a verdict and every issue found.

    Args:
        title: The product title as it appears on bol.com.
        description: The product description, plain text or simple HTML. Optional.
        brand: The brand name, to check it leads the title. Optional.
    """
    return checks.check_listing(title, description, brand)


@server.tool(annotations=READ_ONLY)
def check_titles(titles: list[str], brand: str = "") -> list[dict]:
    """Check many titles at once, worst first. Use for a whole catalogue export.

    Args:
        titles: Product titles, one per item.
        brand: Brand name shared by all items. Optional.
    """
    results = [{"title": t, **checks.check_listing(t, "", brand)} for t in titles]
    return sorted(results, key=lambda r: r["score"])


@server.tool(annotations=READ_ONLY)
def check_gpsr(
    manufacturer_name: str,
    manufacturer_address: str,
    manufacturer_contact: str,
    rep_name: str = "",
    rep_address: str = "",
    rep_contact: str = "",
    warnings_nl: str = "",
) -> dict:
    """Check one product's GPSR data against what bol.com asks before items go offline.

    Args:
        manufacturer_name: Manufacturer or trademark holder.
        manufacturer_address: Postal address, lines or comma separated, with country.
        manufacturer_contact: E-mail or a direct link to a contact page.
        rep_name: EU responsible economic operator name (needed if the manufacturer is outside the EU).
        rep_address: EU responsible operator postal address.
        rep_contact: EU responsible operator e-mail or contact link.
        warnings_nl: The safety warnings text as it will appear on bol.
    """
    return gpsr.check_gpsr(manufacturer_name, manufacturer_address, manufacturer_contact,
                           rep_name, rep_address, rep_contact, warnings_nl)


@server.tool(annotations=READ_ONLY)
def list_rules() -> list[dict]:
    """List every rule the checker applies, with its severity."""
    return checks.rules()


if __name__ == "__main__":
    server.run("stdio")
