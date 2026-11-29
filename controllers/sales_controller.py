"""
Sales Controller
Handles sales-related business logic
Part 9: Refactored to use new DatabaseManager with specific exceptions and DTOs
"""

from src.models.database import DatabaseManager, get_db_manager
from src.models.dtos import SaleData, SaleItemData
from src.models.exceptions import (
    ValidationError, InsufficientStockError, ReferentialIntegrityError,
    ProductNotFoundError, InventoryError
)
from decimal import Decimal, InvalidOperation
from datetime import date
from typing import Optional, List


class SalesController:
    """Controller for sales operations"""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db or get_db_manager()

    def get_all_sales(self, limit: int = 100) -> List:
        """Get all sales"""
        try:
            sales = self.db.get_all_sales()
            return sales[:limit]
        except InventoryError:
            return []

    def get_sale(self, sale_id: int):
        """Get sale by ID"""
        try:
            return self.db.get_sale_by_id(sale_id)
        except InventoryError:
            return None

    def get_sale_items(self, sale_id: int) -> List:
        """Get items in a sale"""
        try:
            return self.db.get_sale_items(sale_id)
        except InventoryError:
            return []

    def create_sale(self, items: List[dict], customer_id: Optional[int] = None,
                    tax_rate: float = 0, discount_amount: float = 0,
                    payment_method: Optional[str] = None, created_by: Optional[int] = None,
                    sale_date: Optional[date] = None) -> tuple:
        """
        Create a new sale with validation

        Args:
            items: List of dicts with keys: product_id, quantity, unit_price
            customer_id: Optional customer ID
            tax_rate: Tax rate percentage
            discount_amount: Discount amount
            payment_method: Payment method
            created_by: User ID who created the sale
            sale_date: Sale date (defaults to today)
        """
        # Validate inputs
        if not items:
            return False, "At least one item is required"

        sale_items = []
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

            # Check product exists and has stock
            product = self.db.get_product_by_id(product_id)
            if not product:
                return False, f"Product {product_id} not found"

            if product['stock_quantity'] < quantity:
                return False, f"Insufficient stock for {product['product_name']}. Available: {product['stock_quantity']}"

            sale_items.append(SaleItemData(
                product_id=product_id,
                quantity=quantity,
                unit_price=unit_price_decimal
            ))

        try:
            tax_rate_decimal = Decimal(str(tax_rate)) if tax_rate else Decimal('0')
            discount_decimal = Decimal(str(discount_amount)) if discount_amount else Decimal('0')
        except (InvalidOperation, ValueError):
            return False, "Invalid tax rate or discount amount"

        if tax_rate_decimal < 0:
            return False, "Tax rate cannot be negative"
        if discount_decimal < 0:
            return False, "Discount amount cannot be negative"

        if sale_date is None:
            sale_date = date.today()

        try:
            data = SaleData(
                items=sale_items,
                sale_date=sale_date,
                customer_id=customer_id,
                tax_rate=tax_rate_decimal,
                discount_amount=discount_decimal,
                payment_method=payment_method,
                created_by=created_by
            )
            sale_id = self.db.add_sale(data)
            return True, {"sale_id": sale_id}
        except InsufficientStockError as e:
            return False, str(e)
        except ReferentialIntegrityError as e:
            return False, str(e)
        except InventoryError as e:
            return False, f"Failed to create sale: {e}"

    def get_sales_report(self, start_date: date, end_date: date) -> List:
        """Get sales report for date range"""
        try:
            return self.db.get_sales_by_date_range(start_date, end_date)
        except InventoryError:
            return []

    def get_total_sales(self, days: int = 30) -> Decimal:
        """Get total sales amount"""
        from datetime import date, timedelta
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        try:
            sales = self.db.get_sales_by_date_range(start_date, end_date)
            return sum(row['total_amount'] for row in sales)
        except InventoryError:
            return Decimal('0')

    def get_sales_count(self, days: int = 30) -> int:
        """Get count of sales"""
        from datetime import date, timedelta
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        try:
            sales = self.db.get_sales_by_date_range(start_date, end_date)
            return len(sales)
        except InventoryError:
            return 0

    def get_top_selling_products(self, limit: int = 5) -> List:
        """Get top selling products"""
        # This would need a custom query in DatabaseManager
        # For now, return empty list
        return []

    def delete_sale(self, sale_id: int) -> tuple:
        """Delete a sale (admin only) - not implemented in new DatabaseManager yet"""
        # TODO: Implement in DatabaseManager with proper stock restoration
        return False, "Delete sale not yet implemented"


# For backward compatibility with old API
class SaleModel:
    """Legacy wrapper for backward compatibility"""
    def __init__(self):
        self.controller = SalesController()

    def get_all_sales(self, limit: int = 100):
        return self.controller.get_all_sales(limit)

    def get_sale_by_id(self, sale_id: int):
        return self.controller.get_sale(sale_id)

    def create_sale(self, product_id: int, quantity: int, unit_price: float,
                    user_id: int, customer_name: str = "", notes: str = "") -> tuple:
        return self.controller.create_sale(
            items=[{'product_id': product_id, 'quantity': quantity, 'unit_price': unit_price}],
            created_by=user_id
        )

    def get_sales_by_date_range(self, start_date: str, end_date: str):
        from datetime import date
        return self.controller.get_sales_report(
            date.fromisoformat(start_date), date.fromisoformat(end_date)
        )

    def get_total_sales(self, days: int = 30) -> float:
        return float(self.controller.get_total_sales(days))

    def get_sales_count(self, days: int = 30) -> int:
        return self.controller.get_sales_count(days)

    def get_top_selling_products(self, limit: int = 5):
        return self.controller.get_top_selling_products(limit)

    def delete_sale(self, sale_id: int) -> tuple:
        return self.controller.delete_sale(sale_id)