# Skincare Graph

Proyek Sains Data (Semester 5): sistem rekomendasi skincare yang menggabungkan
**graf Neo4j**, **content-based filtering**, dan **collaborative filtering**.

Pertanyaan yang dijawab: *produk apa yang cocok untuk seorang pengguna
berdasarkan profil kulitnya dan selera pengguna lain?*

## Hasil

Evaluasi leave-one-out pada **3.798 pengguna** (satu produk uji per pengguna,
rating uji ≥ 4 dianggap relevan):

| Model | Precision@10 | Recall@10 | NDCG@10 | HitRate@10 | Coverage |
|---|---:|---:|---:|---:|---:|
| **Hybrid+Prior (γ=0,5; β=0,3)** | **0,0042** | **0,0424** | **0,0194** | **0,0424** | 0,967 |
| Popularity | 0,0037 | 0,0374 | 0,0175 | 0,0374 | 0,038 |
| Hybrid (CBF+ItemCF) | 0,0037 | 0,0374 | 0,0163 | 0,0374 | 1,000 |
| CBF | 0,0034 | 0,0345 | 0,0152 | 0,0345 | 1,000 |
| UserCF | 0,0025 | 0,0250 | 0,0117 | 0,0250 | 1,000 |
| ItemCF | 0,0017 | 0,0169 | 0,0076 | 0,0169 | 1,000 |

Model final memakai:

```text
skor = (1 - β) × ((1 - γ) × CBF + γ × kualitas_produk) + β × ItemCF
```

`β = 0,3` dan `γ = 0,5` dipilih pada **validation set**, bukan test set.

NDCG terlihat kecil karena hanya ada **satu** produk uji per pengguna dan
katalog berisi 600 produk. Yang penting adalah perbandingan antar model.

## Skema graf

```text
(:User {userId, age, skinType, ...})
    │
    │ :RATED {rating}
    ▼
(:Product {productId, brand, price})
    ├── :MADE_BY ──▶ (:Brand {name})
    └── :CONTAINS ─▶ (:Ingredient {name})
```

**15.610 node** = 15.000 user + 600 produk + 5 brand + 5 bahan.
**76.820 relasi** = 75.000 `RATED` + 1.220 `CONTAINS` + 600 `MADE_BY`.

## Struktur project

```text
.
├── README.md
├── Makefile
├── docker-compose.yml          # Neo4j + JupyterLab
├── requirements.txt
├── pytest.ini
├── cypher/
│   ├── 01_schema.cypher        # constraint + index
│   ├── 02_import.cypher        # import CSV -> graf
│   └── 03_eksplorasi.cypher    # query eksplorasi
├── data/                       # raw/ dan processed/ tidak di-commit
├── notebooks/                  # 00 unduh, 01 EDA, 02 graf, 03 model, 04 GDS
├── scripts/check_connection.py
├── src/skincare_graph/
│   ├── data.py                 # load, validasi, split
│   ├── features.py             # fitur produk + profil user
│   ├── models.py               # semua model rekomendasi
│   ├── metrics.py              # metrik ranking
│   └── db.py                   # koneksi Neo4j
├── tests/                      # pytest: data, features, models, metrics
└── docker/python/Dockerfile
```

## Menjalankan

Prasyarat: **Docker** + plugin **Docker Compose**.

```bash
make init    # salin .env dan build image
make up      # jalankan Neo4j + JupyterLab
```

Buka <http://localhost:8888/lab?token=skincare-graph-dev>, lalu jalankan
notebook berurutan:

| Notebook | Isi | Butuh Neo4j? |
|---|---|---|
| `00_download_dataset.ipynb` | unduh dataset ke `data/raw/` | tidak |
| `01_eda.ipynb` | eksplorasi dan kualitas data | tidak |
| `02_import_dan_eksplorasi.ipynb` | bangun graf + query Cypher | ya |
| `03_rekomendasi.ipynb` | latih, tuning, evaluasi model | tidak |
| `04_gds.ipynb` | WCC, degree, PageRank, node similarity | ya |

Hasil evaluasi disimpan ke `data/processed/hasil_evaluasi.csv`.

```bash
make test    # pytest di container
make down    # hentikan container (data aman)
make clean   # hapus container + volume (database kosong)
```

## Dataset

- Sumber: [AI Skincare Personalization Dataset](https://www.kaggle.com/datasets/rhythmghai/ai-skincare-personalization-dataset)
- Lisensi: **CC0 (public domain)**
- 15.000 user, 600 produk, 75.000 rating; setiap user punya tepat 5 rating
- Data mentah **tidak di-commit**. Kalau notebook 00 gagal mengunduh, unduh
  manual dari Kaggle lalu salin `users.csv`, `products.csv`, dan
  `interactions.csv` ke `data/raw/`.

## Perintah Make

| Perintah | Fungsi |
|---|---|
| `make init` | salin `.env.example` → `.env`, build image |
| `make up` / `make down` | jalankan / hentikan container |
| `make logs` / `make ps` | lihat log / status container |
| `make shell` | masuk ke container Jupyter |
| `make neo4j-shell` | buka `cypher-shell` |
| `make test` | jalankan pytest di container |
| `make clean` | hapus container **dan volume** |

## Modul Python

| Modul | Tanggung jawab |
|---|---|
| `data.py` | muat CSV, validasi, split leave-one-out |
| `features.py` | bahan/brand/harga produk, profil user, aturan keamanan |
| `models.py` | Popularity, CBF, ItemCF, UserCF, Hybrid, Hybrid+Prior |
| `metrics.py` | Precision, Recall, NDCG, HitRate, Coverage |
| `db.py` | konfigurasi Neo4j, query, eksekusi file `.cypher` |

Semua model memakai antarmuka yang sama:

```python
from skincare_graph import models

model = models.Hybrid(cbf, item_cf, beta=0.3)
model.top_k(user_id=1, k=10)   # -> daftar Product_ID
```

## Cypher

Urutan eksekusi: `01_schema.cypher` → `02_import.cypher` →
`03_eksplorasi.cypher`. Import bersifat idempoten (`MERGE`), jadi aman
dijalankan berulang. Notebook 02 menjalankan file 01 dan 02 otomatis.

```bash
make neo4j-shell
```

## Troubleshooting

**Neo4j tidak sehat / auth gagal.** Password hanya dipakai saat volume pertama
kali dibuat. Kalau `.env` diubah setelah itu, reset dengan `make clean && make up`
(menghapus seluruh data Neo4j).

**Port 7474, 7687, atau 8888 dipakai.** Hentikan service lain atau ubah
pemetaan port di `docker-compose.yml`.

**File notebook dimiliki `root`.** Set `JUPYTER_UID=1000` dan `JUPYTER_GID=1000`
di `.env`, lalu `make down && make up`.

**GDS tidak ditemukan.** Plugin dipasang otomatis oleh `docker-compose.yml`.
Cek dengan `python scripts/check_connection.py` di container.

## Catatan

- Analisis memakai seluruh 75.000 interaksi di Neo4j; train/test split hanya
  dilakukan di Python agar graf tetap lengkap.
- Proyek ini fokus pada analisis lokal; tidak ada infrastruktur server/remote.
- Panduan Git singkat: `docs/GIT_CHEATSHEET.md`.
