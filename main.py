from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import irl
from spe import ParseError, SOURCE_LIMIT, parse, project_path, read_source


SOURCE_EXTENSIONS = (".spe", ".irl")


class Editor(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=Path(__file__).with_name("viewer"), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/source":
            return super().do_GET()
        filename = parse_qs(url.query).get("file", [""])[0]
        try:
            body = read_source(project_path(Path.cwd(), filename, SOURCE_EXTENSIONS))
        except ValueError as error:
            self.send_error(400, str(error))
            return
        except FileNotFoundError:
            self.send_error(404)
            return
        except OverflowError:
            self.send_error(413)
            return
        except (OSError, RuntimeError):
            self.send_error(403)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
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
