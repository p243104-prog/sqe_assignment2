"""
Database Manager for Inventory Management System
Part 9: Refactored with proper transaction support, specific exceptions, and explicit encoding
"""
import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Any, Iterator, Tuple
import bcrypt

from .exceptions import (
    DatabaseError, ConnectionError, QueryError, IntegrityError,
    TransactionError, SKUGenerationError, InsufficientStockError,
    ProductNotFoundError, ReferentialIntegrityError
)
from .dtos import ProductData, ProductUpdateData, SaleData, SaleItemData, StockUpdateData


class DatabaseManager:
    """Manages database connections and operations with proper transaction support"""

    def __init__(self, db_path: str = 'database/inventory.db'):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None
        self._cursor: Optional[sqlite3.Cursor] = None
        self._ensure_database_directory()
        self.connect()
        self.create_tables()
        self.create_default_admin()

    def _ensure_database_directory(self) -> None:
        """Ensure the database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

    def connect(self) -> None:
        """Connect to SQLite database"""
        try:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._cursor = self._conn.cursor()
            # Enable foreign key constraints
            self._cursor.execute('PRAGMA foreign_keys = ON')
        except sqlite3.Error as e:
            raise ConnectionError(f"Failed to connect to database: {e}")

    @property
    def cursor(self) -> Optional[sqlite3.Cursor]:
        """Backward compatibility: expose cursor for legacy code"""
        if self._cursor is None:
            self.connect()
        return self._cursor

    @property
    def conn(self) -> Optional[sqlite3.Connection]:
        """Backward compatibility: expose connection for legacy code"""
        if self._conn is None:
            self.connect()
        return self._conn

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Cursor]:
        """
        Context manager for database transactions.
        Usage:
            with db.transaction() as cursor:
                cursor.execute(...)
                cursor.execute(...)
            # Auto-commits on success, rolls back on exception
        """
        if self._conn is None:
            self.connect()

        # Check if we're already in a transaction
        in_transaction = self._conn.in_transaction

        if not in_transaction:
            self._conn.execute('BEGIN TRANSACTION')

        try:
            yield self._cursor
            if not in_transaction:
                self._conn.commit()
        except sqlite3.IntegrityError as e:
            if not in_transaction:
                self._conn.rollback()
            raise IntegrityError(f"Database integrity error: {e}")
        except sqlite3.Error as e:
            if not in_transaction:
                self._conn.rollback()
            raise TransactionError(f"Transaction failed: {e}")
        except Exception as e:
            if not in_transaction:
                self._conn.rollback()
            raise TransactionError(f"Transaction failed with unexpected error: {e}")

    def execute_query(self, query: str, params: tuple = ()) -> List[sqlite3.Row]:
        """
        Execute a SELECT query and return results.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            List of rows

        Raises:
            QueryError: If query execution fails
        """
        if self._conn is None:
            self.connect()

        try:
            self._cursor.execute(query, params)
            return self._cursor.fetchall()
        except sqlite3.Error as e:
            raise QueryError(f"Error executing query: {e}", query=query, params=params)

    def execute_update(self, query: str, params: tuple = ()) -> Tuple[bool, Optional[int]]:
        """
        Execute an INSERT, UPDATE, or DELETE query.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            Tuple of (success, last_row_id or rows_affected)

        Raises:
            QueryError: If query execution fails
        """
        if self._conn is None:
            self.connect()

        try:
            self._cursor.execute(query, params)
            self._conn.commit()

            if query.strip().upper().startswith('INSERT'):
                return True, self._cursor.lastrowid
            else:
                return True, self._cursor.rowcount
        except sqlite3.IntegrityError as e:
            self._conn.rollback()
            raise IntegrityError(f"Integrity constraint violation: {e}")
        except sqlite3.Error as e:
            self._conn.rollback()
            raise QueryError(f"Error executing update: {e}", query=query, params=params)

    def execute_many(self, query: str, params_list: List[tuple]) -> bool:
        """
        Execute multiple queries with different parameters.

        Args:
            query: SQL query string
            params_list: List of parameter tuples

        Returns:
            True if successful

        Raises:
            QueryError: If query execution fails
        """
        if self._conn is None:
            self.connect()

        try:
            self._cursor.executemany(query, params_list)
            self._conn.commit()
            return True
        except sqlite3.Error as e:
            self._conn.rollback()
            raise QueryError(f"Error executing batch update: {e}", query=query, params=tuple(params_list))

    def close(self) -> None:
        """Close database connection"""
        if self._conn:
            self._conn.close()
            self._conn = None
            self._cursor = None

    def backup_database(self, backup_path: Optional[str] = None) -> str:
        """Create a backup of the database"""
        if backup_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = f'backup/inventory_backup_{timestamp}.db'

        os.makedirs(os.path.dirname(backup_path), exist_ok=True)

        import shutil
        shutil.copy2(self.db_path, backup_path)
        return backup_path

    def restore_database(self, backup_path: str) -> bool:
        """Restore database from backup"""
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_path}")

        self.close()
        import shutil
        shutil.copy2(backup_path, self.db_path)
        self.connect()
        return True

    # --- Schema Creation ---

    def create_tables(self) -> None:
        """Create all necessary database tables"""
        with self.transaction() as cursor:
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('Admin', 'Staff')),
                    email TEXT,
                    phone TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active INTEGER DEFAULT 1
                )
            ''')

            # Categories table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Suppliers table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS suppliers (
                    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    supplier_name TEXT NOT NULL,
                    contact_person TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    outstanding_payment REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Products table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS products (
                    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sku TEXT UNIQUE NOT NULL,
                    product_name TEXT NOT NULL,
                    category_id INTEGER,
                    supplier_id INTEGER,
                    unit_price REAL NOT NULL,
                    selling_price REAL NOT NULL,
                    stock_quantity INTEGER DEFAULT 0,
                    min_stock_level INTEGER DEFAULT 10,
                    barcode TEXT UNIQUE,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories(category_id),
                    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
                )
            ''')

            # Purchases table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchases (
                    purchase_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_number TEXT UNIQUE NOT NULL,
                    supplier_id INTEGER,
                    purchase_date DATE NOT NULL,
                    total_amount REAL NOT NULL,
                    paid_amount REAL DEFAULT 0,
                    payment_status TEXT CHECK(payment_status IN ('Paid', 'Partial', 'Pending')),
                    notes TEXT,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
                    FOREIGN KEY (created_by) REFERENCES users(user_id)
                )
            ''')

            # Purchase Items table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchase_items (
                    purchase_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    purchase_id INTEGER,
                    product_id INTEGER,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    FOREIGN KEY (purchase_id) REFERENCES purchases(purchase_id),
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                )
            ''')

            # Customers table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    loyalty_points INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Sales table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sales (
                    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_number TEXT UNIQUE NOT NULL,
                    customer_id INTEGER,
                    sale_date DATE NOT NULL,
                    subtotal REAL NOT NULL,
                    tax_amount REAL DEFAULT 0,
                    discount_amount REAL DEFAULT 0,
                    total_amount REAL NOT NULL,
                    payment_method TEXT,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
                    FOREIGN KEY (created_by) REFERENCES users(user_id)
                )
            ''')

            # Sale Items table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sale_items (
                    sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sale_id INTEGER,
                    product_id INTEGER,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    FOREIGN KEY (sale_id) REFERENCES sales(sale_id),
                    FOREIGN KEY (product_id) REFERENCES products(product_id)
                )
            ''')

            # Expenses table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS expenses (
                    expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_type TEXT NOT NULL,
                    amount REAL NOT NULL,
                    expense_date DATE NOT NULL,
                    description TEXT,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (created_by) REFERENCES users(user_id)
                )
            ''')

            # System Settings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Stock History table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_history (
                    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER,
                    transaction_type TEXT CHECK(transaction_type IN ('Purchase', 'Sale', 'Adjustment')),
                    quantity_change INTEGER NOT NULL,
                    previous_stock INTEGER NOT NULL,
                    new_stock INTEGER NOT NULL,
                    reference_id INTEGER,
                    notes TEXT,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (product_id) REFERENCES products(product_id),
                    FOREIGN KEY (created_by) REFERENCES users(user_id)
                )
            ''')

            self.initialize_settings()

    def initialize_settings(self) -> None:
        """Initialize default settings"""
        default_settings = {
            'currency': 'INR',
            'tax_rate': '18',
            'discount_enabled': 'true',
            'theme': 'default',
            'low_stock_threshold': '10',
            'company_name': 'My Inventory System',
            'company_address': '',
            'company_phone': '',
            'company_email': ''
        }

        with self.transaction() as cursor:
            for key, value in default_settings.items():
                cursor.execute('''
                    INSERT OR IGNORE INTO settings (setting_key, setting_value)
                    VALUES (?, ?)
                ''', (key, value))

    def create_default_admin(self) -> None:
        """Create default admin user if no users exist"""
        try:
            result = self.execute_query('SELECT COUNT(*) FROM users')
            if result[0][0] == 0:
                password = 'admin123'
                hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
                self.execute_update('''
                    INSERT INTO users (username, password, full_name, role, email)
                    VALUES (?, ?, ?, ?, ?)
                ''', ('admin', hashed_password.decode('utf-8'), 'Administrator', 'Admin', 'admin@inventory.com'))
        except Exception:
            # If table doesn't exist yet, it will be created in create_tables
            pass

    # --- Product Operations ---

    def generate_sku(self) -> str:
        """Generate unique SKU for product with retry logic"""
        import random
        import string

        max_retries = 1000
        for _ in range(max_retries):
            sku = 'SKU-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            result = self.execute_query('SELECT product_id FROM products WHERE sku = ?', (sku,))
            if not result:
                return sku

        raise SKUGenerationError(f"Failed to generate unique SKU after {max_retries} attempts")

    def add_product(self, data: ProductData) -> int:
        """Add a new product using DTO"""
        sku = self.generate_sku()

        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO products (sku, product_name, category_id, supplier_id,
                                    unit_price, selling_price, stock_quantity,
                                    min_stock_level, barcode, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (sku, data.product_name, data.category_id, data.supplier_id,
                 float(data.unit_price), float(data.selling_price),
                 data.stock_quantity, data.min_stock_level, data.barcode, data.description))

            product_id = cursor.lastrowid

            # Record initial stock history if stock > 0
            if data.stock_quantity > 0:
                cursor.execute('''
                    INSERT INTO stock_history (product_id, transaction_type, quantity_change,
                                             previous_stock, new_stock, notes, created_by)
                    VALUES (?, 'Adjustment', ?, 0, ?, 'Initial stock', ?)
                ''', (product_id, data.stock_quantity, data.stock_quantity, None))

        return product_id

    def update_product(self, product_id: int, data: ProductUpdateData) -> bool:
        """Update product information with validated fields"""
        updates = data.to_dict()

        if not updates:
            return False

        # Validate fields against allowed list
        allowed_fields = {'product_name', 'category_id', 'supplier_id', 'unit_price',
                          'selling_price', 'stock_quantity', 'min_stock_level',
                          'barcode', 'description'}

        invalid_fields = set(updates.keys()) - allowed_fields
        if invalid_fields:
            raise ValueError(f"Invalid fields for update: {invalid_fields}")

        # Convert Decimal to float for SQLite
        for key, value in updates.items():
            if isinstance(value, Decimal):
                updates[key] = float(value)

        updates['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        set_clause = ', '.join(f"{k} = ?" for k in updates.keys())
        params = list(updates.values()) + [product_id]

        with self.transaction() as cursor:
            cursor.execute(f"UPDATE products SET {set_clause} WHERE product_id = ?", params)
            return cursor.rowcount > 0

    def delete_product(self, product_id: int) -> bool:
        """Delete a product"""
        with self.transaction() as cursor:
            cursor.execute('DELETE FROM products WHERE product_id = ?', (product_id,))
            return cursor.rowcount > 0

    def get_product_by_id(self, product_id: int) -> Optional[sqlite3.Row]:
        """Get product by ID"""
        result = self.execute_query('''
            SELECT p.*, c.category_name, s.supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.product_id = ?
        ''', (product_id,))
        return result[0] if result else None

    def search_products(self, search_term: str) -> List[sqlite3.Row]:
        """Search products by name, SKU, or barcode"""
        search_pattern = f'%{search_term}%'
        return self.execute_query('''
            SELECT p.*, c.category_name, s.supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.product_name LIKE ? OR p.sku LIKE ? OR p.barcode LIKE ?
            ORDER BY p.product_name
        ''', (search_pattern, search_pattern, search_pattern))

    def get_all_products(self) -> List[sqlite3.Row]:
        """Get all products"""
        return self.execute_query('''
            SELECT p.*, c.category_name, s.supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            ORDER BY p.product_name
        ''')

    def get_low_stock_products(self) -> List[sqlite3.Row]:
        """Get products with stock below minimum level"""
        return self.execute_query('''
            SELECT p.*, c.category_name, s.supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.stock_quantity <= p.min_stock_level
            ORDER BY p.stock_quantity ASC
        ''')

    def get_out_of_stock_products(self) -> List[sqlite3.Row]:
        """Get products that are out of stock"""
        return self.execute_query('''
            SELECT p.*, c.category_name, s.supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.stock_quantity = 0
            ORDER BY p.product_name
        ''')

    def update_stock(self, data: StockUpdateData) -> bool:
        """Update product stock and record history within a transaction"""
        with self.transaction() as cursor:
            # Get current stock with row lock
            cursor.execute('SELECT stock_quantity FROM products WHERE product_id = ?',
                           (data.product_id,))
            result = cursor.fetchone()
            if not result:
                raise ProductNotFoundError(f"Product {data.product_id} not found")

            previous_stock = result['stock_quantity']
            new_stock = previous_stock + data.quantity_change

            if new_stock < 0:
                raise InsufficientStockError(data.product_id, -data.quantity_change, previous_stock)

            # Update stock
            cursor.execute('''
                UPDATE products SET stock_quantity = ?, updated_at = ?
                WHERE product_id = ?
            ''', (new_stock, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), data.product_id))

            # Record history
            cursor.execute('''
                INSERT INTO stock_history (product_id, transaction_type, quantity_change,
                                         previous_stock, new_stock, reference_id, notes, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (data.product_id, data.transaction_type, data.quantity_change,
                 previous_stock, new_stock, data.reference_id, data.notes, data.created_by))

        return True

    def get_stock_history(self, product_id: int) -> List[sqlite3.Row]:
        """Get stock history for a product"""
        return self.execute_query('''
            SELECT sh.*, u.username
            FROM stock_history sh
            LEFT JOIN users u ON sh.created_by = u.user_id
            WHERE sh.product_id = ?
            ORDER BY sh.created_at DESC
        ''', (product_id,))

    # --- User Operations ---

    def authenticate_user(self, username: str, password: str) -> Optional[dict]:
        """Authenticate user with username and password"""
        from .exceptions import AuthenticationError

        result = self.execute_query('''
            SELECT user_id, username, password, full_name, role, is_active
            FROM users
            WHERE username = ?
        ''', (username,))

        if not result:
            return None

        user = result[0]

        if not user['is_active']:
            raise AuthenticationError("Account is deactivated")

        stored_password = user['password']
        if bcrypt.checkpw(password.encode('utf-8'), stored_password.encode('utf-8')):
            return {
                'user_id': user['user_id'],
                'username': user['username'],
                'full_name': user['full_name'],
                'role': user['role']
            }
        return None

    def add_user(self, data: UserData) -> int:
        """Add a new user"""
        hashed_password = bcrypt.hashpw(data.password.encode('utf-8'), bcrypt.gensalt())

        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO users (username, password, full_name, role, email, phone)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (data.username, hashed_password.decode('utf-8'), data.full_name,
                 data.role, data.email, data.phone))
            return cursor.lastrowid

    def update_user(self, user_id: int, data: UserUpdateData) -> bool:
        """Update user information"""
        updates = data.to_dict()

        if not updates:
            return False

        set_clause = ', '.join(f"{k} = ?" for k in updates.keys())
        params = list(updates.values()) + [user_id]

        with self.transaction() as cursor:
            cursor.execute(f"UPDATE users SET {set_clause} WHERE user_id = ?", params)
            return cursor.rowcount > 0

    def change_password(self, user_id: int, new_password: str) -> bool:
        """Change user password"""
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())

        with self.transaction() as cursor:
            cursor.execute('''
                UPDATE users SET password = ? WHERE user_id = ?
            ''', (hashed_password.decode('utf-8'), user_id))
            return cursor.rowcount > 0

    def deactivate_user(self, user_id: int) -> bool:
        """Deactivate a user account"""
        with self.transaction() as cursor:
            cursor.execute('UPDATE users SET is_active = 0 WHERE user_id = ?', (user_id,))
            return cursor.rowcount > 0

    def activate_user(self, user_id: int) -> bool:
        """Activate a user account"""
        with self.transaction() as cursor:
            cursor.execute('UPDATE users SET is_active = 1 WHERE user_id = ?', (user_id,))
            return cursor.rowcount > 0

    def get_all_users(self) -> List[sqlite3.Row]:
        """Get all users"""
        return self.execute_query('''
            SELECT user_id, username, full_name, role, email, phone, is_active, created_at
            FROM users
            ORDER BY created_at DESC
        ''')

    def get_user_by_id(self, user_id: int) -> Optional[sqlite3.Row]:
        """Get user by ID"""
        result = self.execute_query('''
            SELECT user_id, username, full_name, role, email, phone, is_active, created_at
            FROM users
            WHERE user_id = ?
        ''', (user_id,))
        return result[0] if result else None

    # --- Category Operations ---

    def add_category(self, data: CategoryData) -> int:
        """Add a new category"""
        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO categories (category_name, description)
                VALUES (?, ?)
            ''', (data.category_name, data.description))
            return cursor.lastrowid

    def update_category(self, category_id: int, data: CategoryData) -> bool:
        """Update category"""
        with self.transaction() as cursor:
            cursor.execute('''
                UPDATE categories SET category_name = ?, description = ?
                WHERE category_id = ?
            ''', (data.category_name, data.description, category_id))
            return cursor.rowcount > 0

    def delete_category(self, category_id: int) -> bool:
        """Delete category"""
        with self.transaction() as cursor:
            cursor.execute('DELETE FROM categories WHERE category_id = ?', (category_id,))
            return cursor.rowcount > 0

    def get_all_categories(self) -> List[sqlite3.Row]:
        """Get all categories"""
        return self.execute_query('SELECT * FROM categories ORDER BY category_name')

    def get_category_by_id(self, category_id: int) -> Optional[sqlite3.Row]:
        """Get category by ID"""
        result = self.execute_query('SELECT * FROM categories WHERE category_id = ?', (category_id,))
        return result[0] if result else None

    # --- Supplier Operations ---

    def add_supplier(self, data: SupplierData) -> int:
        """Add a new supplier"""
        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO suppliers (supplier_name, contact_person, phone, email, address)
                VALUES (?, ?, ?, ?, ?)
            ''', (data.supplier_name, data.contact_person, data.phone, data.email, data.address))
            return cursor.lastrowid

    def update_supplier(self, supplier_id: int, data: SupplierData) -> bool:
        """Update supplier"""
        with self.transaction() as cursor:
            cursor.execute('''
                UPDATE suppliers SET supplier_name = ?, contact_person = ?, phone = ?, email = ?, address = ?
                WHERE supplier_id = ?
            ''', (data.supplier_name, data.contact_person, data.phone, data.email, data.address, supplier_id))
            return cursor.rowcount > 0

    def delete_supplier(self, supplier_id: int) -> bool:
        """Delete supplier"""
        with self.transaction() as cursor:
            cursor.execute('DELETE FROM suppliers WHERE supplier_id = ?', (supplier_id,))
            return cursor.rowcount > 0

    def get_all_suppliers(self) -> List[sqlite3.Row]:
        """Get all suppliers"""
        return self.execute_query('SELECT * FROM suppliers ORDER BY supplier_name')

    def get_supplier_by_id(self, supplier_id: int) -> Optional[sqlite3.Row]:
        """Get supplier by ID"""
        result = self.execute_query('SELECT * FROM suppliers WHERE supplier_id = ?', (supplier_id,))
        return result[0] if result else None

    # --- Customer Operations ---

    def add_customer(self, data: CustomerData) -> int:
        """Add a new customer"""
        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO customers (customer_name, phone, email, address)
                VALUES (?, ?, ?, ?)
            ''', (data.customer_name, data.phone, data.email, data.address))
            return cursor.lastrowid

    def get_all_customers(self) -> List[sqlite3.Row]:
        """Get all customers"""
        return self.execute_query('SELECT * FROM customers ORDER BY customer_name')

    def get_customer_by_id(self, customer_id: int) -> Optional[sqlite3.Row]:
        """Get customer by ID"""
        result = self.execute_query('SELECT * FROM customers WHERE customer_id = ?', (customer_id,))
        return result[0] if result else None

    # --- Sales Operations ---

    def generate_invoice_number(self) -> str:
        """Generate unique sales invoice number"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        return f'INV-{timestamp}'

    def add_sale(self, data: SaleData) -> int:
        """Add a new sale with full transaction support"""
        from decimal import Decimal

        # Calculate totals using Decimal for precision
        subtotal = sum(item.total_price for item in data.items)
        tax_amount = (subtotal * data.tax_rate) / Decimal('100')
        total_amount = subtotal + tax_amount - data.discount_amount

        with self.transaction() as cursor:
            # Generate invoice number
            invoice_number = self.generate_invoice_number()

            # Insert sale
            cursor.execute('''
                INSERT INTO sales (invoice_number, customer_id, sale_date, subtotal,
                                 tax_amount, discount_amount, total_amount,
                                 payment_method, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (invoice_number, data.customer_id, data.sale_date.isoformat(),
                 float(subtotal), float(tax_amount), float(data.discount_amount),
                 float(total_amount), data.payment_method, data.created_by))

            sale_id = cursor.lastrowid

            # Insert sale items and update stock
            for item in data.items:
                item_total = item.total_price

                # Check stock availability
                cursor.execute('''
                    SELECT stock_quantity FROM products WHERE product_id = ?
                ''', (item.product_id,))

                product = cursor.fetchone()
                if not product:
                    raise ReferentialIntegrityError(f"Product {item.product_id} not found")
                if product['stock_quantity'] < item.quantity:
                    raise InsufficientStockError(item.product_id, item.quantity, product['stock_quantity'])

                cursor.execute('''
                    INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?)
                ''', (sale_id, item.product_id, item.quantity, float(item.unit_price), float(item_total)))

                # Update product stock
                cursor.execute('''
                    UPDATE products SET stock_quantity = stock_quantity - ?
                    WHERE product_id = ?
                ''', (item.quantity, item.product_id))

                # Record stock history
                cursor.execute('''
                    SELECT stock_quantity FROM products WHERE product_id = ?
                ''', (item.product_id,))
                new_stock = cursor.fetchone()['stock_quantity']

                cursor.execute('''
                    INSERT INTO stock_history (product_id, transaction_type, quantity_change,
                                             previous_stock, new_stock, reference_id, created_by)
                    VALUES (?, 'Sale', ?, ?, ?, ?, ?)
                ''', (item.product_id, -item.quantity, new_stock + item.quantity, new_stock, sale_id, data.created_by))

            # Update customer loyalty points if customer exists
            if data.customer_id:
                points = int(total_amount / Decimal('100'))  # 1 point per 100 currency
                cursor.execute('''
                    UPDATE customers SET loyalty_points = loyalty_points + ?
                    WHERE customer_id = ?
                ''', (points, data.customer_id))

        return sale_id

    def get_sale_by_id(self, sale_id: int) -> Optional[sqlite3.Row]:
        """Get sale details"""
        result = self.execute_query('''
            SELECT s.*, c.customer_name, u.username as created_by_name
            FROM sales s
            LEFT JOIN customers c ON s.customer_id = c.customer_id
            LEFT JOIN users u ON s.created_by = u.user_id
            WHERE s.sale_id = ?
        ''', (sale_id,))
        return result[0] if result else None

    def get_sale_items(self, sale_id: int) -> List[sqlite3.Row]:
        """Get items in a sale"""
        return self.execute_query('''
            SELECT si.*, p.product_name, p.sku
            FROM sale_items si
            JOIN products p ON si.product_id = p.product_id
            WHERE si.sale_id = ?
        ''', (sale_id,))

    def get_all_sales(self) -> List[sqlite3.Row]:
        """Get all sales"""
        return self.execute_query('''
            SELECT s.*, c.customer_name, u.username as created_by_name
            FROM sales s
            LEFT JOIN customers c ON s.customer_id = c.customer_id
            LEFT JOIN users u ON s.created_by = u.user_id
            ORDER BY s.sale_date DESC
        ''')

    def get_sales_by_date_range(self, start_date: date, end_date: date) -> List[sqlite3.Row]:
        """Get sales within a date range"""
        return self.execute_query('''
            SELECT s.*, c.customer_name, u.username as created_by_name
            FROM sales s
            LEFT JOIN customers c ON s.customer_id = c.customer_id
            LEFT JOIN users u ON s.created_by = u.user_id
            WHERE s.sale_date BETWEEN ? AND ?
            ORDER BY s.sale_date DESC
        ''', (start_date.isoformat(), end_date.isoformat()))

    # --- Purchase Operations ---

    def add_purchase(self, data: PurchaseData) -> int:
        """Add a new purchase with full transaction support"""
        from decimal import Decimal

        total_amount = sum(item.total_price for item in data.items)

        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO purchases (invoice_number, supplier_id, purchase_date, total_amount,
                                     paid_amount, payment_status, notes, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (data.invoice_number, data.supplier_id, data.purchase_date.isoformat(),
                 float(total_amount), float(data.paid_amount), data.payment_status, data.notes, data.created_by))

            purchase_id = cursor.lastrowid

            for item in data.items:
                item_total = item.total_price

                cursor.execute('''
                    INSERT INTO purchase_items (purchase_id, product_id, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?)
                ''', (purchase_id, item.product_id, item.quantity, float(item.unit_price), float(item_total)))

                # Update product stock
                cursor.execute('''
                    UPDATE products SET stock_quantity = stock_quantity + ?
                    WHERE product_id = ?
                ''', (item.quantity, item.product_id))

                # Record stock history
                cursor.execute('''
                    SELECT stock_quantity FROM products WHERE product_id = ?
                ''', (item.product_id,))
                new_stock = cursor.fetchone()['stock_quantity']

                cursor.execute('''
                    INSERT INTO stock_history (product_id, transaction_type, quantity_change,
                                             previous_stock, new_stock, reference_id, created_by)
                    VALUES (?, 'Purchase', ?, ?, ?, ?, ?)
                ''', (item.product_id, item.quantity, new_stock - item.quantity, new_stock, purchase_id, data.created_by))

            # Update supplier outstanding payment
            outstanding = float(total_amount) - float(data.paid_amount)
            cursor.execute('''
                UPDATE suppliers SET outstanding_payment = outstanding_payment + ?
                WHERE supplier_id = ?
            ''', (outstanding, data.supplier_id))

        return purchase_id

    # --- Expense Operations ---

    def add_expense(self, data: ExpenseData) -> int:
        """Add a new expense"""
        with self.transaction() as cursor:
            cursor.execute('''
                INSERT INTO expenses (expense_type, amount, expense_date, description, created_by)
                VALUES (?, ?, ?, ?, ?)
            ''', (data.expense_type, float(data.amount), data.expense_date.isoformat(),
                 data.description, data.created_by))
            return cursor.lastrowid

    def get_all_expenses(self) -> List[sqlite3.Row]:
        """Get all expenses"""
        return self.execute_query('''
            SELECT e.*, u.username as created_by_name
            FROM expenses e
            LEFT JOIN users u ON e.created_by = u.user_id
            ORDER BY e.expense_date DESC
        ''')

    # --- Settings Operations ---

    def get_setting(self, key: str) -> Optional[str]:
        """Get a setting value"""
        result = self.execute_query('SELECT setting_value FROM settings WHERE setting_key = ?', (key,))
        return result[0]['setting_value'] if result else None

    def set_setting(self, key: str, value: str) -> bool:
        """Set a setting value"""
        with self.transaction() as cursor:
            cursor.execute('''
                INSERT OR REPLACE INTO settings (setting_key, setting_value, updated_at)
                VALUES (?, ?, ?)
            ''', (key, value, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            return cursor.rowcount > 0

    def get_all_settings(self) -> List[sqlite3.Row]:
        """Get all settings"""
        return self.execute_query('SELECT * FROM settings')

    # --- Reports ---

    def get_sales_report(self, start_date: date, end_date: date) -> dict:
        """Get sales summary report"""
        sales = self.get_sales_by_date_range(start_date, end_date)

        total_sales = len(sales)
        total_revenue = sum(row['total_amount'] for row in sales)
        total_tax = sum(row['tax_amount'] for row in sales)
        total_discount = sum(row['discount_amount'] for row in sales)

        return {
            'period': f"{start_date} to {end_date}",
            'total_sales': total_sales,
            'total_revenue': total_revenue,
            'total_tax': total_tax,
            'total_discount': total_discount,
            'net_revenue': total_revenue - total_discount
        }

    def get_inventory_value(self) -> Decimal:
        """Calculate total inventory value"""
        from decimal import Decimal
        result = self.execute_query('SELECT SUM(unit_price * stock_quantity) as total_value FROM products')
        value = result[0]['total_value'] if result and result[0]['total_value'] else 0
        return Decimal(str(value))

    def get_low_stock_report(self) -> List[sqlite3.Row]:
        """Get low stock report"""
        return self.get_low_stock_products()


# Import Decimal for type hints
from decimal import Decimal


# Singleton instance
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Get or create the database manager singleton"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager