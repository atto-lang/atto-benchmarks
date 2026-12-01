#!/usr/bin/env python3
"""Compare two local service responses; does not certify cache or telemetry."""
import argparse
import http.client
import unittest

LIMIT = 65536
PATH = "/hello/reactive"

def fetch(port):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request("GET", PATH, headers={"Accept-Encoding": "identity"})
        response = connection.getresponse()
        return (response.status, response.getheader("Content-Type", ""),
                response.getheader("Content-Encoding", "identity"),
                response.read(LIMIT + 1))
    finally:
        connection.close()

def validate(response):
    status, media, encoding, body = response
    if status != 200 or not media.strip() or encoding.lower() != "identity":
        raise ValueError("unexpected response status, media or encoding")
    if not 0 < len(body) <= LIMIT:
        raise ValueError("invalid response size")
    return media.split(";")[0].strip().lower(), body

def compare(reference, candidate):
    if validate(reference) != validate(candidate):
        raise ValueError("response does not match reference")

class Controls(unittest.TestCase):
    def test_match(self):
        compare((200, "text/plain", "identity", b"value-1"),
                (200, "text/plain; charset=UTF-8", "identity", b"value-1"))

    def test_reject(self):
        reference = (200, "text/plain", "identity", b"value-1")
        for candidate in [(500, "text/plain", "identity", b"value-1"),
                          (200, "application/json", "identity", b"value-1"),
                          (200, "text/plain", "gzip", b"value-1"),
                          (200, "text/plain", "identity", b"value-2"),
                          (200, "", "identity", b"value-1"),
                          (200, "text/plain", "identity", b""),
                          (200, "text/plain", "identity", b"x"*(LIMIT+1))]:
            with self.subTest(status=candidate[0], length=len(candidate[3])):
                with self.assertRaises(ValueError):
                    compare(reference, candidate)
        with self.assertRaises(ValueError):
            compare((500, "text/plain", "identity", b"error"),
                    (500, "text/plain", "identity", b"error"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--reference-port", type=int)
    parser.add_argument("--candidate-port", type=int)
    args = parser.parse_args()
    if args.self_test:
        unittest.main(argv=["observability_preflight"], verbosity=2)
    else:
        ports = (args.reference_port, args.candidate_port)
        if any(p is None or not 1 <= p <= 65535 for p in ports) or ports[0] == ports[1]:
            parser.error("two distinct local ports are required")
        for _ in range(8):
            compare(fetch(ports[0]), fetch(ports[1]))
        print("PASS 8 local response pairs; cache/telemetry parity NOT established")
