from flask import Flask, render_template, request
import time
import sys
import os

app = Flask(__name__)

# =============================
# Algorithm code strings (Show Algorithm)
# =============================
ITERATIVE_CODE = r'''def count_iterative(domains: list[str]) -> tuple[dict[str, int], int]:
    freq: dict[str, int] = {}
    basic_ops = 0
    for d in domains:
        freq[d] = freq.get(d, 0) + 1
        basic_ops += 1
    return freq, basic_ops
'''

RECURSIVE_CODE = r'''def count_recursive(domains: list[str]) -> tuple[dict[str, int], int, int]:
    n = len(domains)
    sys.setrecursionlimit(max(2000, n + 50))

    freq: dict[str, int] = {}
    basic_ops = 0
    max_depth = 0

    def helper(i: int, depth: int) -> None:
        nonlocal basic_ops, max_depth
        if depth > max_depth:
            max_depth = depth
        if i >= n:
            return
        d = domains[i]
        freq[d] = freq.get(d, 0) + 1
        basic_ops += 1
        helper(i + 1, depth + 1)

    helper(0, 1)
    return freq, basic_ops, max_depth
'''

# -----------------------------
# Parsing input: 1 domain per line
# -----------------------------
def parse_domains(text: str) -> list[str]:
    domains = []
    for line in text.splitlines():
        d = line.strip()
        if d:
            domains.append(d)
    return domains

# -----------------------------
# Iterative frequency counting
# Returns (freq, basic_ops)
# basic_ops = jumlah update counter (≈ n)
# -----------------------------
def count_iterative(domains: list[str]) -> tuple[dict[str, int], int]:
    freq: dict[str, int] = {}
    basic_ops = 0
    for d in domains:
        freq[d] = freq.get(d, 0) + 1
        basic_ops += 1
    return freq, basic_ops

# -----------------------------
# Recursive frequency counting
# Returns (freq, basic_ops, max_depth)
# max_depth ≈ n untuk rekursi linear
# -----------------------------
def count_recursive(domains: list[str]) -> tuple[dict[str, int], int, int]:
    n = len(domains)
    sys.setrecursionlimit(max(2000, n + 50))

    freq: dict[str, int] = {}
    basic_ops = 0
    max_depth = 0

    def helper(i: int, depth: int) -> None:
        nonlocal basic_ops, max_depth
        if depth > max_depth:
            max_depth = depth
        if i >= n:
            return
        d = domains[i]
        freq[d] = freq.get(d, 0) + 1
        basic_ops += 1
        helper(i + 1, depth + 1)

    helper(0, 1)
    return freq, basic_ops, max_depth

# -----------------------------
# Suspicious definition (simple): freq > 1
# -----------------------------
def suspicious_from_freq(freq: dict[str, int]) -> list[tuple[str, int]]:
    dupes = [(d, c) for d, c in freq.items() if c > 1]
    dupes.sort(key=lambda x: (-x[1], x[0]))
    return dupes

# -----------------------------
# Routes
# -----------------------------
@app.get("/")
def index():
    return render_template("index.html", input_text="", result=None, error=None)

@app.get("/algorithm")
def algorithm():
    return render_template(
        "algorithm.html",
        iterative_code=ITERATIVE_CODE,
        recursive_code=RECURSIVE_CODE
    )

@app.post("/run")
def run():
    text = request.form.get("domains", "")
    domains = parse_domains(text)
    n = len(domains)

    # Guardrails
    if n == 0:
        return render_template(
            "index.html",
            input_text=text,
            result=None,
            error="Input kosong. Isi minimal 1 domain (1 domain per baris)."
        )

    if n > 20000:
        return render_template(
            "index.html",
            input_text=text,
            result=None,
            error="Terlalu banyak baris (maks 20000) biar aplikasi tetap stabil."
        )

    # Rekursif: batasi agar aman stack
    if n > 8000:
        return render_template(
            "index.html",
            input_text=text,
            result=None,
            error="Untuk menjaga stabilitas: maksimum 8000 domain (karena ada mode rekursif)."
        )

    try:
        # Iterative timing
        t0 = time.perf_counter()
        freq_iter, ops_iter = count_iterative(domains)
        t1 = time.perf_counter()
        iter_ms = (t1 - t0) * 1000.0

        # Recursive timing
        t2 = time.perf_counter()
        freq_rec, ops_rec, depth_rec = count_recursive(domains)
        t3 = time.perf_counter()
        rec_ms = (t3 - t2) * 1000.0

        dupes_iter = suspicious_from_freq(freq_iter)[:20]

        result = {
            "n": n,
            "iter": {
                "elapsed_ms": iter_ms,
                "unique": len(freq_iter),
                "dupe_count": len([1 for _, c in freq_iter.items() if c > 1]),
                "top_dupes": dupes_iter,
                "basic_ops": ops_iter
            },
            "rec": {
                "elapsed_ms": rec_ms,
                "unique": len(freq_rec),
                "dupe_count": len([1 for _, c in freq_rec.items() if c > 1]),
                "basic_ops": ops_rec,
                "stack_frames_est": depth_rec
            },
            "faster": "iterative" if iter_ms <= rec_ms else "recursive"
        }

        return render_template("index.html", input_text=text, result=result, error=None)

    except RecursionError:
        return render_template(
            "index.html",
            input_text=text,
            result=None,
            error="RecursionError: input terlalu besar untuk rekursif. Kurangi jumlah domain."
        )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
