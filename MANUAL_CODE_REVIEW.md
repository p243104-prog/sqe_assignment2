# Part 7: Manual Code Review Findings

**Date:** 2025-11-30  
**Project:** Inventory Management System  
**Reviewer:** Static Analysis Assignment

---

## Manual Review Methodology

- Read through core modules: models, controllers, database, views
- Focus on: business logic correctness, security, data integrity, API design
- Identify issues **not caught by Pylint** (false negatives) and **caught but under-reported**

---

## Issues NOT Caught by Pylint (False Negatives)

### M1: SQL Injection Vulnerability in Dynamic Query Construction
**Files:** `src/models/product.py:62`, `src/models/user.py:75`, `src/models/category.py`, etc.
**Severity:** **CRITICAL** (Security)
**CWE:** CWE-89

**Code Evidence:**
```python
# src/models/product.py:62
updates.append(f"{field} = ?")  # field from user input!
params.append(value)
# ...
query = f"UPDATE products SET {', '.join(updates)} WHERE product_id = ?"

# src/models/user.py:75
query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
```

**Why Pylint Misses It:** 
- Uses parameterized queries for VALUES (correct)
- But column names (`field`) come from `kwargs.keys()` - user-controlled!
- Pylint doesn't analyze string interpolation in SQL context

**Attack Vector:** 
```python
# Attacker controls field name via API
update_product(product_id, **{"product_name = 'hacked'; --": "value"})
# Generates: UPDATE products SET product_name = 'hacked'; -- = ? WHERE...
```

**Fix:** Validate field names against allowlist (already partially done in product.py but not user.py).

---

### M2: Race Condition in SKU Generation
**File:** `src/models/product.py:14-20`
**Severity:** **HIGH** (Data Integrity)
**CWE:** CWE-362

**Code Evidence:**
```python
def generate_sku(self):
    while True:
        sku = 'SKU-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        self.db.cursor.execute('SELECT product_id FROM products WHERE sku = ?', (sku,))
        if not self.db.cursor.fetchone():
            return sku
```

**Why Pylint Misses It:**
- No syntactic issue - valid Python
- Concurrency bug requires runtime analysis
- Pylint doesn't model database transaction isolation

**Problem:** 
1. Thread A generates SKU "SKU-ABC12345", checks DB - not found
2. Thread B generates SAME SKU (birthday paradox: 36^8 ≈ 2.8T, but with many products...)
3. Thread A inserts, Thread B inserts → **Duplicate SKU** (UNIQUE constraint violation)

**Fix:** Use database-generated UUID or `INSERT OR IGNORE` with retry, or `UNIQUE` constraint + catch `IntegrityError`.

---

### M3: Password Hash Stored as String Without Verification
**File:** `src/models/user.py:41, 87`
**Severity:** **HIGH** (Security)
**CWE:** CWE-259

**Code Evidence:**
```python
# Line 41: Storing hash
hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
self.db.cursor.execute('INSERT INTO users ... VALUES (?, ?, ...)', 
    (username, hashed_password.decode('utf-8'), ...))

# Line 87: Changing password
hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
self.db.cursor.execute('UPDATE users SET password = ? WHERE user_id = ?', 
    (hashed_password.decode('utf-8'), user_id))
```

**Why Pylint Misses It:**
- bcrypt usage is correct
- But: **No verification that stored hash is actually bcrypt!**
- Legacy passwords or manual DB inserts could store plaintext
- `authenticate_user` assumes bcrypt format without checking

**Attack Vector:** If DB compromised and hash replaced with known hash, auth bypass.

**Fix:** Add hash format validation (bcrypt hashes start with `$2b$`, `$2a$`, `$2y$`).

---

### M4: No Transaction Boundaries for Multi-Table Operations
**Files:** `src/models/sales.py`, `src/models/purchase.py`, `src/models/product.py:159-195`
**Severity:** **HIGH** (Data Integrity)
**CWE:** CWE-683

**Code Evidence:**
```python
# src/models/sales.py: create_sale()
# Does: INSERT sale → INSERT sale_items (loop) → UPDATE product stock (loop)
# NO explicit transaction - relies on autocommit!

# src/models/product.py: update_stock()
# UPDATE products → INSERT stock_history
# Has rollback() but only on exception!
```

**Why Pylint Misses It:**
- Valid Python syntax
- Transaction management is semantic, not syntactic
- Pylint doesn't understand SQLite transaction semantics

**Problem:** 
- Partial failure leaves DB in inconsistent state
- `sale` created but `sale_items` failed → orphan sale
- Stock updated but history failed → audit gap

**Fix:** Use explicit `BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK` or context manager.

---

### M5: Floating Point Arithmetic for Financial Calculations
**Files:** `src/models/sales.py`, `src/models/purchase.py`, `src/models/reports.py`
**Severity:** **MEDIUM** (Correctness)
**CWE:** CWE-682

**Code Evidence:**
```python
# src/models/sales.py:16
def create_sale(self, ..., total_amount, discount=0, tax=0):
    # total_amount, discount, tax are float
    subtotal = sum(item['quantity'] * item['unit_price'] for item in items)
    tax_amount = subtotal * tax / 100
    discount_amount = subtotal * discount / 100
    final_total = subtotal + tax_amount - discount_amount
    # ... stored as REAL in SQLite
```

**Why Pylint Misses It:**
- Float arithmetic is valid Python
- Pylint doesn't know domain (financial) requires decimal

**Problem:** 
```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 19.99 * 3
59.970000000000006
```
Cents drift accumulates → reconciliation nightmares.

**Fix:** Use `decimal.Decimal` for all monetary values.

---

### M6: No Input Validation on Critical Fields
**Files:** Multiple model `add_*` methods
**Severity:** **MEDIUM** (Security/Data Quality)
**CWE:** CWE-20

**Code Evidence:**
```python
# src/models/product.py:22 - add_product
# No validation of: negative prices, negative stock, SQL chars in name

# src/models/user.py:38 - add_user  
# No validation of: username uniqueness (DB constraint only), password strength
# email format not validated (helpers.py has validate_email but not used!)

# src/models/category.py:18 - add_category
# No validation of: name length, uniqueness, special chars
```

**Why Pylint Misses It:**
- Validation is semantic business logic
- Pylint only checks syntax/style

**Fix:** Use `utils/helpers.py` validation functions consistently.

---

## Issues Caught by Pylint But Under-Reported

### M7: God Class - ProductManager Does Too Much
**File:** `src/models/product.py` (211 lines, 12 methods)
**Pylint:** R0902 (too-many-instance-attributes: 1), not triggered for methods
**Severity:** **MEDIUM** (Design)

**Responsibilities:**
- SKU generation
- CRUD operations
- Search (3 variants)
- Stock management (update, history, low-stock, out-of-stock)
- Barcode handling

**Why Under-Reported:** Pylint checks instance attributes (1: `self.db`), not method count or cohesion.

---

### M8: Inconsistent Error Return Patterns
**Files:** All model files
**Pylint:** No specific code
**Severity:** **MEDIUM** (API Design)

**Patterns Found:**
```python
# Pattern 1: Return None on error
def get_product_by_id(self, product_id):
    try: ... except Exception: return None

# Pattern 2: Return False on error
def add_product(self, ...): ... except Exception: return False

# Pattern 3: Return empty list on error
def search_products(self, ...): ... except Exception: return []

# Pattern 4: Return tuple (success, message) - controllers only
def create_product(self, ...): return False, "Product name is required"
```

**Why Under-Reported:** No Pylint rule for API consistency.

---

### M9: Hardcoded Magic Values
**Files:** Multiple
**Pylint:** No specific code (not "magic-value" in default config)
**Severity:** **LOW** (Maintainability)

**Examples:**
```python
# src/models/product.py:23
min_stock_level=10  # Why 10?

# src/models/user.py:41
bcrypt.gensalt()  # Default rounds=12, not configurable

# src/views/login_view.py:54
"Default credentials: admin / admin123"  # Hardcoded default password!

# src/utils/data_utils.py:43
days=30  # Default date range
```

---

## Summary: 9 Manual Findings

| ID | Issue | Caught by Pylint? | Severity | Category |
|----|-------|-------------------|----------|----------|
| M1 | SQL Injection via column names | **No** | Critical | Security |
| M2 | Race condition in SKU generation | **No** | High | Concurrency |
| M3 | No hash format verification | **No** | High | Security |
| M4 | Missing transaction boundaries | **No** | High | Data Integrity |
| M5 | Float for financial calculations | **No** | Medium | Correctness |
| M6 | Missing input validation | **No** | Medium | Security/Quality |
| M7 | God class (ProductManager) | Partial (R0902) | Medium | Design |
| M8 | Inconsistent error return patterns | **No** | Medium | API Design |
| M9 | Hardcoded magic values | **No** | Low | Maintainability |

---

## Requirement Check

✅ **5+ issues found:** 9 issues  
✅ **2+ NOT caught by Pylint:** M1-M6 (6 issues)  
✅ **Security issues identified:** M1, M3, M6  
✅ **Data integrity issues identified:** M2, M4, M5  
✅ **Design issues identified:** M7, M8, M9

---

## Recommendations Priority

1. **Immediate (Security):** M1 (SQLi), M3 (hash verification)
2. **High (Data Integrity):** M2 (race), M4 (transactions), M5 (decimal)
3. **Medium (Quality):** M6 (validation), M7 (decompose), M8 (unify errors)
4. **Low (Maintenance):** M9 (constants)