"""
Purchase Controller
Handles purchase-related business logic
Part 9: Refactored to use new DatabaseManager with specific exceptions and DTOs
"""

from src.models.database import DatabaseManager, get_db_manager
from src.models.dtos import PurchaseData, PurchaseItemData
from src.models.exceptions import (
    ValidationError, ReferentialIntegrityError, InsufficientStockError,
    ProductNotFoundError, InventoryError
)
from decimal import Decimal, InvalidOperation
from datetime import date
from typing import Optional, List


class PurchaseController:
    """Controller for purchase operations"""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db or get_db_manager()

    def get_all_purchases(self, limit: int = 100) -> List:
        """Get all purchases"""
        # TODO: Implement get_all_purchases in DatabaseManager
        return []

    def get_purchase(self, purchase_id: int):
        """Get purchase by ID"""
        # TODO: Implement get_purchase_by_id in DatabaseManager
        return None

    def create_purchase(self, items: List[dict], supplier_id: int,
                        purchase_date: date, invoice_number: str,
                        paid_amount: float = 0, payment_status: str = 'Pending',
                        notes: Optional[str] = None, created_by: Optional[int] = None) -> tuple:
        """
        Create a new purchase with validation

        Args:
            items: List of dicts with keys: product_id, quantity, unit_price
            supplier_id: Supplier ID
            purchase_date: Purchase date
            invoice_number: Invoice number (must be unique)
            paid_amount: Amount paid
            payment_status: 'Paid', 'Partial', or 'Pending'
            notes: Optional notes
            created_by: User ID who created the purchase
        """
        # Validate inputs
        if not items:
            return False, "At least one item is required"

        if not supplier_id:
            return False, "Supplier is required"

        if not invoice_number or not invoice_number.strip():
            return False, "Invoice number is required"

        if payment_status not in ('Paid', 'Partial', 'Pending'):
            return False, "Payment status must be 'Paid', 'Partial', or 'Pending'"

        # Validate supplier exists
        supplier = self.db.get_supplier_by_id(supplier_id)
        if not supplier:
            return False, "Supplier not found"

        purchase_items = []
        for item in items:
            if not isinstance(item, dict):
                return False, "Each item must be a dictionary"

            product_id = item.get('product_id')
            quantity = item.get('quantity')
            unit_price = item.get('unit_price')

            if product_id is None or quantity is None or unit_price is None:
                return False, "Each item must have product_id, quantity, and unit_price"

            if quantity <= 0:
                return False, f"Quantity must be greater than 0 for product {product_id}"

            try:
                unit_price_decimal = Decimal(str(unit_price))
            except (InvalidOperation, ValueError):
                return False, f"Invalid unit price for product {product_id}"

            if unit_price_decimal < 0:
                return False, f"Unit price cannot be negative for product {product_id}"

            # Check product exists
            product = self.db.get_product_by_id(product_id)
            if not product:
                return False, f"Product {product_id} not found"

            purchase_items.append(PurchaseItemData(
                product_id=product_id,
                quantity=quantity,
                unit_price=unit_price_decimal
            ))

        try:
            paid_amount_decimal = Decimal(str(paid_amount)) if paid_amount else Decimal('0')
        except (InvalidOperation, ValueError):
            return False, "Invalid paid amount"

        if paid_amount_decimal < 0:
            return False, "Paid amount cannot be negative"

        try:
            data = PurchaseData(
                items=purchase_items,
                supplier_id=supplier_id,
                purchase_date=purchase_date,
                invoice_number=invoice_number.strip(),
                paid_amount=paid_amount_decimal,
                payment_status=payment_status,
                notes=notes.strip() if notes else None,
                created_by=created_by
            )
            purchase_id = self.db.add_purchase(data)
            return True, {"purchase_id": purchase_id}
        except DuplicateValueError:
            return False, "Invoice number already exists"
        except ReferentialIntegrityError as e:
            return False, str(e)
        except InventoryError as e:
            return False, f"Failed to create purchase: {e}"

    def get_purchases_report(self, start_date: date, end_date: date) -> List:
        """Get purchases report for date range"""
        # TODO: Implement in DatabaseManager
        return []

    def get_total_purchases(self, days: int = 30) -> Decimal:
        """Get total purchases amount"""
        # TODO: Implement in DatabaseManager
        return Decimal('0')

    def get_purchases_count(self, days: int = 30) -> int:
        """Get count of purchases"""
        # TODO: Implement in DatabaseManager
        return 0

    def delete_purchase(self, purchase_id: int) -> tuple:
        """Delete a purchase (admin only) - not implemented in new DatabaseManager yet"""
        return False, "Delete purchase not yet implemented"


# For backward compatibility with old API
class PurchaseModel:
    """Legacy wrapper for backward compatibility"""
    def __init__(self):
        self.controller = PurchaseController()

    def get_all_purchases(self, limit: int = 100):
        return self.controller.get_all_purchases(limit)

    def get_purchase_by_id(self, purchase_id: int):
        return self.controller.get_purchase(purchase_id)

    def create_purchase(self, product_id: int, supplier_id: int, quantity: int,
                        unit_cost: float, user_id: int, notes: str = "") -> tuple:
        from datetime import date
        return self.controller.create_purchase(
            items=[{'product_id': product_id, 'quantity': quantity, 'unit_price': unit_cost}],
            supplier_id=supplier_id,
            purchase_date=date.today(),
            invoice_number=f"PUR-{date.today().strftime('%Y%m%d%H%M%S')}",
            created_by=user_id
        )

    def get_purchases_by_date_range(self, start_date: str, end_date: str):
        from datetime import date
        return self.controller.get_purchases_report(
            date.fromisoformat(start_date), date.fromisoformat(end_date)
        )

    def get_total_purchases(self, days: int = 30) -> float:
        return float(self.controller.get_total_purchases(days))

    def get_purchases_count(self, days: int = 30) -> int:
        return self.controller.get_purchases_count(days)

    def delete_purchase(self, purchase_id: int) -> tuple:
        return self.controller.delete_purchase(purchase_id)