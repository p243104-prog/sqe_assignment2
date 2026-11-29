"""
Product Controller
Handles product-related business logic
Part 9: Refactored to use new DatabaseManager with specific exceptions and DTOs
"""

from src.models.database import DatabaseManager, get_db_manager
from src.models.dtos import ProductData, ProductUpdateData, CategoryData, SupplierData
from src.models.exceptions import (
    ValidationError, RequiredFieldError, InvalidFieldError,
    DuplicateValueError, ReferentialIntegrityError, InsufficientStockError,
    ProductNotFoundError, InventoryError
)
from decimal import Decimal, InvalidOperation


class ProductController:
    """Controller for product operations"""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db or get_db_manager()

    def get_all_products(self) -> list:
        """Get all products"""
        try:
            return self.db.get_all_products()
        except InventoryError:
            return []

    def get_product(self, product_id: int):
        """Get product by ID"""
        try:
            return self.db.get_product_by_id(product_id)
        except InventoryError:
            return None

    def search_products(self, search_term: str) -> list:
        """Search products"""
        try:
            return self.db.search_products(search_term)
        except InventoryError:
            return []

    def create_product(self, product_name: str, category_id: int, supplier_id: int,
                       description: str, unit_price: float, selling_price: float,
                       quantity_in_stock: int, reorder_level: int,
                       barcode: Optional[str] = None) -> Tuple[bool, Any]:
        """Create a new product with validation"""
        # Validate inputs
        if not product_name or not product_name.strip():
            return False, "Product name is required"

        try:
            unit_price_decimal = Decimal(str(unit_price))
            selling_price_decimal = Decimal(str(selling_price))
        except (InvalidOperation, ValueError):
            return False, "Invalid price format"

        if unit_price_decimal < 0:
            return False, "Unit price cannot be negative"
        if selling_price_decimal < 0:
            return False, "Selling price cannot be negative"

        if quantity_in_stock < 0:
            return False, "Quantity cannot be negative"

        if reorder_level < 0:
            return False, "Reorder level cannot be negative"

        # Validate category exists
        if category_id:
            category = self.db.get_category_by_id(category_id)
            if not category:
                return False, "Invalid category selected"

        # Validate supplier exists
        if supplier_id:
            supplier = self.db.get_supplier_by_id(supplier_id)
            if not supplier:
                return False, "Invalid supplier selected"

        try:
            data = ProductData(
                product_name=product_name.strip(),
                category_id=category_id if category_id else None,
                supplier_id=supplier_id if supplier_id else None,
                unit_price=unit_price_decimal,
                selling_price=selling_price_decimal,
                stock_quantity=quantity_in_stock,
                min_stock_level=reorder_level,
                barcode=barcode.strip() if barcode else None,
                description=description.strip() if description else None
            )
            product_id = self.db.add_product(data)
            return True, {"product_id": product_id, "product_name": data.product_name}
        except DuplicateValueError as e:
            if 'sku' in str(e).lower():
                return False, "Generated SKU conflict, please try again"
            return False, "Duplicate value error: " + str(e)
        except ReferentialIntegrityError as e:
            return False, str(e)
        except InventoryError as e:
            return False, f"Failed to create product: {e}"

    def update_product(self, product_id: int, product_name: str, category_id: int,
                       supplier_id: int, description: str, unit_price: float,
                       selling_price: float, quantity_in_stock: int,
                       reorder_level: int, barcode: Optional[str] = None) -> Tuple[bool, str]:
        """Update product with validation"""
        # Validate inputs
        if not product_name or not product_name.strip():
            return False, "Product name is required"

        try:
            unit_price_decimal = Decimal(str(unit_price))
            selling_price_decimal = Decimal(str(selling_price))
        except (InvalidOperation, ValueError):
            return False, "Invalid price format"

        if unit_price_decimal < 0:
            return False, "Unit price cannot be negative"
        if selling_price_decimal < 0:
            return False, "Selling price cannot be negative"

        if quantity_in_stock < 0:
            return False, "Quantity cannot be negative"

        if reorder_level < 0:
            return False, "Reorder level cannot be negative"

        # Validate category exists
        if category_id:
            category = self.db.get_category_by_id(category_id)
            if not category:
                return False, "Invalid category selected"

        # Validate supplier exists
        if supplier_id:
            supplier = self.db.get_supplier_by_id(supplier_id)
            if not supplier:
                return False, "Invalid supplier selected"

        try:
            data = ProductUpdateData(
                product_name=product_name.strip(),
                category_id=category_id if category_id else None,
                supplier_id=supplier_id if supplier_id else None,
                unit_price=unit_price_decimal,
                selling_price=selling_price_decimal,
                stock_quantity=quantity_in_stock,
                min_stock_level=reorder_level,
                barcode=barcode.strip() if barcode else None,
                description=description.strip() if description else None
            )
            success = self.db.update_product(product_id, data)
            if success:
                return True, "Product updated successfully"
            return False, "Product not found"
        except InventoryError as e:
            return False, f"Failed to update product: {e}"

    def delete_product(self, product_id: int) -> Tuple[bool, str]:
        """Delete product"""
        try:
            success = self.db.delete_product(product_id)
            if success:
                return True, "Product deleted successfully"
            return False, "Product not found"
        except ReferentialIntegrityError:
            return False, "Cannot delete product: referenced by sales or purchases"
        except InventoryError as e:
            return False, f"Failed to delete product: {e}"

    def get_low_stock_products(self) -> list:
        """Get products with low stock"""
        try:
            return self.db.get_low_stock_products()
        except InventoryError:
            return []

    def get_categories(self) -> list:
        """Get all categories"""
        try:
            return self.db.get_all_categories()
        except InventoryError:
            return []

    def get_suppliers(self) -> list:
        """Get all suppliers"""
        try:
            return self.db.get_all_suppliers()
        except InventoryError:
            return []

    # --- Category Operations ---

    def create_category(self, category_name: str, description: Optional[str] = None) -> Tuple[bool, Any]:
        """Create a new category"""
        if not category_name or not category_name.strip():
            return False, "Category name is required"

        try:
            data = CategoryData(
                category_name=category_name.strip(),
                description=description.strip() if description else None
            )
            category_id = self.db.add_category(data)
            return True, {"category_id": category_id, "category_name": data.category_name}
        except DuplicateValueError:
            return False, "Category name already exists"
        except InventoryError as e:
            return False, f"Failed to create category: {e}"

    def update_category(self, category_id: int, category_name: str, description: Optional[str] = None) -> Tuple[bool, str]:
        """Update category"""
        if not category_name or not category_name.strip():
            return False, "Category name is required"

        try:
            data = CategoryData(
                category_name=category_name.strip(),
                description=description.strip() if description else None
            )
            success = self.db.update_category(category_id, data)
            if success:
                return True, "Category updated successfully"
            return False, "Category not found"
        except DuplicateValueError:
            return False, "Category name already exists"
        except InventoryError as e:
            return False, f"Failed to update category: {e}"

    def delete_category(self, category_id: int) -> Tuple[bool, str]:
        """Delete category"""
        try:
            success = self.db.delete_category(category_id)
            if success:
                return True, "Category deleted successfully"
            return False, "Category not found"
        except ReferentialIntegrityError:
            return False, "Cannot delete category: referenced by products"
        except InventoryError as e:
            return False, f"Failed to delete category: {e}"

    # --- Supplier Operations ---

    def create_supplier(self, supplier_name: str, contact_person: Optional[str] = None,
                        phone: Optional[str] = None, email: Optional[str] = None,
                        address: Optional[str] = None) -> Tuple[bool, Any]:
        """Create a new supplier"""
        if not supplier_name or not supplier_name.strip():
            return False, "Supplier name is required"

        try:
            data = SupplierData(
                supplier_name=supplier_name.strip(),
                contact_person=contact_person.strip() if contact_person else None,
                phone=phone.strip() if phone else None,
                email=email.strip() if email else None,
                address=address.strip() if address else None
            )
            supplier_id = self.db.add_supplier(data)
            return True, {"supplier_id": supplier_id, "supplier_name": data.supplier_name}
        except InventoryError as e:
            return False, f"Failed to create supplier: {e}"

    def update_supplier(self, supplier_id: int, supplier_name: str, contact_person: Optional[str] = None,
                        phone: Optional[str] = None, email: Optional[str] = None,
                        address: Optional[str] = None) -> Tuple[bool, str]:
        """Update supplier"""
        if not supplier_name or not supplier_name.strip():
            return False, "Supplier name is required"

        try:
            data = SupplierData(
                supplier_name=supplier_name.strip(),
                contact_person=contact_person.strip() if contact_person else None,
                phone=phone.strip() if phone else None,
                email=email.strip() if email else None,
                address=address.strip() if address else None
            )
            success = self.db.update_supplier(supplier_id, data)
            if success:
                return True, "Supplier updated successfully"
            return False, "Supplier not found"
        except InventoryError as e:
            return False, f"Failed to update supplier: {e}"

    def delete_supplier(self, supplier_id: int) -> Tuple[bool, str]:
        """Delete supplier"""
        try:
            success = self.db.delete_supplier(supplier_id)
            if success:
                return True, "Supplier deleted successfully"
            return False, "Supplier not found"
        except ReferentialIntegrityError:
            return False, "Cannot delete supplier: referenced by products or purchases"
        except InventoryError as e:
            return False, f"Failed to delete supplier: {e}"