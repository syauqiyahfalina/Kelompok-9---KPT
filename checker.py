"""Inti KPT: tiga mode pengecekan URL (serial, thread pool, asyncio)."""
import asyncio, re, threading, time
from concurrent.futures import ThreadPoolExecutor
import aiohttp, requests

UA = {"User-Agent": "Mozilla/5.0 (TugasKPT)"}
POLA = [r'(?:product:price:amount|itemprop=["\']price["\'])[^>]*?content=["\']([\d.,]+)',
        r'"price"\s*:\s*"?([\d.]+)', r'Rp\s?([\d.]{4,})']

def cari_harga(html):
    for p in POLA:
        m = re.search(p, html)
        if m:
            return m.group(1)
    return "-"

def hasil(url, status, html, mulai, t0, worker, percobaan, error):
    selesai = time.perf_counter()
    return {"url": url, "status": status, "harga": cari_harga(html), "worker": worker,
            "mulai_s": round(mulai - t0, 3), "selesai_s": round(selesai - t0, 3),
            "durasi_s": round(selesai - mulai, 3), "percobaan": percobaan, "error": error}

def perlu_ulang(status):
    return status == 0 or status >= 500

def cek(url, timeout=10, retry=1, t0=0, worker=None):
    mulai = time.perf_counter()
    worker = worker or threading.current_thread().name
    for coba in range(1, retry + 2):
        try:
            r = requests.get(url, timeout=timeout, headers=UA)
            status, html, error = r.status_code, r.text, ""
        except Exception as e:  # satu URL gagal tidak menghentikan yang lain
            status, html, error = 0, "", type(e).__name__
        if not perlu_ulang(status) or coba > retry:
            break
        time.sleep(0.2 * 2 ** (coba - 1))  # exponential backoff
    return hasil(url, status, html, mulai, t0, worker, coba, error)

def serial(urls, n, timeout, retry, t0):
    return [cek(u, timeout, retry, t0, "serial") for u in urls]

def threads(urls, n, timeout, retry, t0):
    with ThreadPoolExecutor(max_workers=n, thread_name_prefix="thread") as ex:
        return list(ex.map(lambda u: cek(u, timeout, retry, t0), urls))

async def _async(urls, n, timeout, retry, t0):
    slot = asyncio.Queue()  # n slot = maksimal n request bersamaan
    for i in range(n):
        slot.put_nowait(f"coroutine-{i}")
    async with aiohttp.ClientSession(headers=UA, timeout=aiohttp.ClientTimeout(total=timeout)) as s:
        async def satu(u):
            nama = await slot.get()
            mulai = time.perf_counter()
            for coba in range(1, retry + 2):
                try:
                    async with s.get(u) as r:
                        status, html, error = r.status, await r.text(errors="ignore"), ""
                except Exception as e:
                    status, html, error = 0, "", type(e).__name__
                if not perlu_ulang(status) or coba > retry:
                    break
                await asyncio.sleep(0.2 * 2 ** (coba - 1))
            slot.put_nowait(nama)
            return hasil(u, status, html, mulai, t0, nama, coba, error)
        return await asyncio.gather(*(satu(u) for u in urls))

def pakai_asyncio(urls, n, timeout, retry, t0):
    return asyncio.run(_async(urls, n, timeout, retry, t0))

MODE = {"Serial": serial, "ThreadPoolExecutor": threads, "asyncio + aiohttp": pakai_asyncio}

def jalankan(mode, urls, n=10, timeout=10, retry=1):
    t0 = time.perf_counter()
    data = MODE[mode](urls, n, timeout, retry, t0)
    return data, time.perf_counter() - t0

def uji_counter(pakai_lock, thread=50, stok=10):
    """50 pembeli berebut 10 stok; tanpa Lock stok bisa minus."""
    data, lock = {"stok": stok}, threading.Lock()
    def beli():
        if data["stok"] > 0:
            time.sleep(0.001)  # jeda antara cek dan ubah
            data["stok"] -= 1
    def beli_aman():
        with lock:
            beli()
    with ThreadPoolExecutor(thread) as ex:
        for _ in range(thread):
            ex.submit(beli_aman if pakai_lock else beli)
    return data["stok"]
