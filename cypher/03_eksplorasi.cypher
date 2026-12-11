// ============================================================
// 03 — EKSPLORASI GRAF
// Prasyarat: 01_schema.cypher + 02_import.cypher sudah dijalankan.
//
// Parameter Neo4j Browser (set sebelum query yang memakainya):
//   :param userId => 0
//   :param minRating => 4.0
//   :param minVotes => 100
//   :param topN => 10
//   :param topK => 50
//
// Untuk cypher-shell, tambahkan --param 'userId => 0' dan seterusnya.
// ============================================================


// ============================================================
// A. RINGKASAN GRAF
// ============================================================

// [1] Jumlah node/relasi per label dan tipe relasi.
CALL apoc.meta.stats()
YIELD nodeCount, relCount, labels, relTypesCount
RETURN nodeCount, relCount, labels, relTypesCount;

// [2] Density graf bipartit User–Product.
MATCH (u:User)
WITH count(u) AS jumlahUser
MATCH (p:Product)
WITH jumlahUser, count(p) AS jumlahProduk
MATCH ()-[r:RATED]->()
RETURN jumlahUser,
       jumlahProduk,
       count(r) AS jumlahRating,
       round(100.0 * count(r) / (jumlahUser * jumlahProduk), 3) AS densityPersen;

// [3] Cek data yatim: user tanpa rating, produk tanpa bahan/brand.
MATCH (u:User)
WHERE NOT (u)-[:RATED]->()
RETURN count(u) AS userTanpaRating;

MATCH (p:Product)
WHERE NOT (p)-[:CONTAINS]->() OR NOT (p)-[:MADE_BY]->()
RETURN count(p) AS produkTanpaRelasi;


// ============================================================
// B. KUALITAS DATA
// ============================================================

// [4] Rating di luar rentang 1–5 atau kosong.
MATCH ()-[r:RATED]->()
RETURN count(r) AS totalRating,
       sum(CASE WHEN r.rating < 1.0 OR r.rating > 5.0 THEN 1 ELSE 0 END) AS ratingDiLuarRentang,
       sum(CASE WHEN r.rating IS NULL THEN 1 ELSE 0 END) AS ratingNull;

// [5] Duplikat pasangan user–produk (harusnya 0).
MATCH (u:User)-[r:RATED]->(p:Product)
WITH u, p, count(r) AS jumlahRelasi
WHERE jumlahRelasi > 1
RETURN count(*) AS pasanganDuplikat;

// [6] Profil user yang tidak lengkap.
MATCH (u:User)
WHERE u.skinType IS NULL
   OR u.budgetLevel IS NULL
   OR u.hormonalStatus IS NULL
   OR u.age IS NULL
RETURN count(u) AS userProfilTidakLengkap;


// ============================================================
// C. SEGMEN USER
// ============================================================

// [7] Distribusi tipe kulit: jumlah, persentase, rata-rata usia.
MATCH (u:User)
WITH u.skinType AS skinType,
     count(*) AS jumlahUser,
     avg(u.age) AS rataUsia
WITH collect({skinType: skinType, jumlahUser: jumlahUser, rataUsia: rataUsia}) AS baris
WITH baris, reduce(total = 0, b IN baris | total + b.jumlahUser) AS totalUser
UNWIND baris AS b
RETURN b.skinType AS skinType,
       b.jumlahUser AS jumlahUser,
       round(100.0 * b.jumlahUser / totalUser, 2) AS persen,
       round(b.rataUsia, 1) AS rataUsia
ORDER BY jumlahUser DESC;

// [8] Distribusi budget dan usia.
MATCH (u:User)
RETURN u.budgetLevel AS budgetLevel,
       count(*) AS jumlahUser,
       round(avg(u.age), 1) AS rataUsia
ORDER BY jumlahUser DESC;

// [9] Tabulasi silang tipe kulit x budget.
MATCH (u:User)
RETURN u.skinType AS skinType,
       u.budgetLevel AS budgetLevel,
       count(*) AS jumlahUser
ORDER BY skinType, budgetLevel;

// [10] Perilaku rating per tipe kulit.
MATCH (u:User)-[r:RATED]->(:Product)
RETURN u.skinType AS skinType,
       count(r) AS jumlahRating,
       round(avg(r.rating), 3) AS rataRating,
       round(100.0 * sum(CASE WHEN r.rating >= 4.0 THEN 1 ELSE 0 END) / count(r), 2) AS persenRatingTinggi
ORDER BY rataRating DESC;

// [11] Perilaku rating per budget.
MATCH (u:User)-[r:RATED]->(:Product)
RETURN u.budgetLevel AS budgetLevel,
       count(r) AS jumlahRating,
       round(avg(r.rating), 3) AS rataRating,
       round(100.0 * sum(CASE WHEN r.rating >= 4.0 THEN 1 ELSE 0 END) / count(r), 2) AS persenRatingTinggi
ORDER BY rataRating DESC;

// [12] Profil satu user (ganti parameter userId).
MATCH (u:User {userId: $userId})
OPTIONAL MATCH (u)-[r:RATED]->(:Product)
RETURN u.userId AS userId,
       u.age AS usia,
       u.skinType AS skinType,
       u.skinTone AS skinTone,
       u.climate AS climate,
       u.diet AS diet,
       u.hormonalStatus AS hormonalStatus,
       u.budgetLevel AS budgetLevel,
       count(r) AS jumlahRating,
       round(avg(r.rating), 2) AS rataRating;

// [13] Produk yang sudah dirating oleh user tersebut.
MATCH (u:User {userId: $userId})-[r:RATED]->(p:Product)-[:MADE_BY]->(b:Brand)
RETURN p.productId AS productId,
       b.name AS brand,
       p.price AS harga,
       r.rating AS rating
ORDER BY rating DESC;


// ============================================================
// D. PRODUK, BRAND, DAN BAHAN
// ============================================================

// [14] Pemakaian tiap bahan.
MATCH (p:Product)-[:CONTAINS]->(i:Ingredient)
RETURN i.name AS bahan,
       count(p) AS jumlahProduk,
       round(avg(p.price), 1) AS rataHarga
ORDER BY jumlahProduk DESC, bahan;

// [15] Rating rata-rata produk per bahan.
MATCH (p:Product)-[:CONTAINS]->(i:Ingredient)
MATCH (p)<-[r:RATED]-(:User)
RETURN i.name AS bahan,
       count(DISTINCT p) AS jumlahProduk,
       count(r) AS jumlahRating,
       round(avg(r.rating), 3) AS rataRating,
       round(100.0 * sum(CASE WHEN r.rating >= 4.0 THEN 1 ELSE 0 END) / count(r), 2) AS persenRatingTinggi
ORDER BY rataRating DESC;

// [16] Katalog dan harga per brand.
MATCH (p:Product)-[:MADE_BY]->(b:Brand)
RETURN b.name AS brand,
       count(p) AS jumlahProduk,
       round(avg(p.price), 1) AS rataHarga,
       min(p.price) AS hargaMin,
       max(p.price) AS hargaMax
ORDER BY rataHarga DESC;

// [17] Rating rata-rata per brand.
MATCH (p:Product)-[:MADE_BY]->(b:Brand)
MATCH (p)<-[r:RATED]-(:User)
RETURN b.name AS brand,
       count(r) AS jumlahRating,
       round(avg(r.rating), 3) AS rataRating,
       round(100.0 * sum(CASE WHEN r.rating >= 4.0 THEN 1 ELSE 0 END) / count(r), 2) AS persenRatingTinggi
ORDER BY rataRating DESC;

// [18] Pasangan bahan yang sering muncul bersama dalam satu produk.
MATCH (p:Product)-[:CONTAINS]->(i1:Ingredient)
MATCH (p)-[:CONTAINS]->(i2:Ingredient)
WHERE i1.name < i2.name
RETURN i1.name AS bahan1,
       i2.name AS bahan2,
       count(p) AS jumlahProduk
ORDER BY jumlahProduk DESC;

// [19] Distribusi produk per rentang harga.
MATCH (p:Product)
WITH CASE
       WHEN p.price < 40 THEN '1. < 40'
       WHEN p.price < 80 THEN '2. 40-79'
       WHEN p.price < 120 THEN '3. 80-119'
       ELSE '4. >= 120'
     END AS rentangHarga,
     p.price AS harga
RETURN rentangHarga,
       count(*) AS jumlahProduk,
       round(avg(harga), 1) AS rataHarga,
       min(harga) AS hargaMin,
       max(harga) AS hargaMax
ORDER BY rentangHarga;

// [20] Produk rating terbaik (minimal $minVotes rating).
MATCH (p:Product)-[:MADE_BY]->(b:Brand)
MATCH (p)<-[r:RATED]-(:User)
WITH p, b, count(r) AS jumlahRating, avg(r.rating) AS rataRating
WHERE jumlahRating >= $minVotes
RETURN p.productId AS productId,
       b.name AS brand,
       p.price AS harga,
       jumlahRating,
       round(rataRating, 3) AS rataRating
ORDER BY rataRating DESC, jumlahRating DESC
LIMIT $topN;

// [21] Produk terbaik per brand (minimal $minVotes rating).
MATCH (p:Product)-[:MADE_BY]->(b:Brand)
MATCH (p)<-[r:RATED]-(:User)
WITH b, p, count(r) AS jumlahRating, avg(r.rating) AS rataRating
WHERE jumlahRating >= $minVotes
ORDER BY rataRating DESC
WITH b, collect({
       productId: p.productId,
       rataRating: round(rataRating, 3),
       jumlahRating: jumlahRating
     })[0] AS terbaik
RETURN b.name AS brand,
       terbaik.productId AS productId,
       terbaik.rataRating AS rataRating,
       terbaik.jumlahRating AS jumlahRating
ORDER BY rataRating DESC;


// ============================================================
// E. STRUKTUR JARINGAN
// ============================================================

// [22] Distribusi jumlah rating per produk (derajat node Product).
MATCH (p:Product)<-[r:RATED]-(:User)
WITH p, count(r) AS jumlahRating
RETURN jumlahRating,
       count(*) AS jumlahProduk
ORDER BY jumlahRating;

// [23] Pasangan produk yang sering sama-sama diberi rating tinggi.
MATCH (a:Product)<-[r1:RATED]-(u:User)-[r2:RATED]->(b:Product)
WHERE a.productId < b.productId
  AND r1.rating >= $minRating
  AND r2.rating >= $minRating
RETURN a.productId AS produk1,
       b.productId AS produk2,
       count(u) AS jumlahUser
ORDER BY jumlahUser DESC
LIMIT $topN;
