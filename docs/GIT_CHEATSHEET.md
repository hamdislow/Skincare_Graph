# Cheatsheet Git — skincare-graph

Panduan kerja harian untuk kelompok 3 orang. Versi cetak: [`GIT-Cheatsheet.pdf`](GIT-Cheatsheet.pdf)
(2 halaman; halaman kedua adalah kartu meja untuk ditempel).

---

## 1. Loop harian (95% pekerjaan)

```bash
git switch main
git pull --ff-only                    # WAJIB sebelum mulai

git switch -c feat/inspeksi-dataset   # branch baru per tugas
# ...kerja...

git status                            # apa yang berubah?
git diff                              # isi perubahannya?
git add -A
git commit -m "feat: inspeksi kolom interactions.csv"

git push -u origin feat/inspeksi-dataset
```

Buka **Pull Request** di GitHub → minta review 1 anggota → **Squash and merge** → hapus branch.

Setelah merge:

```bash
git switch main
git pull --ff-only
git branch -d feat/inspeksi-dataset
```

## 2. Setup sekali per orang

```bash
git config --global user.name "Nama Kamu"
git config --global user.email "email@kamu.com"

ssh-keygen -t ed25519 -C "email@kamu.com"   # Enter x3
cat ~/.ssh/id_ed25519.pub                   # tempel ke GitHub > Settings > SSH keys
ssh -T git@github.com                       # harus: "Hi <user>!"

git clone git@github.com:<user>/skincare-graph.git
cd skincare-graph
```

Alias yang membantu:

```bash
git config --global alias.lg "log --oneline --graph --decorate --all"
git config --global alias.st "status --short --branch"
```

## 3. Konvensi pesan commit

| Prefix | Untuk | Contoh |
|---|---|---|
| `feat:` | fitur baru | `feat: import graf ke Neo4j` |
| `fix:` | perbaiki bug | `fix: salah mapping user_id` |
| `docs:` | dokumentasi | `docs: tambah diagram skema` |
| `refactor:` | rapikan kode | `refactor: pisah loader dari notebook` |
| `test:` | tes | `test: cek koneksi Neo4j` |
| `chore:` | rutinitas | `chore: update requirements` |

Baris pertama ≤ 72 karakter, pakai kata kerja, satu commit = satu perubahan logis.

## 4. Menyusul `main` yang sudah berubah

```bash
git switch main && git pull --ff-only
git switch feat/inspeksi-dataset
git rebase main

# konflik: rapikan file, lalu
git add <file>
git rebase --continue
# batal: git rebase --abort

git push --force-with-lease        # HANYA branch sendiri, JANGAN main
```

## 5. Tabel penyelamat

| Situasi | Perintah |
|---|---|
| Batalkan edit 1 file | `git restore nama_file` |
| Batalkan semua edit | `git restore .` |
| Batalkan `git add` | `git restore --staged nama_file` |
| Ganti pesan commit terakhir (belum push) | `git commit --amend -m "pesan baru"` |
| Lupa masukkan file ke commit terakhir | `git add file && git commit --amend --no-edit` |
| Batalkan commit terakhir, perubahan disimpan | `git reset --soft HEAD~1` |
| Batalkan commit terakhir, perubahan dibuang | `git reset --hard HEAD~1` ⚠️ |
| Batalkan commit yang sudah di-push | `git revert <sha>` |
| Simpan pekerjaan sementara | `git stash` → `git stash pop` |
| Ambil 1 file versi `main` | `git restore --source=main -- path/file.py` |
| Lihat commit yang belum di-push | `git log origin/main..HEAD --oneline` |

⚠️ `git reset --hard` menghapus pekerjaan yang belum di-commit. Tidak ada undo.

## 6. Inspeksi

```bash
git status                  # status lengkap
git st                      # versi singkat (alias)
git diff                    # perubahan belum di-add
git diff --staged           # perubahan sudah di-add
git diff main..HEAD         # perbedaan branch vs main
git lg                      # grafik commit semua branch
git show <sha>              # isi satu commit
git blame src/skincare_graph/db.py
git remote -v               # cek URL origin
```

## 7. Branch

```bash
git branch                          # lokal
git branch -r                       # remote
git switch -c fix/salah-kolom       # buat + pindah
git switch main                     # pindah
git branch -d feat/selesai          # hapus (sudah merge)
git branch -D feat/buang            # hapus paksa
git push origin --delete feat/lama  # hapus branch di GitHub
git branch -m nama-baru             # rename branch aktif
```

## 8. Khusus notebook (`.ipynb`)

```bash
# sekali saja
pip install pre-commit nbstripout
pre-commit install
nbstripout --install             # buang output otomatis saat commit

# konflik notebook: jangan merge isi JSON-nya
git checkout --ours notebooks/02_import_dan_eksplorasi.ipynb
# atau
git checkout --theirs notebooks/02_import_dan_eksplorasi.ipynb
# lalu jalankan ulang notebook, commit hasilnya
```

Aturan: **satu notebook = satu pemilik pada satu waktu.** Kalau dua orang butuh, pecah filenya.

## 9. Cek sebelum commit (repo publik)

```bash
git status --short
git diff --stat
git ls-files | grep -E '\.env$' || echo "aman, no .env"
git check-ignore -v .env data/raw/interactions.csv   # harus ter-ignore
```

Yang **tidak boleh** masuk commit:

- `.env` (password/token)
- `data/raw/interactions.csv`, dump Neo4j, model besar
- `.ipynb_checkpoints/`, `__pycache__/`
- file > 5 MB

## 10. Larangan

1. ❌ `git push` langsung ke `main` → selalu PR.
2. ❌ `git push --force` ke `main` → repo bisa rusak untuk semua orang.
3. ❌ Commit `.env` atau dataset → kalau terlanjur: **ganti passwordnya dulu**, baru bersihkan history.
4. ❌ Rebase branch orang lain yang sedang dikerjakan.
5. ❌ `git add -A` tanpa `git status`.
6. ❌ Copy-paste file manual antar folder sebagai "cara share" → pakai `git pull`.

## 11. Situasi darurat

**Terlanjur commit `.env` lalu push**

1. Ganti password/token yang bocor **sekarang** (anggap sudah publik).
2. Hapus dari history dengan `git filter-repo` (`git rm` saja tidak cukup — riwayat tetap menyimpan).
3. Kalau repo publik, anggap sudah ter-scrape; rotasi kredensial adalah satu-satunya solusi nyata.

**Merge conflict bingung**

```bash
git status              # daftar file konflik
git merge --abort       # batalkan, mulai ulang dengan tenang
```

**Commit nyangkut di branch yang salah**

```bash
git log --oneline -1                 # catat sha
git switch branch-yang-benar
git cherry-pick <sha>
git switch branch-salah
git reset --hard HEAD~1
```

**Lupa pull, push ditolak (non-fast-forward)**

```bash
git pull --rebase origin main      # atau branch sendiri
# selesaikan konflik
git push
```

---

Dokumen ini dibuat manual; PDF-nya di-generate ulang dengan:

```bash
python3 scripts/build_cheatsheet_pdf.py
```
