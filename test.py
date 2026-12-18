"""Convert one generated chart with a finished build, to see that it starts and works. Standard library only.

    python test.py out models [--device none]

out holds llama-server; models holds the two files from huggingface.co/AEmotionStudio/Unlimited-SVG-GGUF.
"""

import argparse
import base64
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from xml.etree import ElementTree

SIZE, PORT = 2048, 18100
GRAY, WHITE = (127, 127, 127), (255, 255, 255)
BARS = [((46, 110, 220), 300, 900), ((220, 70, 60), 800, 600), ((40, 160, 90), 1300, 1100)]     # colour, x, height


def picture():
    """A wide white sheet with three bars, centred on gray as the model expects, as PNG bytes."""
    rows = []
    for y in range(SIZE):
        if not 300 <= y < 1748:
            rows.append(b"\0" + bytes(GRAY) * SIZE)
            continue
        row = bytearray(bytes(WHITE) * SIZE)
        for colour, x, height in BARS:
            if 1600 - height <= y < 1600:
                row[x * 3:(x + 350) * 3] = bytes(colour) * 350
        rows.append(b"\0" + bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def get(path, data=None, timeout=3):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("build", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("--device", help="none for the processor only (default: what llama.cpp picks)")
    args = parser.parse_args()

    server = (args.build / ("llama-server.exe" if os.name == "nt" else "llama-server")).resolve()
    print(subprocess.run([server, "--list-devices"], capture_output=True, text=True, check=True).stdout)
    command = [server, "-m", args.models / "Unlimited-SVG-Q8_0.gguf",
               "--mmproj", args.models / "mmproj-Unlimited-SVG-BF16.gguf", "-c", "8192", "-np", "1", "-fa", "on",
               "-ctk", "q8_0", "-ctv", "q8_0", "--jinja", "--no-ui", "--offline", "--cache-ram", "0",
               "--host", "127.0.0.1", "--port", str(PORT)]
    if args.device == "none":
        command += ["--device", "none", "--no-mmproj-offload"]
    elif args.device:
        command += ["--device", args.device, "-ngl", "99"]
    process = subprocess.Popen([str(part) for part in command])
    try:
        for _ in range(600):
            if process.poll() is not None:
                sys.exit(f"llama-server stopped with code {process.returncode}")
            try:
                get("/health")
                break
            except (urllib.error.URLError, OSError):
                time.sleep(0.5)
        image = "data:image/png;base64," + base64.b64encode(picture()).decode()
        body = {"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": image}},
                                                          {"type": "text", "text": " SVG:"}]}],
                "temperature": 0, "top_k": 0, "top_p": 1, "min_p": 0, "max_tokens": 1500}
        start = time.monotonic()
        answer = get("/v1/chat/completions", json.dumps(body).encode(), timeout=1500)
        text = answer["choices"][0]["message"]["content"]
        print(text)
        print(f"{time.monotonic() - start:.0f} s, {answer['usage']}")
    finally:
        process.terminate()
        process.wait(30)

    assert answer["usage"]["prompt_tokens"] == 1060, "the reference has 1 + 1057 + 2 tokens"
    svg = re.search(r"<svg\b.*</svg>", text, re.S)
    assert svg, "no complete SVG"
    shapes = [item for item in ElementTree.fromstring(svg.group()).iter() if item.tag.split("}")[-1] in ("rect", "path")]
    assert len(shapes) >= 3, "fewer shapes than bars"
    print("OK")


if __name__ == "__main__":
    main()
