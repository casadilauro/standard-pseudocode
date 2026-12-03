from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

import irl
from spe import ParseError, RELATIVE_PATH, SOURCE_LIMIT, parse, project_path, read_source


SOURCE_EXTENSIONS = (".spe", ".irl")


def list_irl_folder(root: Path, relative: str) -> dict:
    if relative and not re.fullmatch(RELATIVE_PATH, relative):
        raise ValueError("Expected a relative folder path.")
    folder = (root / relative).resolve()
    if not folder.is_relative_to(root) or any(p.startswith(".") for p in folder.relative_to(root).parts):
        raise PermissionError("Expected a project folder.")
    folders, files = [], []
    for entry in sorted(folder.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        if entry.name.startswith(".") or not re.fullmatch(RELATIVE_PATH, entry.name):
            continue
        if entry.is_dir() and not entry.is_symlink():
            folders.append(entry.name)
        elif entry.suffix == ".irl":
            try:
                source = project_path(root, str(entry.relative_to(root)), (".irl",))
                if source.is_file():
                    files.append(entry.name)
            except (OSError, RuntimeError):
                continue
    return {"folders": folders, "files": files}


class Editor(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=Path(__file__).with_name("viewer"), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path not in ("/source", "/files"):
            return super().do_GET()
        query = parse_qs(url.query)
        try:
            if url.path == "/files":
                listing = list_irl_folder(Path.cwd(), query.get("dir", [""])[0])
                body = json.dumps(listing).encode()
                content_type = "application/json"
            else:
                filename = query.get("file", [""])[0]
                body = read_source(project_path(Path.cwd(), filename, SOURCE_EXTENSIONS))
                content_type = "text/plain; charset=utf-8"
        except ValueError as error:
            self.send_error(400, str(error))
            return
        except (FileNotFoundError, NotADirectoryError):
            self.send_error(404)
            return
        except OverflowError:
            self.send_error(413)
            return
        except (OSError, RuntimeError):
            self.send_error(403)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/parse":
            self.send_error(404)
            return
        try:
            size = int(self.headers["Content-Length"])
            if size < 0:
                raise ValueError
        except (TypeError, ValueError):
            self.send_error(400, "Expected a content length")
            return
        if size > SOURCE_LIMIT:
            self.send_error(413)
            return
        directory = Path.cwd()
        filename = parse_qs(url.query, keep_blank_values=True).get("file", [None])[0]
        if filename is not None:
            try:
                directory = project_path(directory, filename, SOURCE_EXTENSIONS).parent
            except ValueError as error:
                self.send_error(400, str(error))
                return
            except (OSError, RuntimeError):
                self.send_error(403)
                return
        try:
            source = self.rfile.read(size).decode("utf-8")
            if filename and filename.endswith(".irl"):
                payload = irl.parse(source, base_dir=directory, module_name=Path(filename).stem)
            else:
                payload = parse(source, base_dir=directory)
            status = 200
        except UnicodeDecodeError:
            self.send_error(400, "Expected UTF-8 source")
            return
        except ParseError as error:
            status = 422
            payload = dict(message=str(error), line=error.line, column=error.column)
        body = json.dumps(payload, default=lambda node: {"type": type(node).__name__, **vars(node)}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8000), Editor) as server:
        print("SPE Studio is running at http://127.0.0.1:8000", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
