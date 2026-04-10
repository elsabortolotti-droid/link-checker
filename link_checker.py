#!/usr/bin/env python3
"""
link_checker.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Trova tutti i link in un file HTML o testo
e verifica quali rispondono e quali danno errore.

Utilizzo:
  python3 link_checker.py pagina.html
  python3 link_checker.py file.txt
  python3 link_checker.py pagina.html --export report.csv
  python3 link_checker.py pagina.html --timeout 10 --workers 5

Requisiti:
  pip install requests beautifulsoup4
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import re
import sys
import csv
import argparse
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Errore: installa le dipendenze con:")
    print("  pip install requests beautifulsoup4")
    sys.exit(1)

# ── Costanti ──────────────────────────────────────────────────────────────────
DEFAULT_TIMEOUT = 8
DEFAULT_WORKERS = 10
USER_AGENT = "Mozilla/5.0 (compatible; LinkChecker/1.0)"

STATUS_OK      = "✅ OK"
STATUS_BROKEN  = "❌ BROKEN"
STATUS_TIMEOUT = "⏱  TIMEOUT"
STATUS_ERROR   = "⚠️  ERROR"


def extract_links_html(content):
    """Estrae tutti gli href da un file HTML."""
    soup = BeautifulSoup(content, "html.parser")
    links = set()
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.startswith("http://") or href.startswith("https://"):
            links.add(href)
    return links


def extract_links_text(content):
    """Estrae URL da testo semplice con regex."""
    pattern = r'https?://[^\s\'"<>)\]]+[^\s\'"<>)\].,;!?]'
    return set(re.findall(pattern, content))


def extract_links(filepath):
    """Rileva il tipo di file ed estrae i link."""
    content = filepath.read_text(encoding="utf-8", errors="ignore")
    suffix  = filepath.suffix.lower()

    if suffix in (".html", ".htm"):
        links = extract_links_html(content)
        # Aggiungi anche i link nel testo non taggato
        links |= extract_links_text(content)
    else:
        links = extract_links_text(content)

    return sorted(links)


def check_link(url, timeout):
    """Verifica un singolo link. Restituisce (url, status, code, time_ms)."""
    headers = {"User-Agent": USER_AGENT}
    start   = time.time()

    try:
        resp = requests.head(
            url,
            timeout=timeout,
            allow_redirects=True,
            headers=headers
        )
        # Alcuni server non supportano HEAD — fallback su GET
        if resp.status_code in (405, 403, 400):
            resp = requests.get(
                url,
                timeout=timeout,
                allow_redirects=True,
                headers=headers,
                stream=True
            )

        elapsed = int((time.time() - start) * 1000)
        code    = resp.status_code

        if 200 <= code < 400:
            status = STATUS_OK
        else:
            status = STATUS_BROKEN

        return url, status, code, elapsed

    except requests.exceptions.Timeout:
        elapsed = int((time.time() - start) * 1000)
        return url, STATUS_TIMEOUT, None, elapsed

    except requests.exceptions.SSLError:
        elapsed = int((time.time() - start) * 1000)
        return url, STATUS_ERROR, "SSL Error", elapsed

    except requests.exceptions.ConnectionError:
        elapsed = int((time.time() - start) * 1000)
        return url, STATUS_ERROR, "Connection Error", elapsed

    except Exception as e:
        elapsed = int((time.time() - start) * 1000)
        return url, STATUS_ERROR, str(e)[:40], elapsed


def check_all_links(links, timeout, workers):
    """Verifica tutti i link in parallelo."""
    results = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(check_link, url, timeout): url for url in links}

        done = 0
        for future in as_completed(futures):
            done += 1
            url, status, code, elapsed = future.result()
            results.append((url, status, code, elapsed))
            # Progress inline
            print(f"  [{done}/{len(links)}] {status} {code or ''} — {url[:60]}", flush=True)

    return sorted(results, key=lambda x: (x[1], x[0]))


def print_report(results, filepath):
    total   = len(results)
    ok      = sum(1 for r in results if r[1] == STATUS_OK)
    broken  = sum(1 for r in results if r[1] == STATUS_BROKEN)
    timeout = sum(1 for r in results if r[1] == STATUS_TIMEOUT)
    errors  = sum(1 for r in results if r[1] == STATUS_ERROR)

    print(f"\n{'━' * 65}")
    print(f"  🔗 Link Checker Report")
    print(f"  File   : {filepath.name}")
    print(f"  Totale : {total} link")
    print(f"  ✅ OK      : {ok}")
    print(f"  ❌ Broken  : {broken}")
    print(f"  ⏱  Timeout : {timeout}")
    print(f"  ⚠️  Error   : {errors}")
    print(f"{'━' * 65}")

    if broken or timeout or errors:
        print("\n── LINK CON PROBLEMI ────────────────────────────────────────")
        for url, status, code, elapsed in results:
            if status != STATUS_OK:
                print(f"  {status} [{code or '—':>15}] {url}")

    print(f"\n{'━' * 65}")


def export_csv(results, output_path):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["URL", "Status", "HTTP Code", "Time (ms)"])
        for url, status, code, elapsed in results:
            writer.writerow([url, status.replace("✅","").replace("❌","").replace("⏱","").replace("⚠️","").strip(), code or "", elapsed])
    print(f"\n  Report CSV salvato in: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Link Checker — verifica tutti i link in un file HTML o testo"
    )
    parser.add_argument("input",      help="File HTML o testo da analizzare")
    parser.add_argument("--export",   metavar="FILE.csv", help="Esporta risultati in CSV")
    parser.add_argument("--timeout",  type=int, default=DEFAULT_TIMEOUT,
                        help=f"Timeout in secondi per ogni link (default: {DEFAULT_TIMEOUT})")
    parser.add_argument("--workers",  type=int, default=DEFAULT_WORKERS,
                        help=f"Richieste parallele (default: {DEFAULT_WORKERS})")
    args = parser.parse_args()

    filepath = Path(args.input)
    if not filepath.exists():
        print(f"Errore: '{filepath}' non trovato.")
        sys.exit(1)

    print(f"\n  📄 Analisi: {filepath.name}")
    links = extract_links(filepath)

    if not links:
        print("  Nessun link trovato nel file.")
        sys.exit(0)

    print(f"  Trovati {len(links)} link unici — avvio verifica...\n")

    results = check_all_links(links, args.timeout, args.workers)
    print_report(results, filepath)

    if args.export:
        export_csv(results, args.export)

    broken = sum(1 for r in results if r[1] != STATUS_OK)
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
