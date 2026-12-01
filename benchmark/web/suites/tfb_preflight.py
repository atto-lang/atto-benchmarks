#!/usr/bin/env python3
"""Bounded loopback-only HTTP response preflight; never a performance score."""
import argparse
import http.client
import json
import unittest
from email.utils import parsedate_to_datetime

LIMIT = 65536

def require(condition, message):
    if not condition:
        raise ValueError(message)

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def reject_constant(value):
    raise ValueError("nonfinite JSON: " + value)

def decode(body):
    return json.loads(body.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)

def world(value):
    require(isinstance(value, dict) and set(value) == {"id", "randomNumber"},
            "invalid World shape")
    for number in value.values():
        require(type(number) is int and 1 <= number <= 10000, "invalid World field")

def check(path, status, headers, body, count=None):
    require(status == 200, "non-200 response")
    require(0 < len(body) <= LIMIT, "invalid body size")
    require(bool(headers.get("server")), "missing Server")
    require(bool(headers.get("date")), "missing Date")
    require(parsedate_to_datetime(headers["date"]).tzinfo is not None, "invalid Date")
    require(headers.get("content-encoding", "identity").lower() == "identity",
            "compressed response")
    require(not (headers.get("content-length") and headers.get("transfer-encoding")),
            "ambiguous framing")
    if "content-length" in headers:
        require(headers["content-length"].isdigit() and
                int(headers["content-length"]) == len(body), "bad length")
    else:
        require(headers.get("transfer-encoding", "").lower() == "chunked",
                "missing framing")
    media = headers.get("content-type", "").split(";")[0].strip().lower()
    if path == "/plaintext":
        require(media == "text/plain" and body == b"Hello, World!", "bad plaintext")
        return
    require(media == "application/json", "bad JSON media type")
    value = decode(body)
    if path == "/json":
        require(value == {"message": "Hello, World!"}, "bad JSON response")
    elif path == "/db":
        world(value)
    elif path.startswith("/queries"):
        require(type(count) is int and isinstance(value, list) and
                len(value) == count, "wrong query count")
        for item in value:
            world(item)
    else:
        raise ValueError("unsupported path")

def probe(port, database):
    cases = [("/plaintext", None), ("/json", None)] * 8
    if database:
        cases.extend([("/db", None), ("/queries", 1),
                      ("/queries?queries=invalid", 1), ("/queries?queries=0", 1),
                      ("/queries?queries=1", 1), ("/queries?queries=20", 20),
                      ("/queries?queries=501", 500)])
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    started = False
    original_socket = None
    try:
        for path, count in cases:
            if conn.sock is None and path == cases[0][0] and not started:
                conn.connect()
                original_socket = conn.sock
                started = True
            require(conn.sock is original_socket, "connection was not reused")
            conn.request("GET", path, headers={"Accept-Encoding": "identity"})
            response = conn.getresponse()
            headers = {}
            for name, value in response.getheaders():
                name = name.lower()
                if name in {"content-length", "transfer-encoding", "content-type",
                            "content-encoding", "server", "date"}:
                    require(name not in headers, "duplicate response header")
                headers[name] = value
            body = response.read(LIMIT + 1)
            check(path, response.status, headers, body, count)
            require(conn.sock is original_socket and not response.will_close,
                    "server closed persistent HTTP connection")
    finally:
        conn.close()
    print(f"PASS {len(cases)} HTTP response checks; not upstream admission")

class Controls(unittest.TestCase):
    def response(self, path, body, count=None, status=200, **overrides):
        headers = {"server": "test", "date": "Tue, 01 Dec 2026 12:00:00 GMT",
                   "content-type": "text/plain" if path == "/plaintext" else "application/json",
                   "content-length": str(len(body))}
        headers.update(overrides)
        check(path, status, headers, body, count)

    def test_valid(self):
        self.response("/plaintext", b"Hello, World!")
        self.response("/json", b'{"message":"Hello, World!"}')
        self.response("/db", b'{"id":1,"randomNumber":10000}')
        for n in (1, 20, 500):
            self.response("/queries", json.dumps([{"id": 1, "randomNumber": 2}]*n).encode(), n)

    def test_invalid(self):
        cases = [
            ("/plaintext", b"wrong", None, 200, {}),
            ("/json", b'{"message":"Hello, World!"}', None, 500, {}),
            ("/json", b'{"message":"Hello, World!","message":"Hello, World!"}', None, 200, {}),
            ("/json", b'{"message":"Hello, World!","extra":1}', None, 200, {}),
            ("/db", b'{"id":true,"randomNumber":2}', None, 200, {}),
            ("/db", b'{"id":0,"randomNumber":2}', None, 200, {}),
            ("/db", b'{"id":1,"randomNumber":10001}', None, 200, {}),
            ("/db", b'{"id":1,"randomNumber":NaN}', None, 200, {}),
            ("/queries", b'[]', 1, 200, {}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"content-length": "1"}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"content-encoding": "gzip"}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"server": ""}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"date": ""}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"transfer-encoding": "chunked"}),
            ("/json", b'{"message":"Hello, World!"}', None, 200, {"content-type": "text/plain"}),
        ]
        for path, body, count, status, overrides in cases:
            with self.subTest(path=path, body=body, overrides=overrides):
                with self.assertRaises(ValueError):
                    self.response(path, body, count, status, **overrides)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--database", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        unittest.main(argv=["tfb_preflight"], verbosity=2)
    else:
        require(1 <= args.port <= 65535, "invalid port")
        probe(args.port, args.database)
