// ============================================================
// 02 — IMPORT DATASET
// Path file:///raw/... = folder data/raw/... di host,
// karena ./data di-mount ke /import di container Neo4j.
// Idempotent: aman dijalankan ulang karena memakai MERGE.
// ============================================================

// --- 1. User (15.000 baris) ---

LOAD CSV WITH HEADERS FROM 'file:///raw/users.csv' AS row
CALL (row) {
  MERGE (u:User {userId: toInteger(row.User_ID)})
  SET u.age = toInteger(row.Age),
      u.skinType = trim(row.Skin_Type),
      u.skinTone = trim(row.Skin_Tone),
      u.climate = trim(row.Climate),
      u.diet = trim(row.Diet),
      u.hormonalStatus = trim(row.Hormonal_Status),
      u.budgetLevel = trim(row.Budget_Level),
      u.acneSeverity = toFloat(row.Acne_Severity),
      u.drynessSeverity = toFloat(row.Dryness_Severity),
      u.pigmentationSeverity = toFloat(row.Pigmentation_Severity),
      u.agingSeverity = toFloat(row.Aging_Severity),
      u.sensitivitySeverity = toFloat(row.Sensitivity_Severity)
} IN TRANSACTIONS OF 5000 ROWS;

// --- 2. Product + Brand + Ingredient (600 baris) ---

LOAD CSV WITH HEADERS FROM 'file:///raw/products.csv' AS row
CALL (row) {
  MERGE (p:Product {productId: toInteger(row.Product_ID)})
  SET p.price = toInteger(row.Price)

  MERGE (b:Brand {name: trim(row.Brand)})
  MERGE (p)-[:MADE_BY]->(b)

  WITH p, row
  UNWIND split(row.Ingredients, '|') AS ingredient
  WITH p, toLower(trim(ingredient)) AS ingredientName
  WHERE ingredientName <> ''
  MERGE (i:Ingredient {name: ingredientName})
  MERGE (p)-[:CONTAINS]->(i)
} IN TRANSACTIONS OF 500 ROWS;

// --- 3. Rating User -> Product (75.000 baris) ---

LOAD CSV WITH HEADERS FROM 'file:///raw/interactions.csv' AS row
CALL (row) {
  MATCH (u:User {userId: toInteger(row.User_ID)})
  MATCH (p:Product {productId: toInteger(row.Product_ID)})
  MERGE (u)-[r:RATED]->(p)
  SET r.rating = toFloat(row.User_Rating)
} IN TRANSACTIONS OF 5000 ROWS;

// --- 4. Verifikasi hasil import ---
// Target: 15.610 node, 76.820 relasi
// (75.000 RATED + 600 MADE_BY + 1.220 CONTAINS).

CALL apoc.meta.stats()
YIELD nodeCount, relCount, labels, relTypesCount
RETURN nodeCount, relCount, labels, relTypesCount;
