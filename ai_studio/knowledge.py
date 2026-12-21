"""Local source ingestion and project-scoped dense/sparse retrieval. Never execute repository files."""

import io
import json
import math
import re
import sqlite3
import stat
import zipfile
import zlib
from collections import Counter
from contextlib import closing
from pathlib import PurePosixPath

import httpx

from .models import URL, fingerprint, identify

TEXT = {
    ".txt",
    ".md",
    ".rst",
    ".py",
    ".sql",
    ".js",
    ".ts",
    ".java",
    ".cpp",
    ".c",
    ".h",
    ".ipynb",
}
MAX_TEXT = 120000
IGNORE = {
    "venv",
    "node_modules",
    "target",
    "build",
    "dist",
    "__pycache__",
    "vendor",
    "secrets",
    "private",
    "credentials",
}
SECRET = re.compile(
    r'(?i)\b(?:password|secret|token|api[_-]?key|private[_-]?key)\b\s*["\x27]?\s*[:=]|-----BEGIN [^\n]*PRIVATE KEY|\b(?:ghp_|sk-)[\w-]{16,}'
)


def safe_zip(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    if len(z.infolist()) > 3000 or sum(i.file_size for i in z.infolist()) > 48_000_000:
        raise ValueError("Завеликий архів. Виберіть підкаталог.")
    for i in z.infolist():
        path = PurePosixPath(i.filename.replace("\\", "/"))
        if (
            path.is_absolute()
            or ".." in path.parts
            or i.flag_bits & 1
            or stat.S_ISLNK(i.external_attr >> 16)
        ):
            raise ValueError("Неприпустимий шлях або тип запису в архіві.")
    return z


def extract(name, raw):
    """Return plain text for inspection. Only this preview becomes project input."""
    if len(raw) > 12_000_000:
        raise ValueError("Максимум 12 МБ на файл.")
    fmt = PurePosixPath(name).suffix.lower()
    parts = []
    skipped = 0
    total = 0

    def add(label, text):
        nonlocal total
        if not text.strip():
            return
        value = "# [" + label + "]\n" + text.strip()
        total += len(value) + 1
        if total > MAX_TEXT:
            raise ValueError("Виберіть менше файлів або коротший документ.")
        parts.append(value)

    if fmt == ".pdf":
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > 180:
            raise ValueError("Виберіть PDF без пароля до 180 сторінок.")
        for n, p in enumerate(pdf.pages, 1):
            text = p.extract_text() or ""
            if not text.strip():
                skipped += 1
            add(f"{name} · p. {n}", text)
    elif fmt == ".docx":
        from docx import Document
        from docx.table import Table

        with safe_zip(raw):
            pass
        document = Document(io.BytesIO(raw))
        for i, part in enumerate(document.iter_inner_content(), 1):
            text = (
                "\n".join(" | ".join(c.text for c in row.cells) for row in part.rows)
                if isinstance(part, Table)
                else part.text
            )
            add(f"{name} · §{i}", text)
    elif fmt == ".zip":
        with safe_zip(raw) as archive:
            for x in archive.infolist():
                if x.is_dir():
                    continue
                p = PurePosixPath(x.filename.replace("\\", "/"))
                if (
                    any(w.startswith(".") or w.lower() in IGNORE for w in p.parts)
                    or re.search(
                        r"(?i)(?:secret|password|token|credentials|config\.local)",
                        p.name,
                    )
                    or p.suffix.lower() not in TEXT
                    or x.file_size > 250000
                ):
                    skipped += 1
                    continue
                try:
                    text = plain(archive.read(x), p.suffix.lower())
                except (ValueError, KeyError, TypeError):
                    skipped += 1
                    continue
                if SECRET.search(text) or "\0" in text:
                    skipped += 1
                    continue
                add(str(p), text)
    elif fmt in TEXT:
        add(name, plain(raw, fmt))
    else:
        raise ValueError("Виберіть PDF, DOCX, TXT, MD, код або ZIP репозиторію.")
    if not parts:
        raise ValueError(
            "Немає текстових даних. Для сканованого PDF спочатку виконайте OCR."
        )
    return {"text": "\n".join(parts), "included": len(parts), "skipped": skipped}


def plain(data, fmt):
    text = data.decode("utf-8-sig")
    if fmt == ".ipynb":
        return "\n".join(
            "".join(c["source"])
            for c in json.loads(text)["cells"]
            if c.get("cell_type") in ("markdown", "code")
        )
    return text


def chunks(source):
    result = {}
    for n, line in enumerate(source.splitlines(), 1):
        for i in range(0, len(line), 680):
            if part := line[i : i + 680].strip():
                result[f"L{n}.{1 + i // 680}"] = part
    return result


def provenance(source):
    name = "Text"
    result = {}
    for n, line in enumerate(source.splitlines(), 1):
        if line.startswith("# [") and line.endswith("]"):
            name = line[3:-1]
        for k in range(0, len(line), 680):
            result[f"L{n}.{k // 680 + 1}"] = name
    return result


def tokens(text):
    return Counter(s[:7] for s in re.findall(r"[\w./-]{2,}", text.casefold()))


def encode(text, idf):
    weights = {
        s: (1 + math.log(n)) * idf[s] for s, n in tokens(text).items() if s in idf
    }
    length = math.sqrt(sum(x * x for x in weights.values())) or 1
    return {s: v / length for s, v in weights.items()}


def embed(model, texts):
    result = []
    with httpx.Client(trust_env=False, timeout=240) as client:
        for i in range(0, len(texts), 16):
            batch = texts[i : i + 16]
            r = client.post(
                URL + "/api/embed",
                json={
                    "model": model,
                    "input": batch,
                    "truncate": False,
                    "keep_alive": "2m",
                },
            )
            r.raise_for_status()
            vec = r.json()["embeddings"]
            if len(vec) != len(batch) or any(
                not x or not all(map(math.isfinite, x)) for x in vec
            ):
                raise ValueError("Некоректні вектори Ollama.")
            result.extend(vec)
    return result


def index(source, method):
    docs = chunks(source)
    if not docs or len(docs) > 3500:
        raise ValueError("Виберіть від 1 до 3500 уривків.")
    freq = Counter(t for s in docs.values() for t in tokens(s))
    idf = {t: math.log((1 + len(docs)) / (1 + n)) + 1 for t, n in freq.items()}
    data = {
        "method": method,
        "hash": fingerprint(source),
        "ids": list(docs),
        "idf": idf,
        "sparse": [encode(t, idf) for t in docs.values()],
    }
    if method != "tfidf":
        if method != "embeddinggemma:latest":
            raise ValueError("Unknown embedder")
        data["identity"] = identify(method)
        data["dense"] = embed(
            method, ["title: source | text: " + v for v in docs.values()]
        )
    return data


def retrieve(data, source, queries, n=6):
    if fingerprint(source) != data["hash"]:
        raise ValueError("Джерело змінилось. Перебудуйте індекс.")
    docs = chunks(source)
    dense = "dense" in data
    if dense:
        if identify(data["method"]) != data["identity"]:
            raise ValueError("Змінилася модель індексації.")
        vectors = embed(
            data["method"], ["task: search result | query: " + q for q in queries]
        )
    results = []
    for j, q in enumerate(queries):
        vec = encode(q, data["idf"])

        def score(i):
            sparse = sum(data["sparse"][i].get(k, 0) * x for k, x in vec.items())
            if not dense:
                return sparse
            return 0.35 * sparse + 0.65 * sum(
                a * b for a, b in zip(data["dense"][i], vectors[j], strict=True)
            )

        top = sorted(range(len(docs)), key=score, reverse=True)[:n]
        results.append({data["ids"][i]: docs[data["ids"][i]] for i in top})
    return results


def project_search(job, store, queries):
    b = job["brief"]
    source = b["source"]
    method = b.get("retrieval", "tfidf")
    if store is None:
        data = index(source, method)
    else:
        with closing(sqlite3.connect(store.db)) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS vectors(id TEXT PRIMARY KEY,vector BLOB)"
            )
            row = conn.execute(
                "SELECT vector FROM vectors WHERE id=?", (job["id"],)
            ).fetchone()
            if row:
                data = json.loads(zlib.decompress(row[0]))
            else:
                data = index(source, method)
                blob = zlib.compress(json.dumps(data, ensure_ascii=False).encode())
                conn.execute("INSERT INTO vectors VALUES (?,?)", (job["id"], blob))
    job["index"] = {
        "method": method,
        "count": len(data["ids"]),
        "identity": data.get("identity"),
        "hash": data["hash"],
    }
    return retrieve(data, source, queries)
