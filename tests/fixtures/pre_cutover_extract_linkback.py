import re


def extract_linkback_from_comments(comments_text: str) -> str | None:
    """Extract INFRA-xxx ID from linear-linkback comment.

    Reuses the extraction logic from evolution_utils.extract_linkback_anchor().
    Searches for the linear-linkback marker and extracts the INFRA ID from
    the href or anchor text.

    Args:
        comments_text: Combined comment bodies from gh issue view

    Returns:
        INFRA-xxx ID if found, None otherwise
    """
    if not comments_text or "linear-linkback" not in comments_text:
        return None

    # Split into blocks (blank-line separated)
    blocks = []
    current: list[str] = []
    for line in comments_text.split("\n"):
        if line.strip() == "":
            if current:
                blocks.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current))

    # Find first block containing "linear-linkback" marker
    linkback_block = None
    for block in blocks:
        if "linear-linkback" in block:
            linkback_block = block
            break

    if not linkback_block:
        return None

    # Tier 1: inline HTML comment format <!-- linear-linkback INFRA-xxx -->
    pattern = r"<!--\s*linear-linkback\s+(INFRA-\d+)\s*-->"
    match = re.search(pattern, linkback_block)
    if match:
        return match.group(1)

    # Tier 2a: href format (linear.app/OWNER/issue/INFRA-xxx)
    href_pattern = r'linear\.app/[^/\s"]+/issue/([A-Z]+-\d+)'
    match = re.search(href_pattern, linkback_block)
    if match:
        return match.group(1)

    # Tier 2b: anchor text (<a ...>INFRA-xxx</a>)
    anchor_pattern = r"<a[^>]*>\s*([A-Z]+-\d+)\s*</a>"
    match = re.search(anchor_pattern, linkback_block)
    if match:
        return match.group(1)

    return None
