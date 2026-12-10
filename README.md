# Skincare Graph

Scaffold proyek **Graf Sains Data** untuk menganalisis dataset [AI Skincare Personalization](https://www.kaggle.com/datasets/rhythmghai/ai-skincare-personalization-dataset?select=interactions.csv) sebagai graf.

Repositori ini baru berisi **infrastruktur dan struktur project**: environment Python, Neo4j, JupyterLab, konfigurasi, serta Git. Pipeline analisis dan model (misalnya link prediction) ditambahkan pada tahap berikutnya.

## Stack

| Komponen | Versi / keterangan |
|---|---|
| Python | 3.12 (di dalam container) |
| Neo4j | 5.26 Community + APOC + Graph Data Science |
| JupyterLab | 4.x |
| Docker | Docker Engine + Compose plugin |
| Git | Branch utama `main` |

## Prasyarat

- Docker Engine dan Docker Compose plugin sudah terpasang.
- Git sudah terpasang.
- Akun Kaggle untuk mengunduh dataset.

## Mulai cepat

```bash
# 1. Siapkan konfigurasi lokal
cp .env.example .env

# 2. Sesuaikan password/token di .env
#    Docker rootful: set JUPYTER_UID dan JUPYTER_GID = 1000

# 3. Build image Python
make init

# 4. Jalankan Neo4j + JupyterLab
make up

# 5. Cek status (Neo4j healthy, Jupyter running)
make ps
```

Start pertama membutuhkan waktu lebih lama karena Neo4j mengunduh plugin APOC dan GDS (bisa beberapa menit, tergantung koneksi). Pantau dengan `make logs`.

### Akses layanan

| Layanan | URL | Kredensial |
|---|---|---|
| JupyterLab | <http://localhost:8888> | token `JUPYTER_TOKEN` di `.env` |
| Neo4j Browser | <http://localhost:7474> | user/password `NEO4J_USER` / `NEO4J_PASSWORD` di `.env` |
| Neo4j Bolt | `bolt://localhost:7687` | sama seperti di atas |

Port hanya di-bind ke `127.0.0.1`, jadi tidak terbuka ke jaringan lain.

Heap Neo4j default dibatasi 1 GB (`NEO4J_HEAP_MAX`) karena project ini cukup ringan. Jika RAM mencukupi, nilainya bisa dinaikkan di `.env`.

### Verifikasi environment

```bash
make shell
python scripts/check_connection.py
pytest -q
exit
```

Atau jalankan notebook `notebooks/01_setup_check.ipynb`, lalu buka cell secara berurutan. Notebook tersebut mengecek koneksi Neo4j, versi GDS, dan keberadaan dataset.

## Mode online (Neo4j di server)

Default project tetap memakai Neo4j lokal. Jika kelompok membutuhkan satu database yang tetap hidup saat laptop dimatikan, gunakan mode remote.

Panduan lengkap: [`docs/REMOTE_NEO4J.md`](docs/REMOTE_NEO4J.md).

Ringkasan:

- **Server**: VM dengan Docker Compose (GDS penuh) atau AuraDB Free.
- **Auto-start**: container memakai `restart: unless-stopped` dan Docker aktif saat boot.
- **Auto-update**: systemd timer menarik `main` setiap 5 menit lalu menerapkan Compose.
- **Akses aman**: SSH tunnel atau Tailscale; port Neo4j tidak dibuka ke publik.
- **Client**: Jupyter lokal terhubung ke Neo4j remote.

Di server:

```bash
sudo cp .env.server.example .env.server
sudo chmod 600 .env.server
sudo nano .env.server
sudo make server-up
```

Di laptop (setelah SSH tunnel tersedia):

```bash
cp .env.remote.example .env.remote
nano .env.remote
make tunnel     # terminal 1
make remote-up  # terminal 2
```

Jupyter remote memakai port `8889`, tunnel Bolt `17687`, dan tunnel Browser `17474`, jadi tidak bentrok dengan mode lokal (`8888`/`7687`/`7474`).

## Dataset

1. Buka [halaman dataset Kaggle](https://www.kaggle.com/datasets/rhythmghai/ai-skincare-personalization-dataset?select=interactions.csv) dan unduh `interactions.csv`.
2. Letakkan file di `data/raw/interactions.csv`.
3. File dataset **tidak di-commit** ke Git (lihat `.gitignore`).

Dari dalam container:

- JupyterLab: `data/raw/interactions.csv`
- Neo4j `LOAD CSV`: `/import/interactions.csv` (folder `data/` di-mount ke `/import`)

## Struktur project

```text
.
├── .env.example                  # konfigurasi lokal
├── .env.server.example           # template server online
├── .env.remote.example           # template client remote
├── .gitignore
├── .dockerignore
├── README.md
├── Makefile
├── pytest.ini
├── docker-compose.yml            # Neo4j + JupyterLab lokal
├── docker-compose.remote.yml     # Jupyter -> Neo4j online
├── docker/python/Dockerfile
├── requirements.txt
├── deploy/
│   ├── docker-compose.server.yml # Neo4j server
│   ├── update.sh                 # auto-update server
│   └── systemd/                  # timer update + backup
├── data/
│   ├── raw/                      # interactions.csv (ignored)
│   └── processed/                # hasil olahan (ignored)
├── notebooks/
│   └── 01_setup_check.ipynb
├── src/skincare_graph/
│   ├── config.py                 # konfigurasi Neo4j dari env
│   ├── db.py                     # driver/session helper
│   └── paths.py                  # lokasi folder data
├── scripts/
│   ├── check_connection.py
│   ├── ssh_tunnel.sh
│   └── backup_neo4j.sh
├── tests/
│   └── test_config.py
└── docs/
    ├── REMOTE_NEO4J.md           # panduan server online
    └── superpowers/specs/        # dokumen desain
```

## Perintah yang tersedia

| Perintah | Fungsi |
|---|---|
| `make init` | Salin `.env.example` ke `.env` (jika belum ada) dan build image |
| `make up` | Jalankan semua service di background |
| `make down` | Hentikan dan hapus container (volume data tetap) |
| `make restart` | Restart container |
| `make ps` | Lihat status container |
| `make logs` | Ikuti log semua service |
| `make shell` | Masuk ke shell container Jupyter |
| `make neo4j-shell` | Buka `cypher-shell` di container Neo4j |
| `make test` | Jalankan pytest di container Jupyter |
| `make clean` | Hentikan container **dan hapus volume data** (destruktif) |
| `make server-init` | Salin template konfigurasi server |
| `make server-up` | Jalankan Neo4j server online |
| `make server-down` | Hentikan Neo4j server |
| `make server-logs` | Lihat log Neo4j server |
| `make remote-init` | Salin template konfigurasi client remote |
| `make remote-up` | Jalankan Jupyter yang terhubung ke Neo4j online |
| `make remote-down` | Hentikan Jupyter remote |
| `make remote-logs` | Lihat log Jupyter remote |
| `make tunnel` | Buka SSH tunnel ke server (butuh `REMOTE_HOST`) |
| `make backup` | Backup database Neo4j server |

## Alur kerja Git

Panduan harian: [`docs/GIT_CHEATSHEET.md`](docs/GIT_CHEATSHEET.md) &middot; versi cetak: [`docs/GIT-Cheatsheet.pdf`](docs/GIT-Cheatsheet.pdf).

Repositori lokal sudah diinisialisasi pada branch `main`. Untuk menghubungkan ke remote:

```bash
git remote add origin <URL_REPOSITORI>
git push -u origin main
```

Saran alur kerja kelompok:

```bash
git switch -c feature/inspeksi-dataset
# ...kerjakan perubahan...
git add .
git commit -m "feat: tambahkan inspeksi awal dataset"
git push -u origin feature/inspeksi-dataset
```

Hal yang tidak boleh di-commit: `.env`, isi `data/raw/`, `data/processed/`, dan checkpoint notebook.

## Troubleshooting

**Neo4j belum sehat saat start pertama**
Plugin GDS cukup besar. Pantau dengan `make logs`; tunggu beberapa menit. Jika unduhan gagal karena jaringan, restart dengan `docker compose restart neo4j`.

**Port sudah dipakai**
Ubah port di `docker-compose.yml` (bagian `ports`), misalnya `127.0.0.1:7475:7474`. Cek pemakai port dengan `ss -ltnp | grep -E '7474|7687|8888'`.

**Password Neo4j diubah tetapi tidak berlaku**
Password hanya dipakai saat volume Neo4j pertama kali dibuat. Untuk mengatur ulang dari awal, jalankan `make clean` (menghapus semua data Neo4j), lalu `make up`.

**File notebook dimiliki `root`**
Di Docker rootless, container root dipetakan ke user host sehingga file tetap milikmu. Di Docker rootful, set `JUPYTER_UID=1000` dan `JUPYTER_GID=1000` di `.env`, lalu jalankan `docker compose up -d --force-recreate jupyter`. Untuk file yang sudah terlanjur dimiliki root: `sudo chown -R "$USER:$USER" .`

**GDS tidak tersedia**
Cek `docker compose logs neo4j`. Pastikan container dapat mengunduh plugin, lalu jalankan `make shell` dan `python scripts/check_connection.py`.

## Tahap berikutnya

1. Inspeksi `interactions.csv` dan tentukan skema node/edge.
2. Impor data ke Neo4j (Python atau `LOAD CSV`).
3. Eksplorasi graf dan visualisasi.
4. Definisikan tugas graf (link prediction / node classification) dan metrik evaluasi.
