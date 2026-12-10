# Desain Scaffold Project — Skincare Graph

- **Tanggal:** 2026-12-10
- **Status:** Disetujui pengguna
- **Konteks:** Proyek mata kuliah Graf Sains Data (S1 Sains Data, FMIPA UNESA) dengan dataset AI Skincare Personalization.

## Tujuan

Menyediakan environment analisis graf yang reproducible dan siap dikembangkan kelompok:

- Satu perintah untuk menjalankan Neo4j dan JupyterLab.
- Konfigurasi rahasia terpisah dari kode.
- Dataset mentah tidak masuk ke Git.
- Struktur Python yang dapat dipakai ulang oleh notebook dan script.
- Riwayat Git dimulai dari commit awal yang bersih.

## Non-tujuan

- Belum membangun pipeline import dataset.
- Belum membuat model link prediction/node classification.
- Belum menyiapkan API atau aplikasi web.
- Belum mengatur deployment produksi.

## Keputusan desain

| Keputusan | Pilihan | Alasan |
|---|---|---|
| Arsitektur | Satu `docker-compose.yml` berisi Neo4j + JupyterLab | Environment konsisten, sekali jalan, satu network |
| Database | Neo4j 5.26 Community + APOC + GDS | Sesuai kebutuhan Graph Data Science dan tersedia gratis |
| Bahasa | Python 3.12 di container | Stabil untuk pandas, scikit-learn, dan driver Neo4j |
| Alur kerja | JupyterLab untuk eksplorasi + modul `src/` untuk kode reusable | Fleksibel saat eksplorasi, tetap rapi saat kode dipakai ulang |
| Data | `data/raw/` dan `data/processed/` di-ignore Git | Dataset besar/berlisensi tidak cocok masuk repositori |
| Git | `main` sebagai branch utama, commit awal scaffold | Riwayat bersih dan mudah dilanjutkan |

## Arsitektur

```text
Host (127.0.0.1)
├── :8888  JupyterLab ── /workspace (mount project)
│              │
│              │ bolt://neo4j:7687 (network internal Compose)
│              ▼
└── :7474  Neo4j Browser ── Neo4j 5.26 + APOC + GDS
               ├── volume neo4j_data
               ├── volume neo4j_logs
               ├── volume neo4j_plugins
               └── /import ← ./data (read/write)
```

## Komponen

### Neo4j

- Image `neo4j:5.26-community`.
- Plugin `apoc` dan `graph-data-science` dipasang otomatis lewat `NEO4J_PLUGINS`.
- Procedur `apoc.*` dan `gds.*` diizinkan.
- Heap 256 MB–1 GB, page cache 256 MB (dapat disesuaikan lewat `.env`).
- Healthcheck memakai `cypher-shell` dan kredensial dari `NEO4J_AUTH`.
- Port host: `7474` dan `7687`, hanya `127.0.0.1`.
- Folder `data/` di-mount ke `/import` agar `LOAD CSV` dapat membaca dataset.

### JupyterLab

- Image dibangun dari `python:3.12-slim` + `requirements.txt`.
- Berjalan sebagai root container secara default agar kompatibel dengan Docker rootless; `JUPYTER_UID`/`JUPYTER_GID` dapat diubah untuk Docker rootful.
- `HOME` dan direktori runtime diarahkan ke `/tmp`.
- Project di-mount ke `/workspace`; `PYTHONPATH=/workspace/src`.
- Menunggu Neo4j sehat sebelum start (`depends_on.condition: service_healthy`).
- Token diambil dari `JUPYTER_TOKEN`.

### Kode Python

- `config.py` — membaca `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`.
- `db.py` — factory driver, context manager session, dan verifikasi koneksi.
- `paths.py` — path absolut ke folder data dan `interactions.csv`.
- `scripts/check_connection.py` — smoke test koneksi + versi Neo4j/GDS.
- `tests/test_config.py` — unit test konfigurasi tanpa membutuhkan server.

### Notebook

`notebooks/01_setup_check.ipynb` memverifikasi koneksi, versi GDS, dan keberadaan dataset. Notebook ini menjadi titik awal eksplorasi.

## Konfigurasi

`.env.example` disalin menjadi `.env` (ignored). Variabel:

- `NEO4J_USER`, `NEO4J_PASSWORD`
- `NEO4J_DATABASE`
- `JUPYTER_TOKEN`
- `JUPYTER_UID`, `JUPYTER_GID`
- `NEO4J_HEAP_INITIAL`, `NEO4J_HEAP_MAX`, `NEO4J_PAGECACHE`

`NEO4J_URI` untuk container di-set langsung oleh Compose ke `bolt://neo4j:7687`; nilai di `.env` dipakai saat menjalankan kode dari host.

## Penanganan data

- Dataset diunduh manual dari Kaggle dan diletakkan di `data/raw/interactions.csv`.
- `.gitignore` mengecualikan isi `data/raw/` dan `data/processed/`, tetapi mempertahankan folder lewat `.gitkeep`.
- `.dockerignore` mengecualikan data dari build context; data tetap tersedia saat runtime melalui volume mount.

## Verifikasi

1. `docker compose config` valid.
2. `docker compose build` berhasil.
3. `docker compose up -d` membuat kedua container sehat.
4. `python scripts/check_connection.py` menampilkan versi Neo4j dan GDS.
5. `pytest -q` lulus.
6. `git log --oneline` menunjukkan commit awal.

## Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Start pertama lama karena unduh plugin | Healthcheck longgar, dokumentasi di README |
| Port bentrok | Panduan mengubah port di README |
| Perubahan password tidak berlaku | Dokumentasi reset volume dengan `make clean` |
| File dibuat sebagai root | Default root container kompatibel dengan Docker rootless; Docker rootful dapat memakai `JUPYTER_UID`/`JUPYTER_GID` |
| Dataset tidak sengaja ter-commit | `.gitignore` + peringatan di README |

## Pekerjaan lanjutan

1. Tentukan skema node dan edge dari `interactions.csv`.
2. Buat pipeline import ke Neo4j.
3. Eksplorasi graf dan visualisasi.
4. Implementasikan tugas graf (link prediction/node classification) beserta evaluasi.
