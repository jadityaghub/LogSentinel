"""
scripts/download_loghub.py
──────────────────────────
One-time exploration script.

Downloads the Apache and HDFS 2 000-line sample log files from the Loghub
GitHub repository into ./data/raw/, then prints basic stats (size, line count,
first-5-line preview) for each file.

Run:
    python scripts/download_loghub.py

Re-running is safe — existing files are skipped.
"""

import os
import ssl
import urllib.request
from pathlib import Path

# For this local exploration script we skip SSL verification because macOS
# ships without root CA bundles for the venv's Python.  This is intentional:
# the script is a one-time dev tool, not production code.
_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE

# ---------------------------------------------------------------------------
# Dataset definitions
# ---------------------------------------------------------------------------
# Using the raw GitHub URLs for the 2 k-line sample files so we can pull
# individual files without unpacking a multi-MB archive.
DATASETS = [
    {
        "name": "Apache",
        "filename": "Apache_2k.log",
        "url": (
            "https://raw.githubusercontent.com/logpai/loghub/master/"
            "Apache/Apache_2k.log"
        ),
    },
    {
        "name": "HDFS",
        "filename": "HDFS_2k.log",
        "url": (
            "https://raw.githubusercontent.com/logpai/loghub/master/"
            "HDFS/HDFS_2k.log"
        ),
    },
]

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
PREVIEW_LINES = 5


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def human_size(num_bytes: int) -> str:
    """Return a human-readable byte count."""
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def download_file(url: str, dest: Path) -> None:
    """Stream-download *url* to *dest*, printing a simple progress indicator."""
    print(f"  Downloading → {dest.name} ...", end="", flush=True)
    with urllib.request.urlopen(url, context=_SSL_CTX) as response, open(dest, "wb") as fh:
        chunk_size = 64 * 1024  # 64 KB
        downloaded = 0
        while chunk := response.read(chunk_size):
            fh.write(chunk)
            downloaded += len(chunk)
    print(f" done ({human_size(downloaded)})")


def print_stats(path: Path) -> None:
    """Print file size, line count, and first *PREVIEW_LINES* lines."""
    size = path.stat().st_size
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    line_count = len(lines)
    preview = lines[:PREVIEW_LINES]

    print(f"\n{'─' * 60}")
    print(f"  File      : {path.name}")
    print(f"  Path      : {path}")
    print(f"  Size      : {human_size(size)}")
    print(f"  Lines     : {line_count:,}")
    print(f"  Preview   : (first {PREVIEW_LINES} lines)")
    for i, line in enumerate(preview, start=1):
        # Truncate very long lines for readability
        display = line[:120] + "…" if len(line) > 120 else line
        print(f"    [{i:02d}] {display}")
    print(f"{'─' * 60}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"\nLoghub sample downloader")
    print(f"Output directory: {RAW_DIR.resolve()}\n")

    for ds in DATASETS:
        dest = RAW_DIR / ds["filename"]
        print(f"[{ds['name']}]")

        if dest.exists():
            print(f"  ✓ Already exists — skipping download.")
        else:
            try:
                download_file(ds["url"], dest)
            except Exception as exc:  # noqa: BLE001
                print(f"\n  ✗ Download failed: {exc}")
                continue

        print_stats(dest)

    print("\nAll done. Open the previews above and compare:\n"
          "  • Apache: timestamp format, field order, severity markers\n"
          "  • HDFS:   timestamp format, field order, severity markers\n"
          "These structural differences drive the schema design in Step 3.\n")


if __name__ == "__main__":
    main()
