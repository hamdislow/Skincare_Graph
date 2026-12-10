# Neo4j Online dan Auto-Update

Dokumen ini menjelaskan cara menjalankan Neo4j di server yang tetap hidup walaupun laptop dimatikan, serta menyiapkan update otomatis.

## Dua mode

| Mode | Neo4j | Cocok untuk |
|---|---|---|
| Lokal (default) | Container di laptop | Eksperimen harian, hemat biaya |
| Online | VM/server atau AuraDB | Database bersama, akses 24/7 |

File yang dipakai:

- `deploy/docker-compose.server.yml` — Neo4j untuk server.
- `docker-compose.remote.yml` — Jupyter lokal yang terhubung ke Neo4j online.
- `.env.server.example` — template konfigurasi server.
- `.env.remote.example` — template konfigurasi client.
- `scripts/ssh_tunnel.sh` — tunnel aman ke server.
- `scripts/backup_neo4j.sh` — backup database.
- `deploy/systemd/` — update otomatis dan backup harian.

## Opsi A: VM + Docker (rekomendasi untuk GDS)

Spesifikasi minimum yang nyaman: **2 vCPU, 4 GB RAM, 20 GB disk**, Ubuntu 22.04/24.04. GDS membutuhkan memori lebih besar dari Neo4j biasa.

### 1. Siapkan server

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 git make curl
sudo systemctl enable --now docker
```

Jika paket `docker-compose-v2` tidak tersedia, ikuti instalasi resmi Docker Engine untuk Ubuntu.

Clone repository ke `/opt/skincare-graph`:

```bash
sudo git clone https://github.com/hamdislow/Skincare_Graph.git /opt/skincare-graph
cd /opt/skincare-graph
sudo cp .env.server.example .env.server
sudo chmod 600 .env.server
sudo nano .env.server
```

Repository dan `.env.server` dimiliki root agar systemd (yang berjalan sebagai root) bisa `git pull` tanpa masalah ownership. Perintah server di bawah dijalankan dengan `sudo`.

Isi minimal:

```dotenv
NEO4J_PASSWORD=password-panjang-dan-kuat
NEO4J_BIND_IP=127.0.0.1
NEO4J_HEAP_MAX=2G
NEO4J_PAGECACHE=512m
```

Hindari karakter `/` pada password karena dipakai sebagai pemisah `NEO4J_AUTH`.

### 2. Jalankan Neo4j server

```bash
sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml up -d
sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml ps
```

Atau lewat Makefile:

```bash
sudo make server-up
```

Cek dari dalam server:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:7474
```

Hasil yang diharapkan: `200`.

Port Neo4j sengaja di-bind ke `127.0.0.1`. Akses dari luar memakai SSH tunnel atau Tailscale, bukan membuka `7474`/`7687` ke internet.

### 3. Firewall

Minimal buka SSH saja:

```bash
sudo ufw allow 22/tcp
sudo ufw enable
```

Jangan buka `7474` atau `7687` ke publik tanpa TLS dan firewall yang ketat.

### 4. Auto-start saat server reboot

Container memakai `restart: unless-stopped`, jadi otomatis hidup lagi selama Docker aktif saat boot:

```bash
sudo systemctl enable docker
```

### 5. Auto-update dari GitHub

Server menarik perubahan `main` setiap 5 menit, lalu menerapkan `docker compose up -d`. Data Neo4j tidak dihapus.

```bash
cd /opt/skincare-graph
sudo chmod +x deploy/update.sh scripts/*.sh
sudo cp deploy/systemd/skincare-graph-update.service \
        deploy/systemd/skincare-graph-update.timer \
        /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now skincare-graph-update.timer
```

Cek:

```bash
systemctl list-timers | grep skincare
journalctl -u skincare-graph-update.service -f
```

Jika repository di-clone ke path lain, edit `WorkingDirectory` dan `Environment=REPO_DIR` di unit service.

Auto-update ini **hanya memperbarui kode dan konfigurasi container**. Untuk memperbarui data dari CSV, jalankan import secara eksplisit (lihat bagian Data).

Jika repository dibuat private, server perlu deploy key atau PAT agar bisa `git pull`. Untuk repo public, tidak perlu kredensial.

### 6. Backup harian

```bash
cd /opt/skincare-graph
sudo mkdir -p backups
sudo cp deploy/systemd/skincare-graph-backup.service \
        deploy/systemd/skincare-graph-backup.timer \
        /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now skincare-graph-backup.timer
```

Backup manual:

```bash
sudo ./scripts/backup_neo4j.sh
```

Script menghentikan Neo4j sebentar (Community Edition tidak mendukung backup online), membuat dump di `backups/`, lalu menyalakan Neo4j kembali. Backup lebih lama dari 7 hari dihapus otomatis.

Restore:

```bash
sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml stop neo4j
sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml run --rm \
  --entrypoint neo4j-admin neo4j database load neo4j \
  --from-path=/backups --overwrite-destination=true
sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml start neo4j
```

## Opsi B: AuraDB Free

AuraDB Free tidak perlu server sendiri, tetapi ada batas ukuran (sekitar 50.000 node dan 175.000 relationship), database dapat pause setelah 3 hari tidak aktif, dan GDS plugin biasa tidak tersedia. GDS di AuraDB Free dijalankan lewat Aura Graph Analytics dengan sesi sementara.

1. Buat instance di <https://console.neo4j.io>.
2. Catat URI (`neo4j+s://...`), username, dan password.
3. Di file `.env.remote`:

```dotenv
NEO4J_REMOTE_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=password-dari-aura
NEO4J_DATABASE=neo4j
```

4. Tidak perlu SSH tunnel maupun server Neo4j lokal.
5. Jalankan `make remote-up`.

Karena `gds.version()` tidak tersedia tanpa plugin GDS, script pemeriksaan koneksi akan menampilkan GDS sebagai tidak tersedia. Gunakan Aura Graph Analytics untuk menjalankan algoritma GDS.

## Menghubungkan laptop ke server

### 1. Siapkan konfigurasi client

```bash
cp .env.remote.example .env.remote
nano .env.remote
```

Isi:

```dotenv
NEO4J_REMOTE_URI=bolt://127.0.0.1:17687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password-server
NEO4J_DATABASE=neo4j
JUPYTER_PORT=8889
TUNNEL_BOLT_PORT=17687
TUNNEL_HTTP_PORT=17474
REMOTE_HOST=user@ip-server
```

Port `17687` dan `17474` sengaja berbeda dari port Neo4j lokal (`7687`/`7474`) agar mode lokal dan remote bisa berjalan bersamaan. Jupyter remote memakai port `8889`, bukan `8888`.

### 2. Buka SSH tunnel

Terminal pertama:

```bash
make tunnel
```

Atau tanpa `make`:

```bash
./scripts/ssh_tunnel.sh user@ip-server
```

Tunnel membuka:

- `localhost:17474` → Neo4j Browser server.
- `localhost:17687` → Bolt server.

Biarkan terminal ini terbuka. Jika ingin memakai port lain, isi `TUNNEL_BOLT_PORT`/`TUNNEL_HTTP_PORT` di `.env.remote` dan sesuaikan `NEO4J_REMOTE_URI`.

### 3. Jalankan Jupyter remote

Terminal kedua:

```bash
make remote-up
```

Buka <http://localhost:8889> dengan token dari `.env.remote`.

> Catatan kompatibilitas: `docker-compose.remote.yml` memakai `network_mode: host` agar container bisa menjangkau SSH tunnel di `127.0.0.1`. Ini paling stabil di Linux, termasuk Docker rootless seperti di lingkungan proyek ini. Di Docker Desktop macOS/Windows, perilaku host network berbeda; jalankan Jupyter langsung di host atau gunakan VM Linux untuk mode remote.

Cek koneksi:

```bash
docker compose --env-file .env.remote -f docker-compose.remote.yml \
  exec jupyter python scripts/check_connection.py
```

Matikan:

```bash
make remote-down
```

Tutup tunnel dengan `Ctrl+C`.

## Tailscale (alternatif tanpa tunnel manual)

Jika server dan laptop terhubung Tailscale:

1. Di server, set `NEO4J_BIND_IP=<IP Tailscale server>` pada `.env.server`.
2. Restart: `sudo docker compose --env-file .env.server -f deploy/docker-compose.server.yml up -d`.
3. Di client, set `NEO4J_REMOTE_URI=bolt://<IP Tailscale server>:7687`.
4. Tidak perlu `make tunnel`. Pastikan firewall Tailscale membatasi akses hanya anggota kelompok.

## Data dan "auto-update"

Yang otomatis:

- Container Neo4j hidup lagi setelah server reboot.
- Perubahan kode/konfigurasi di `main` ditarik server setiap 5 menit.
- Backup harian.

Yang **tidak** otomatis:

- Import CSV ke Neo4j. Jalankan script import secara eksplisit.
- Perubahan data dari anggota. Jika memakai satu server, perubahan langsung terlihat oleh semua anggota karena databasenya sama.
- Update data dari Git. Dataset tidak disimpan di Git.

Dengan satu server, database menjadi sumber data bersama. Dengan mode lokal, setiap anggota membangun ulang graph dari script yang sama.

## Keamanan

- Gunakan password panjang, unik, dan jangan commit `.env.server`/`.env.remote`.
- `chmod 600 .env.server .env.remote`.
- Gunakan SSH key, bukan password SSH.
- Jangan set `NEO4J_BIND_IP=0.0.0.0` tanpa firewall/TLS.
- Batasi akses ke IP kelompok.
- Backup rutin dan uji restore.
- Jika repository publik, jangan pernah menaruh kredensial di file yang di-track.
