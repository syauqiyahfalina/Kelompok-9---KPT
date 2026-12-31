# Cek Harga & Status Banyak Link
1. `pip install -r requirements.txt`
2. Terminal 1: `python server_demo.py`
3. Terminal 2: `streamlit run app.py`, buka http://localhost:8501

Uji kegagalan: tambahkan URL `http://127.0.0.1:8000/salah` (404) atau `http://127.0.0.1:9999/` (koneksi ditolak).

## Alternatif: Docker Compose (2 container)
`docker compose up --build`, buka http://localhost:8501. Cek dengan `docker compose ps`.
Uji kegagalan: `docker compose stop demo`, klik Cek Sekarang (semua URL error, web tetap hidup), lalu `docker compose start demo`.

## Bekal tanya jawab
- Mengapa thread/asyncio, bukan ProcessPool? Beban I/O-bound: waktu habis menunggu jaringan, GIL dilepas saat menunggu. Proses baru hanya menambah overhead.
- Beda keduanya: thread dijadwalkan OS; coroutine bergantian di satu thread setiap kali `await`.
- Baris anti race: `with lock:` di `uji_counter` (checker.py) dan `with kunci():` di `simpan` (app.py).
- Tanpa lock: banyak thread lolos cek `stok > 0` sebelum ada yang mengurangi, sehingga stok minus.
- Batas Lock ini: hanya berlaku dalam satu proses, bukan antar-container.
