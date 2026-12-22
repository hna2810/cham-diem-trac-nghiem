"""Open the offline exam library on this PC with a stable IndexedDB origin."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser


def main():
    root = Path(__file__).resolve().parents[1] / "ios" / "Web"
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 8792), handler) as server:
        url = "http://127.0.0.1:8792/"
        print("Chấm Phiếu 1.2", url, "\nGiữ cửa sổ này mở khi chấm. Nhấn Ctrl+C để dừng.")
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
