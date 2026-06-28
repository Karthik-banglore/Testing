# Python built-ins and library functions glossary

Reusable one-line, plain-English explanations. Copy the relevant entries into
the LaTeX "Built-ins and Library Functions" section and add any that are
missing. Keep explanations beginner-friendly.

## Built-in functions

- `len(x)` - number of items in a container (list, string, dict, ...).
- `range(n)` - produces the integers 0..n-1, used for counting loops.
- `enumerate(seq, start)` - yields `(index, item)` pairs while looping.
- `zip(a, b)` - pairs up items from two sequences position by position.
- `sorted(seq, key=...)` - returns a new sorted list; `key` chooses the sort field.
- `sum(seq)` - adds up the numbers in a sequence.
- `min(seq)` / `max(seq)` - smallest / largest item.
- `open(path, mode)` - opens a file and returns a file object; `"rb"` = read bytes.
- `print(...)` - writes text to standard output.
- `int(x)` / `float(x)` / `str(x)` - convert a value to that type.
- `list(x)` / `set(x)` / `dict(...)` - build a list / set / dict from items.
- `isinstance(x, T)` - True if `x` is of type `T`.
- `iter(callable, sentinel)` - calls `callable()` repeatedly until it returns `sentinel`.
- `raise SystemExit(code)` - exit the program with an exit status.

## pathlib

- `pathlib.Path(p)` - an object representing a filesystem path.
- `Path.home()` - the current user's home directory.
- `Path.resolve()` - the absolute, symlink-free version of a path.
- `Path.suffix` - the file extension, including the dot (e.g. `.py`).
- `Path.name` - the final path component (filename).
- `Path.read_bytes()` - read the whole file as bytes.
- `Path.read_text()` - read the whole file as text.
- `Path.is_dir()` / `Path.is_symlink()` - type checks on a path.
- `Path.stat().st_size` - file size in bytes.
- `Path.mkdir(parents=, exist_ok=)` - create a directory.

## hashlib

- `hashlib.sha256()` - create a SHA-256 hashing object.
- `.update(bytes)` - feed more bytes into the hash.
- `.hexdigest()` - the final hash as a hexadecimal string.
- `hashlib.sha1()` - SHA-1 hash (used here only as a short, non-secure id).

## json

- `json.dumps(obj)` - serialize a Python object to a JSON string.
- `json.loads(s)` - parse a JSON string back into a Python object.

## sqlite3

- `sqlite3.connect(path)` - open (or create) a SQLite database file.
- `conn.execute(sql, params)` - run one SQL statement safely with parameters.
- `conn.executemany(sql, rows)` - run the same statement for many rows.
- `conn.executescript(sql)` - run several SQL statements at once.
- `cursor.fetchone()` - fetch the next result row (or `None`).
- `conn.commit()` - persist pending writes to disk.
- `conn.close()` - close the database connection.

## os

- `os.walk(root)` - recursively yields `(dirpath, dirnames, filenames)`.
- `os.path.relpath(p, start)` - path of `p` relative to `start`.
- `os.path.join(a, b)` - join path components with the OS separator.
- `os.environ.get(key, default)` - read an environment variable.
- `os.sep` - the OS path separator (`/` on Linux).

## argparse

- `argparse.ArgumentParser(...)` - builds a command-line argument parser.
- `parser.add_argument(...)` - declare one flag or positional argument.
- `parser.parse_args(argv)` - parse the command line into an object.

## numpy

- `np.asarray(x, dtype)` - turn data into an ndarray of a given type.
- `np.vstack(rows)` - stack 1-D arrays into a 2-D matrix (row per item).
- `np.zeros((n, m))` - an all-zeros array of the given shape.
- `np.linalg.norm(v)` - the length (L2 norm) of a vector.
- `matrix @ vector` - matrix-vector product (here: all cosine scores at once).
- `np.argpartition(a, k)` - cheaply find the indices of the k smallest values.
- `np.argsort(a)` - indices that would sort the array.

## urllib (standard library HTTP)

- `urllib.request.Request(url, data, headers)` - describe an HTTP request.
- `urllib.request.urlopen(req, timeout=)` - send it and get a response object.

## Other libraries used in this project

- `sentence_transformers.SentenceTransformer(name)` - load an embedding model.
- `.encode(texts, normalize_embeddings=True)` - turn texts into unit vectors.
- `tree_sitter_language_pack.get_parser(lang)` - get a syntax parser for a language.
- `parser.parse(bytes)` - build a syntax tree (AST) from source code.
- `node.named_children` / `node.start_point` / `node.end_byte` - tree-walking accessors.
- `pypdf.PdfReader(path)` - open a PDF; `.pages[i].extract_text()` pulls its text.
