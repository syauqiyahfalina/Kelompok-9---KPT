import csv, os, threading
from datetime import datetime
import pandas as pd
import streamlit as st
from checker import MODE, jalankan, uji_counter

FILE = "riwayat.csv"

@st.cache_resource
def kunci():  # satu Lock dipakai bersama semua sesi (anti race condition)
    return threading.Lock()

def simpan(baris):
    with kunci():
        baru = not os.path.exists(FILE)
        with open(FILE, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=baris[0].keys())
            if baru:
                w.writeheader()
            w.writerows(baris)

st.set_page_config(page_title="Cek Harga & Status Link", layout="wide")
st.title("Cek Harga & Status Banyak Link")
st.caption("Perbandingan Serial vs Paralel (I/O-bound concurrency)")

DEMO = os.getenv("DEMO_URL", "http://127.0.0.1:8000")
contoh = "\n".join([f"{DEMO}/produk/{i}" for i in range(1, 19)] + [f"{DEMO}/flaky/19", f"{DEMO}/salah"])
teks = st.text_area("Daftar URL (satu per baris)", contoh, height=200)
mode = st.multiselect("Mode yang diuji", list(MODE), default=list(MODE))
n = st.slider("Jumlah worker", 1, 50, 10)
timeout = st.number_input("Timeout per URL (detik)", 1, 60, 10)
retry = st.number_input("Retry jika timeout / error 5xx", 0, 3, 1)

if st.button("Cek Sekarang", type="primary"):
    urls = [u.strip() for u in teks.splitlines() if u.strip().startswith(("http://", "https://"))]
    if not urls or not mode:
        st.warning("Isi minimal satu URL (http/https) dan pilih satu mode.")
        st.stop()
    ringkas, detail = [], {}
    for m in mode:
        with st.spinner(f"Menjalankan {m}..."):
            detail[m], total = jalankan(m, urls, n, timeout, retry)
        ringkas.append({"mode": m, "waktu_s": round(total, 3),
                        "berhasil": sum(200 <= r["status"] < 400 for r in detail[m]),
                        "jumlah_url": len(urls), "worker": 1 if m == "Serial" else n})
    df = pd.DataFrame(ringkas)
    if "Serial" in mode:
        t1 = df.loc[df["mode"] == "Serial", "waktu_s"].iloc[0]
        df["speedup"] = (t1 / df["waktu_s"]).round(2)
        df["efisiensi_%"] = (df["speedup"] / df["worker"] * 100).round(1)
    st.subheader("Perbandingan waktu eksekusi")
    st.dataframe(df, hide_index=True)
    st.bar_chart(df.set_index("mode")["waktu_s"])
    for m, data in detail.items():
        with st.expander(f"Hasil {m}", expanded=True):
            tabel = pd.DataFrame(data)
            puncak = max(sum(a["mulai_s"] <= b["mulai_s"] < a["selesai_s"] for a in data) for b in data)
            a, b, c = st.columns(3)
            a.metric("Worker terpakai", tabel["worker"].nunique())
            b.metric("Puncak request bersamaan", puncak)
            c.metric("URL yang di-retry", int((tabel["percobaan"] > 1).sum()))
            st.caption("Timeline worker: batang yang bertumpuk secara waktu berjalan bersamaan")
            st.vega_lite_chart(tabel, {"mark": "bar", "encoding": {
                "y": {"field": "worker", "type": "nominal", "sort": None},
                "x": {"field": "mulai_s", "type": "quantitative", "title": "detik"},
                "x2": {"field": "selesai_s"},
                "tooltip": [{"field": "url"}, {"field": "durasi_s"}]}})
            st.dataframe(tabel, hide_index=True)
    waktu = datetime.now().isoformat(timespec="seconds")
    simpan([{"waktu": waktu, **r} for r in ringkas])

st.subheader("Uji anti race condition: 50 thread berebut 10 stok")
if st.button("Jalankan uji"):
    a, b = st.columns(2)
    a.metric("Sisa stok TANPA Lock", uji_counter(False))
    b.metric("Sisa stok DENGAN Lock", uji_counter(True))

if os.path.exists(FILE):
    st.subheader("Riwayat")
    with kunci():
        riwayat = pd.read_csv(FILE)
    st.dataframe(riwayat, hide_index=True)
    st.download_button("Unduh CSV", riwayat.to_csv(index=False), "riwayat.csv")
