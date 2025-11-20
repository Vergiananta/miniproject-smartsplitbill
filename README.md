### Evaluasi Model
- Akurasi: Donut CORD lokal membaca struktur item cukup baik pada nota yang jelas; variasi field sering muncul (mis. `menu/nm/cnt/unitprice/price` ), tetapi normalisasi di `core/normalize.py:33` menormalkan ke `name/qty/unit_price/total_price` .
- Ketahanan: Layout non‑standar dan teks kecil dapat menurunkan akurasi nama item dan angka; subtotal/tax/discount kadang tidak ditandai konsisten.
- Kecepatan: Cold start memuat model (download dan inisialisasi) cukup berat; setelah siap, inference CPU tipikal beberapa detik per gambar (tergantung resolusi). Waktu inference ditampilkan di UI (pengukuran via `app.py:96` ).
- Resource: Model base cukup besar; pada CPU, peak RAM saat generate bisa tinggi. Quantization belum diterapkan.
- Stabilitas: Lokal tidak bergantung jaringan; robust untuk demo; tidak ada rate limit.

#### Evaluasi Produk Web

- Fitur: Upload gambar, ekstraksi otomatis, editor item, input peserta, assign berbasis jumlah per item, validasi unassigned/exceeding, laporan per peserta dan validasi jumlah akhir sama dengan grand total.
- Alur UI: 3 langkah sesuai mockup (“Image 1 → Image 2 → Image 3”). Navigasi step diperbaiki ( st.rerun , `app.py:110, 132, 165` ).
- Data Handling: Normalisasi kuat terhadap variasi output model ( `core/normalize.py:33` ), konversi aman ke DataFrame ( `utils/formatting.py:12` ), pembagian biaya tambahan proporsional ( `core/split.py:10` ).
- Kegunaan: Tombol contoh assert/receipt1.jpg mempercepat pengujian ( `app.py:74` ). Format rupiah rapi ( `utils/formatting.py:3` ).
- Kualitas Kode: Modul dipisah rapi per fungsi ( services/ , core/ , utils/ ), `app.py` fokus ke orkestrasi UI.

#### Kelemahan

1. Model:
    - Variasi penamaan field menyebabkan parsing tambahan; tax/service/discount belum diekstrak sempurna untuk semua format.
    - Cold start lambat dan footprint memori besar di CPU; belum ada quantization atau caching gambar.
    - Tidak ada fallback otomatis jika hasil kosong/parsable rendah.
2. Web:
    - Belum ada penyimpanan sesi/riwayat atau ekspor (CSV/PDF).
    - UI belum dark theme/komponen kartu seperti mockup; masih utilitarian.
    - Belum ada pengaturan pembulatan (mis. pembulatan ke Rp 100/1.000), multi‑currency, atau diskon per item.
    - Error detail dari pipeline belum ditampilkan terstruktur di semua kasus (kini ada Debug JSON, `app.py:100` , tetapi bisa ditingkatkan).

#### Improvement

1. Model:
    - Tambah pre‑processing gambar (resize, denoise, contrast) sebelum inferensi untuk meningkatkan akurasi angka kecil.
    - Terapkan quantization (mis. transformers weight‑only) agar inference di CPU lebih ringan.
    - Fine‑tune ringan Donut pada contoh nota Indonesia untuk meningkatkan mapping `subtotal/tax/service/discount` .
    - Fallback heuristik: jika items kosong, gunakan prompt‑based VLM lokal/opsional API sebagai cadangan; log confidence.
2. Web:
    - Tambah ekspor laporan ke CSV/PDF dan simpan sesi ke file/SQLite.
    - Tambah fitur split item berdasarkan persen/berat (selain qty), dan opsi pembagian biaya tambahan fixed/proporsional per kategori.
    - Tambah pengaturan pembulatan dan penanganan pembulatan sisa agar total tetap konsisten.
    - Tambah uploader contoh multi‑nota dan halaman “Results” untuk membandingkan performa model.
    - Tambah test unit sederhana untuk normalize dan split agar regresi mudah dideteksi.
 
### Instalasi & Menjalankan

- Prasyarat: Python 3.11+ (disarankan), koneksi internet pertama kali untuk mengunduh model.
- Langkah instalasi di Windows:

```shell
python -m venv .venv
./.venv/Scripts/activate
pip install -r requirements.txt
streamlit run app.py
```

- Variabel lingkungan:
  - Donut lokal tidak membutuhkan kredensial API.
  - Opsional: `HUGGINGFACE_API_KEY` hanya dipakai jika Anda nanti menambahkan provider lain.
- Contoh cepat: di halaman pertama klik “Gunakan contoh nota (assert/receipt1.jpg)”, lalu lanjutkan Assign dan Report.

### Analisis Komparasi Model & Alasan Pemilihan

- Donut CORD (lokal, OCR‑free)
  - Akurasi: baik pada nota jelas; mengeluarkan struktur item yang dapat dinormalisasi.
  - Kecepatan: after warm‑up 2–6 detik per gambar di CPU, tergantung resolusi.
  - Kelebihan: bebas biaya, tidak bergantung jaringan, reproduktif; sesuai requirement AI lokal.
  - Kekurangan: cold start lambat, variasi field, belum selalu konsisten menandai tax/service/discount.

- OpenAI Vision (API)
  - Akurasi: sangat fleksibel pada layout beragam; mudah diarahkan dengan prompt untuk menghasilkan JSON.
  - Kecepatan: 3–8 detik tergantung beban; bergantung internet dan kuota.
  - Kelebihan: robustness tinggi terhadap variasi; cepat untuk prototyping dengan prompt.
  - Kekurangan: biaya API, latensi variabel, tidak memenuhi mode offline.

- Hugging Face Router Vision (API)
  - Catatan: ketersediaan model vision di router bergantung provider; sebagian memerlukan format khusus (URL publik, parameter tertentu). Potensi error 400/404.
  - Discarded untuk prototype ini demi kesederhanaan dan reliabilitas.

- Keputusan: menggunakan Donut lokal sebagai default.
  - Alasan utama: memenuhi requirement AI lokal, stabil untuk demo tanpa ketergantungan provider/endpoint, struktur output relatif konsisten dan dapat dinormalisasi (`core/normalize.py:33`).
  - Mitigasi kekurangan: normalisasi agresif, validasi di UI, serta rencana peningkatan dengan pre‑processing/quantization.