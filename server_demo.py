"""Situs toko tiruan lokal: tiap halaman sengaja lambat 0,5 detik."""
import os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

hit = {}

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.5)
        nomor = self.path.rsplit("/", 1)[-1]
        ok = nomor.isdigit()
        kode = 200 if ok else 404
        if "/flaky/" in self.path:  # gagal pada permintaan ganjil, sukses saat diulang
            hit[self.path] = hit.get(self.path, 0) + 1
            if hit[self.path] % 2:
                kode, ok = 503, False
        self.send_response(kode)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if ok:
            self.wfile.write(f"<h1>Produk {nomor}</h1><p>Rp {10000 + int(nomor) * 1500:,}</p>".replace(",", ".").encode())

class Server(ThreadingHTTPServer):
    request_queue_size = 128

print("Server demo di http://127.0.0.1:8000")
Server((os.getenv("HOST", "127.0.0.1"), 8000), H).serve_forever()
