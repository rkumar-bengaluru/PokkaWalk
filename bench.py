"""Voice bench: a page on your own computer to clone your own voice with Pokka (https://github.com/bgub/pokka).

    uv run bench.py            then open http://127.0.0.1:8797

Only clone a voice you have permission to use."""
import argparse
import io
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import soundfile as sf
from pokka import PokkaTTS

HERE = Path(__file__).parent
MODELS, VOICES, CLIPS, LOCK = {}, {}, {}, threading.Lock()
ARGS = None


def model(name):
    """Pokka ("pokka") or Pokka Mini ("mini"), loaded once. The first time, it is downloaded."""
    if name not in MODELS:
        MODELS[name] = PokkaTTS.from_pretrained("bgub/pokka", variant=name, backend=ARGS.backend)
    return MODELS[name]


def add_noise(sound, rate, level_db=-38):
    """A steady hum like a fan's, to hear what a noisy room does to a copy."""
    rng, n = np.random.default_rng(1), len(sound)
    f = np.fft.rfft(rng.standard_normal(n))
    hz = np.fft.rfftfreq(n, 1 / rate)
    f *= (hz > 80) / np.maximum(1, hz / 600)
    fan = np.fft.irfft(f, n)
    return (sound + fan / np.sqrt((fan ** 2).mean()) * 10 ** (level_db / 20)).astype("float32")


def pauses_db(sound, rate):
    """How loud the quiet parts are, in dB: lower is cleaner."""
    k = int(rate * .02)
    parts = sound[: len(sound) // k * k].reshape(-1, k)
    return round(float(np.percentile(20 * np.log10(np.sqrt((parts ** 2).mean(1)) + 1e-6), 8)))


def wav(sound, rate):
    out = io.BytesIO()
    sf.write(out, sound, rate, format="WAV")
    return out.getvalue()


class Page(BaseHTTPRequestHandler):
    def send(self, body, kind="application/json", code=200, extra=()):
        body = json.dumps(body).encode() if kind == "application/json" else body
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def ours(self):
        """Only this page may ask: a site open in another tab can't."""
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        return host.split(":")[0] in ("127.0.0.1", "localhost") and origin in (None, f"http://{host}")

    def do_GET(self):
        if not self.ours():
            return self.send({"error": "not this page"}, code=403)
        if urlparse(self.path).path == "/":
            return self.send((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        self.send({"error": "no such page"}, code=404)

    def do_POST(self):
        if not self.ours():
            return self.send({"error": "not this page"}, code=403)
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        size = int(self.headers.get("Content-Length", 0))
        if size > 50_000_000:
            return self.send({"error": "the recording is over 50 MB"}, code=413)
        body = self.rfile.read(size)
        try:
            with LOCK:
                if url.path == "/recording":
                    return self.recording(body, q)
                if url.path == "/speak":
                    return self.speak(json.loads(body))
            self.send({"error": "no such page"}, code=404)
        except Exception as e:
            self.send({"error": str(e)}, code=400)

    def recording(self, body, q):
        sound, rate = sf.read(io.BytesIO(body), dtype="float32", always_2d=True)
        sound = sound.mean(1)
        if q.get("noise") == "1":
            sound = add_noise(sound, rate)
        key = f"voice{len(CLIPS) + 1}"
        CLIPS[key] = (sound, rate)
        self.send(wav(sound, rate), "audio/wav", extra=[("X-Voice", key), ("X-Pauses", str(pauses_db(sound, rate)))])

    def speak(self, ask):
        tts, key = model(ask["model"]), (ask["voice"], ask["model"])
        if key not in VOICES:
            sound, rate = CLIPS[ask["voice"]]
            path = HERE / "out" / f"{ask['voice']}.wav"
            path.parent.mkdir(exist_ok=True)
            sf.write(path, sound, rate)
            VOICES[key] = tts.encode_voice(str(path))  # Pokka uses the first five seconds
            path.unlink()
        began = time.perf_counter()
        sound, _ = tts.generate(ask["text"], lang=ask["lang"], voice=VOICES[key])
        took, sound = time.perf_counter() - began, np.asarray(sound)
        self.send(wav(sound, tts.SAMPLE_RATE), "audio/wav",
                  extra=[("X-Took", f"{took:.1f}"), ("X-Pauses", str(pauses_db(sound, tts.SAMPLE_RATE)))])

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=8797)
    p.add_argument("--backend", default="auto", choices=["auto", "cpu", "wgpu", "metal"])
    ARGS = p.parse_args()
    print(f"Voice bench: http://127.0.0.1:{ARGS.port}  (Ctrl+C stops it)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", ARGS.port), Page).serve_forever()
