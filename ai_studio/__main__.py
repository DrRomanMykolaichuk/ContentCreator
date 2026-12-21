import argparse
import threading
import webbrowser

import uvicorn

from .server import PORT, create_app


def main():
    parser = argparse.ArgumentParser(description="ContentCreator AI Studio")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    app = create_app()
    if not args.no_browser:
        threading.Timer(
            1.2, webbrowser.open, args=(f"http://127.0.0.1:{PORT}/",)
        ).start()
    uvicorn.run(app, host="127.0.0.1", port=PORT, access_log=False)


if __name__ == "__main__":
    main()
