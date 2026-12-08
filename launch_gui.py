"""Launch the actual Stage 9 server using locally generated Stage 2 data."""
import sys, webbrowser
from pathlib import Path
root = Path(__file__).resolve().parent
stage = root / "SPS_Tahap_09"
sys.path.insert(0, str(stage))
from server import make_server
data = root / "SPS_Tahap_02" / "output"
if not (data / "manifest.csv").is_file():
    raise SystemExit("Missing Stage 2 manifest.csv: regenerate Stage 2 or copy your authorized local output. See README.md.")
try:
    server = make_server(data, 8765)
except OSError as exc:
    raise SystemExit(f"Cannot start localhost:8765: {exc}. Close any existing server.")
url = "http://127.0.0.1:8765"
print(f"E-Nose Signal Processing Lab | {url}", flush=True)
print("Keep this window open. Ctrl+C to stop.", flush=True)
webbrowser.open(url)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    server.server_close()
