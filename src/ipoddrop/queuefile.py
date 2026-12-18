import re

SECTION_RE = re.compile(r"^===\s*(.+?)\s*(?:→|->)\s*(.+?)\s*===\s*$")
URL_RE = re.compile(r"^(https?://\S+)", re.IGNORECASE)


def parse_queue(text):
    items = []
    dest = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        section = SECTION_RE.match(line)
        if section:
            dest = section.group(2).strip()
            continue
        url = URL_RE.match(line)
        if url:
            items.append({"url": url.group(1), "dest": dest})
    return items
