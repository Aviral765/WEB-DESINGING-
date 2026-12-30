#!/usr/bin/env python3
"""Check local links, anchors, and tag balance in HTML files."""

import sys
from html.parser import HTMLParser
from pathlib import Path

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class HTMLCheck(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.ids = set()
        self.links = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                self.errors.append(f"duplicate id '{attrs['id']}'")
            self.ids.add(attrs["id"])
        if tag in ("a", "area") and "href" in attrs:
            self.links.append(attrs["href"])
        if tag not in VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID_ELEMENTS:
            return
        if not self.stack:
            self.errors.append(f"unexpected </{tag}>")
        elif self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.errors.append(f"unclosed <{self.stack.pop()}>")
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append(f"unexpected </{tag}>")

    def close(self):
        super().close()
        if self.stack:
            self.errors.append("unclosed tags at EOF: " + ", ".join(self.stack))


def check_file(path):
    parser = HTMLCheck()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()

    base = path.parent
    for href in parser.links:
        if href.startswith(("http://", "https://", "mailto:", "tel:")):
            continue
        if href.startswith("#"):
            if href[1:] and href[1:] not in parser.ids:
                parser.errors.append(f"missing anchor: {href}")
            continue
        target = href.partition("#")[0]
        if target and not (base / target).exists():
            parser.errors.append(f"missing local file: {href}")

    return parser.errors


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    files = sorted(p for p in root.rglob("*.html") if ".git" not in p.parts)

    if not files:
        print("No HTML files found.")
        return 0

    results = [(path, check_file(path)) for path in files]
    failed = [(path, errors) for path, errors in results if errors]

    for path, errors in failed:
        print(f"{path.relative_to(root)}:")
        for error in errors:
            print(f"  - {error}")

    if failed:
        print(f"\nFAILED: {len(failed)} of {len(files)} HTML file(s) have issues.")
        return 1

    print(f"OK: checked {len(files)} HTML file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())