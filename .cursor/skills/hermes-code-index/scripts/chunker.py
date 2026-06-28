"""Split a source file into retrieval chunks.

Strategy, in order of preference:
  1. Code files in a supported language -> tree-sitter, one chunk per
     function / class / similar definition. Oversized definitions are split
     into their child definitions; lines not covered by any definition
     (imports, module-level code) are captured as line-window "gap" chunks so
     coverage is complete.
  2. Any other text file -> overlapping line-window chunks.
  3. ``.pdf`` -> one chunk per page via pypdf (if installed).
  4. Binary files -> skipped (empty list).

Run directly to preview a file's chunks:

    python chunker.py path/to/file.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from tree_sitter_language_pack import get_parser
except ImportError:  # tree-sitter optional; line-window fallback still works
    get_parser = None

try:
    from pypdf import PdfReader
except ImportError:  # pypdf optional; only needed for .pdf files
    PdfReader = None


WINDOW = 60          # lines per line-window chunk
OVERLAP = 10         # overlap between consecutive line-window chunks
MAX_DEF_LINES = 120  # definitions larger than this are split into children


# Map file extension -> tree-sitter language name (as used by the language pack).
EXT_LANG = {
    ".py": "python",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "tsx",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".c": "c", ".h": "c",
    ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hh": "cpp",
    ".rb": "ruby",
    ".php": "php",
    ".cs": "csharp",
    ".swift": "swift",
    ".kt": "kotlin", ".kts": "kotlin",
    ".scala": "scala",
}

# Per-language tree-sitter node types that represent a "definition" chunk unit.
CHUNK_TYPES = {
    "python": {"function_definition", "class_definition", "decorated_definition"},
    "javascript": {"function_declaration", "class_declaration", "method_definition",
                   "generator_function_declaration"},
    "typescript": {"function_declaration", "class_declaration", "method_definition",
                   "interface_declaration", "abstract_class_declaration", "enum_declaration"},
    "tsx": {"function_declaration", "class_declaration", "method_definition",
            "interface_declaration", "abstract_class_declaration", "enum_declaration"},
    "go": {"function_declaration", "method_declaration", "type_declaration"},
    "rust": {"function_item", "struct_item", "impl_item", "enum_item", "trait_item", "mod_item"},
    "java": {"method_declaration", "class_declaration", "interface_declaration",
             "enum_declaration", "constructor_declaration"},
    "c": {"function_definition", "struct_specifier"},
    "cpp": {"function_definition", "class_specifier", "struct_specifier"},
    "ruby": {"method", "class", "module", "singleton_method"},
    "php": {"function_definition", "class_declaration", "method_declaration"},
    "csharp": {"method_declaration", "class_declaration", "interface_declaration",
               "struct_declaration"},
    "swift": {"function_declaration", "class_declaration", "protocol_declaration"},
    "kotlin": {"function_declaration", "class_declaration", "object_declaration"},
    "scala": {"function_definition", "class_definition", "object_definition", "trait_definition"},
}

# Extensions we never try to read as text.
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".svg",
    ".zip", ".gz", ".bz2", ".xz", ".tar", ".7z", ".rar",
    ".so", ".dylib", ".dll", ".bin", ".pyc", ".pyo", ".class", ".o", ".a",
    ".exe", ".whl", ".jar", ".wasm",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp4", ".mp3", ".wav", ".ogg", ".flac", ".mov", ".avi", ".webm",
    ".pdf",  # handled separately before the binary check
    ".db", ".sqlite", ".sqlite3",
}


@dataclass
class Chunk:
    """A retrievable slice of a file.

    ``start``/``end`` are 1-based, inclusive line numbers (or page numbers for
    PDFs). ``text`` is the raw content of that slice.
    """

    path: str
    start: int
    end: int
    text: str


def _looks_binary(data: bytes, ext: str) -> bool:
    if ext in BINARY_EXTS:
        return True
    return b"\x00" in data[:8192]


def _line_window_chunks(path: str, text: str) -> list[Chunk]:
    """Split text into overlapping fixed-size line windows."""
    lines = text.splitlines()
    n = len(lines)
    if n == 0:
        return []
    chunks: list[Chunk] = []
    step = max(1, WINDOW - OVERLAP)
    i = 0
    while i < n:
        window = lines[i:i + WINDOW]
        body = "\n".join(window)
        if body.strip():
            chunks.append(Chunk(path, i + 1, i + len(window), body))
        if i + WINDOW >= n:
            break
        i += step
    return chunks


def _gap_chunks(path: str, lines: list[str], covered: list[bool]) -> list[Chunk]:
    """Capture contiguous runs of lines not covered by any definition."""
    chunks: list[Chunk] = []
    n = len(lines)
    i = 0
    while i < n:
        if covered[i]:
            i += 1
            continue
        j = i
        while j < n and not covered[j]:
            j += 1
        region = lines[i:j]
        k = 0
        while k < len(region):
            window = region[k:k + WINDOW]
            body = "\n".join(window)
            if body.strip():
                chunks.append(Chunk(path, i + k + 1, i + k + len(window), body))
            k += WINDOW
        i = j
    return chunks


def _collect_def_nodes(node, types: set[str]) -> list:
    """Recursively gather definition nodes, splitting oversized ones."""
    found = []
    for child in node.named_children:
        if child.type in types:
            n_lines = child.end_point[0] - child.start_point[0] + 1
            if n_lines > MAX_DEF_LINES:
                inner = _collect_def_nodes(child, types)
                found.extend(inner if inner else [child])
            else:
                found.append(child)
        else:
            found.extend(_collect_def_nodes(child, types))
    return found


def _ts_chunks(path: str, text: str, lang: str) -> list[Chunk]:
    """Chunk a code file by its tree-sitter definitions, filling gaps."""
    parser = get_parser(lang)
    src = text.encode("utf-8")
    tree = parser.parse(src)
    nodes = _collect_def_nodes(tree.root_node, CHUNK_TYPES[lang])

    lines = text.splitlines()
    covered = [False] * len(lines)
    chunks: list[Chunk] = []
    for node in nodes:
        start_row = node.start_point[0]
        end_row = node.end_point[0]
        body = src[node.start_byte:node.end_byte].decode("utf-8", errors="replace")
        if not body.strip():
            continue
        chunks.append(Chunk(path, start_row + 1, end_row + 1, body))
        for row in range(start_row, min(end_row + 1, len(covered))):
            covered[row] = True

    chunks.extend(_gap_chunks(path, lines, covered))
    if not chunks:
        return _line_window_chunks(path, text)
    chunks.sort(key=lambda c: c.start)
    return chunks


def _pdf_chunks(p: Path) -> list[Chunk]:
    if PdfReader is None:
        return []
    try:
        reader = PdfReader(str(p))
    except Exception:
        return []
    chunks: list[Chunk] = []
    for page_no, page in enumerate(reader.pages, 1):
        try:
            body = (page.extract_text() or "").strip()
        except Exception:
            body = ""
        if body:
            chunks.append(Chunk(str(p), page_no, page_no, body))
    return chunks


def chunk_file(path) -> list[Chunk]:
    """Return the list of chunks for a single file (empty if skipped)."""
    p = Path(path)
    ext = p.suffix.lower()

    if ext == ".pdf":
        return _pdf_chunks(p)

    try:
        data = p.read_bytes()
    except OSError:
        return []
    if _looks_binary(data, ext):
        return []

    text = data.decode("utf-8", errors="replace")
    if not text.strip():
        return []

    lang = EXT_LANG.get(ext)
    if lang and get_parser is not None and lang in CHUNK_TYPES:
        try:
            return _ts_chunks(str(p), text, lang)
        except Exception:
            return _line_window_chunks(str(p), text)
    return _line_window_chunks(str(p), text)


def _main(argv: list[str]) -> int:
    if not argv:
        print("usage: python chunker.py <file>", file=sys.stderr)
        return 2
    target = argv[0]
    chunks = chunk_file(target)
    print(f"{target}: {len(chunks)} chunk(s)\n")
    for i, c in enumerate(chunks, 1):
        preview = c.text if len(c.text) <= 200 else c.text[:200] + " ..."
        print(f"--- chunk {i}  lines {c.start}-{c.end} ---")
        print(preview)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
