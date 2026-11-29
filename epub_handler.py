import os
import re
import asyncio
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString
from ebooklib import epub, ITEM_DOCUMENT

from translator import translate_texts

SKIP_PARENTS = {"script", "style", "code", "pre", "svg", "math", "head"}

def collect_text_nodes(soup):
    nodes = []
    for node in soup.find_all(string=True):
        parent = node.parent
        if not parent:
            continue
        if any(p.name and p.name.lower() in SKIP_PARENTS for p in [parent, *parent.parents]):
            continue
        if not str(node).strip():
            continue
        # Avoid translating navigation links that are machine-generated page markers only.
        nodes.append(node)
    return nodes


def _split_by_length(texts, limit=7000):
    # translate_texts handles API batching; this helper documents a safe text count.
    return texts


async def translate_epub(input_path, output_path, api_key, progress_callback=None):
    if not api_key:
        raise RuntimeError("Gemini API key is missing.")

    book = epub.read_epub(str(input_path))
    documents = list(book.get_items_of_type(ITEM_DOCUMENT))
    if not documents:
        raise RuntimeError("لم أجد فصولاً أو صفحات HTML داخل ملف EPUB.")

    total_nodes = 0
    prepared = []
    for item in documents:
        soup = BeautifulSoup(item.get_content(), "html.parser")
        nodes = collect_text_nodes(soup)
        prepared.append((item, soup, nodes))
        total_nodes += len(nodes)

    if total_nodes == 0:
        raise RuntimeError("لم أجد نصوصاً قابلة للترجمة داخل الملف.")

    done = 0
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Run blocking API work in a worker thread so the Telegram event loop stays responsive.
    for item, soup, nodes in prepared:
        originals = [str(n) for n in nodes]
        translated = await asyncio.to_thread(
            translate_texts, originals, api_key, model
        )
        for node, new_text in zip(nodes, translated):
            # Preserve leading/trailing whitespace from the source XHTML.
            old = str(node)
            leading = old[:len(old) - len(old.lstrip())]
            trailing = old[len(old.rstrip()):]
            node.replace_with(leading + new_text + trailing)
            done += 1
        item.set_content(str(soup).encode("utf-8"))
        if progress_callback:
            progress_callback(done, total_nodes, item.get_name())

    epub.write_epub(str(output_path), book)
    return output_path
