# Angkringan Senja — Dashboard Analitik Operasional

Proyek akhir mata kuliah Visualisasi Data: dashboard interaktif tujuh halaman untuk Angkringan Senja
(tiga cabang fiktif di Kota Padang) dengan data sintetis 1–30 Oktober 2026 (seed 42).

## Ringkasan Hasil

| KPI | Nilai | Target |
|---|---|---|
| Revenue (968 pesanan selesai) | Rp 22.151.400 | — |
| Nilai pesanan rata-rata | Rp 22.884 | — |
| Margin kotor | 59,2% | ≥ 55% |
| Rata-rata persiapan | 16,5 menit | ≤ 15 menit |
| Pesanan tepat waktu | 80,4% (190 terlambat) | ≥ 90% |
| Okupansi meja | 52,9% | 60–85% |
| Rating pelanggan | 4,08/5 (369 ulasan) | ≥ 4,0 |
| Nilai stok berisiko | Rp 326.175 (4,5%) | < 4% |

Semua angka berasal dari satu sumber: `src/metrics.py`, direkam ke `reports/facts.json`, dan dipakai
ulang oleh dashboard Streamlit, dashboard HTML, notebook, serta laporan DOCX.

## Struktur Proyek

```
angkringan-senja/
├── app/main.py                  # Dashboard Streamlit 7 halaman
├── src/
│   ├── load.py                  # Pemuatan + pembersihan CSV
│   ├── metrics.py               # Satu sumber KPI, agregasi, insight, jawaban PB
│   ├── charts.py                # Grafik Plotly + token warna BRAND
│   ├── make_charts.py           # PNG laporan + facts.json
│   └── make_html.py             # Dashboard HTML mandiri (Plotly inline)
├── data/raw/                    # 9 CSV mentah + README + kamus data
├── data/clean/                  # 9 CSV bersih
├── notebooks/Angkringan_Senja_Analisis_Visualisasi.ipynb
├── assets/                      # Logo SVG/PNG
├── reports/charts/              # 21 PNG
├── reports/screenshots/         # 8 tangkapan layar dashboard HTML
├── reports/facts.json
├── dashboard-angkringan-senja.html
├── laporan-akhir-visualisasi-data-angkringan-senja.docx
├── requirements.txt
└── README.md
```

## Menjalankan

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Dashboard Streamlit
streamlit run app/main.py          # http://localhost:8501

# Dashboard HTML mandiri (tanpa server)
open dashboard-angkringan-senja.html

# Membuat ulang grafik + fakta
python -m src.make_charts

# Membuat ulang dashboard HTML
python -m src.make_html
```

Notebook: buka `notebooks/Angkringan_Senja_Analisis_Visualisasi.ipynb` di Jupyter atau unggah ke
Google Colab, lalu unggah sembilan CSV dari `data/raw/` saat diminta.

## Halaman Dashboard

Overview · Orders · Tables · Kitchen · Inventory · Sales · Profit & Customer. Tata letak HTML memakai sidebar
navigasi, topbar dengan tombol Atur ulang dan Cetak/PDF, filter tanggal/cabang/kanal, delapan kartu KPI, dan rel
insight. Panel insight memakai 11 aturan bisnis (10 pesan terpicu pada data penuh).

## Visualisasi (V-01 s.d. V-12)

2 kualitatif (word cloud, diagram alur), 9 kuantitatif (tren, bar, donut, histogram, box plot,
heatmap, scatter), 1 geografis (peta cabang). Daftar lengkap ada di Bab VI laporan.

## Catatan Laporan

- Buka DOCX di Microsoft Word; daftar isi/gambar/tabel diperbarui otomatis (F9 atau saat membuka).
- Dataset sintetis, tidak ada data pribadi nyata.
- Validasi KPI: selisih Rp 0 terhadap hitungan manual; dashboard HTML diuji di Chromium
  (279 ms, tanpa error konsol); Streamlit diuji dengan AppTest (0 exception).