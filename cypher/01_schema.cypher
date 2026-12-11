// ============================================================
// 01 — SKEMA, CONSTRAINT, DAN INDEX
// Jalankan sekali sebelum import. Semua perintah idempotent.
// ============================================================

// --- Constraint keunikan key node ---

CREATE CONSTRAINT user_id_unique IF NOT EXISTS
FOR (u:User) REQUIRE u.userId IS UNIQUE;

CREATE CONSTRAINT product_id_unique IF NOT EXISTS
FOR (p:Product) REQUIRE p.productId IS UNIQUE;

CREATE CONSTRAINT ingredient_name_unique IF NOT EXISTS
FOR (i:Ingredient) REQUIRE i.name IS UNIQUE;

CREATE CONSTRAINT brand_name_unique IF NOT EXISTS
FOR (b:Brand) REQUIRE b.name IS UNIQUE;

// --- Index properti untuk filter eksplorasi ---

CREATE INDEX user_skin_type IF NOT EXISTS
FOR (u:User) ON (u.skinType);

CREATE INDEX user_budget_level IF NOT EXISTS
FOR (u:User) ON (u.budgetLevel);

CREATE INDEX user_diet IF NOT EXISTS
FOR (u:User) ON (u.diet);

CREATE INDEX user_hormonal_status IF NOT EXISTS
FOR (u:User) ON (u.hormonalStatus);

CREATE INDEX user_climate IF NOT EXISTS
FOR (u:User) ON (u.climate);

CREATE INDEX product_price IF NOT EXISTS
FOR (p:Product) ON (p.price);

CREATE INDEX rated_rating IF NOT EXISTS
FOR ()-[r:RATED]-() ON (r.rating);

// --- Verifikasi ---

SHOW CONSTRAINTS
YIELD name, type, labelsOrTypes, properties;

SHOW INDEXES
YIELD name, type, labelsOrTypes, properties, state
WHERE state = 'ONLINE';
