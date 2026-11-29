# Pylint Baseline Report - Inventory Management System

**Date:** 2025-11-30  
**Pylint Version:** 4.1.5  
**Python Version:** 3.14.8  
**Project:** Inventory Management System

## 1. Executive Summary

| Metric | Value |
|--------|-------|
| **Overall Score** | **5.14/10** |
| **Total Issues** | **1,409** |
| **Modules Analyzed** | 55 |
| **Lines of Code** | ~12,000+ |

### Issue Distribution by Category

| Category | Count | Percentage |
|----------|-------|------------|
| Convention (C) | 1,113 | 79.0% |
| Refactor (R) | 72 | 5.1% |
| Warning (W) | 152 | 10.8% |
| Error (E) | 72 | 5.1% |

---

## 2. Top Issue Types (All Modules)

| Issue Type | Count | Category | Description |
|------------|-------|----------|-------------|
| trailing-whitespace | ~950+ | Convention | Trailing whitespace at end of lines |
| broad-exception-caught | 79 | Warning | Catching generic `Exception` |
| import-error | 32 | Error | Unable to import module |
| no-name-in-module | 32 | Error | Module not found |
| import-outside-toplevel | 30 | Convention | Import not at top level |
| missing-class-docstring | 29 | Convention | Missing class docstrings |
| line-too-long | 52 | Convention | Lines exceeding 100 chars |
| unused-import | 41 | Warning | Imported but unused |
| wrong-import-order | 16 | Convention | Import ordering violations |
| too-many-arguments | 15 | Refactor | Functions with >5 parameters |
| too-many-positional-arguments | 15 | Refactor | Same as above |
| too-few-public-methods | 9 | Refactor | Classes with <2 public methods |
| duplicate-code | 9 | Refactor | Copy-paste code blocks |

---

## 3. Worst Files by Issue Count (Project Modules Only)

| File | Issues | Primary Issues |
|------|--------|----------------|
| `test_system.py` | 108 | trailing-whitespace (95+), line-too-long |
| `src/views/products_view.py` | 84 | trailing-whitespace, broad-exception-caught |
| `views/products_view.py` | 72 | trailing-whitespace (duplicate structure) |
| `views/reports_view.py` | 59 | trailing-whitespace |
| `views/sales_view.py` | 53 | trailing-whitespace |
| `views/purchases_view.py` | 52 | trailing-whitespace |
| `views/categories_view.py` | 51 | trailing-whitespace |
| `views/suppliers_view.py` | 48 | trailing-whitespace |
| `src/views/main_view.py` | 48 | trailing-whitespace, import-error |
| `tests/test_system.py` | 46 | trailing-whitespace |
| `src/models/product.py` | 40 | broad-exception-caught, trailing-whitespace |
| `demo.py` | 40 | import-error, trailing-whitespace |
| `src/views/dashboard_view.py` | 39 | trailing-whitespace, import-error |
| `views/dashboard_view.py` | 37 | trailing-whitespace (duplicate structure) |
| `src/models/purchase.py` | 36 | trailing-whitespace, broad-exception-caught |
| `views/main_window.py` | 33 | trailing-whitespace |
| `src/utils/data_utils.py` | 32 | import-error (pandas), trailing-whitespace |
| `src/models/reports.py` | 32 | trailing-whitespace |
| `src/models/sales.py` | 31 | too-many-arguments, broad-exception-caught |

---

## 4. Structural Issues Identified

### 4.1 Dual Package Structure (Major Structural Problem)
The project has **two parallel module hierarchies**:
- `src/models/`, `src/views/`, `src/utils/`, `controllers/`
- `models/`, `views/`, `utils/` (root level)

This causes:
- 32 `import-error` and 32 `no-name-in-module` issues
- 30 `import-outside-toplevel` violations
- Confusion about which module is canonical
- Duplicate code maintenance burden

### 4.2 Trailing Whitespace Epidemic
- **~950+ instances** across nearly all files
- Purely cosmetic but inflates issue count dramatically
- Indicates lack of editor configuration (.editorconfig) or pre-commit hooks

### 4.3 Exception Handling Anti-patterns
- **79 `broad-exception-caught`**: Almost all `try/except` blocks catch generic `Exception`
- **7 `bare-except`**: Empty `except:` clauses (e.g., in `src/models/settings.py`)
- **1 `broad-exception-raised`**: Raising generic `Exception` in `src/models/sales.py:53`

### 4.4 Missing Dependencies
- `pandas` not installed (causes import-error in `src/utils/data_utils.py`)
- `barcode` not installed initially (now fixed)
- `bcrypt` not installed initially (now fixed)

### 4.5 API Design Issues
- **15 functions with too-many-arguments** (>5 parameters)
- Methods like `add_product()`, `add_user()`, `add_sale()` have 7-10 parameters
- Violates Single Responsibility Principle and makes testing difficult

### 4.6 Missing Documentation
- **29 missing class docstrings** across models and utilities
- **3 missing function docstrings**
- Several modules have empty or placeholder docstrings

---

## 5. Modules with Highest Error Density

| Module | Errors/100 Lines | Primary Error Types |
|--------|------------------|---------------------|
| `demo.py` | 26.3% | import-error, trailing-whitespace |
| `src/views/main_view.py` | 19.7% | import-error, import-outside-toplevel |
| `src/views/products_view.py` | 13.9% | import-error, broad-exception-caught |
| `main.py` | 6.9% | import-error, trailing-whitespace |

---

## 6. Key Refactoring Priorities

### Priority 1: Structural (High Impact)
1. **Consolidate dual package structure** - Choose `src/` or root level, eliminate duplicate
2. **Fix import system** - Configure PYTHONPATH or use proper package structure
3. **Remove trailing whitespace** - Automated fix with `autopep8` or editor config

### Priority 2: Code Quality (Medium Impact)
4. **Exception handling** - Replace generic `except Exception` with specific exceptions
5. **Function signatures** - Refactor methods with >5 parameters using dataclasses/dicts
6. **Add missing docstrings** - Especially for public APIs

### Priority 3: Configuration (Low Impact, Quick Wins)
7. **Create `.pylintrc`** - Configure line-length, disable noisy checks
8. **Add `.editorconfig`** - Prevent trailing whitespace
9. **Add pre-commit hooks** - Enforce style on commit

---

## 7. Test Verification Baseline

All existing tests pass:
```
tests/test_system.py: 8 passed
test_system.py: 7 passed (with 7 warnings about return values)
```

Tests cover:
- Database creation
- User authentication
- CRUD operations (categories, suppliers, products, customers)
- Sales/Purchases
- Reports
- Validation

---

## 8. Next Steps for Assignment

1. **Part 4**: Classify findings into meaningful quality categories
2. **Part 5**: Select 10 significant findings across 5+ quality problem types
3. **Part 6**: Classify findings as A/B/C with justification
4. **Part 7**: Manual code review (find 5+ issues, 2+ not caught by Pylint)
5. **Part 8**: Create `.pylintrc` with 3+ rule justifications
6. **Part 9**: Refactor 5+ significant problems (3+ structural)
7. **Part 10**: Test verification after refactoring
8. **Part 11**: Re-run Pylint, compare metrics
9. **Part 12**: Critical discussion

---

*Baseline captured using: `python -m pylint --rcfile=/dev/null src/ tests/ utils/ main.py demo.py test_system.py controllers/ database/ models/ views/ --reports=yes`*