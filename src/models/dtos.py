"""
Data Transfer Objects (DTOs) for Inventory Management System
Part 9: Refactoring - Replace too-many-arguments methods with dataclasses
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, List
from decimal import Decimal


@dataclass
class ProductData:
    """Data for creating/updating a product"""
    product_name: str
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    unit_price: Decimal = Decimal('0')
    selling_price: Decimal = Decimal('0')
    stock_quantity: int = 0
    min_stock_level: int = 10
    barcode: Optional[str] = None
    description: Optional[str] = None

    def __post_init__(self):
        # Convert float to Decimal if needed
        if isinstance(self.unit_price, (int, float)):
            self.unit_price = Decimal(str(self.unit_price))
        if isinstance(self.selling_price, (int, float)):
            self.selling_price = Decimal(str(self.selling_price))
        if isinstance(self.unit_price, str):
            self.unit_price = Decimal(self.unit_price)
        if isinstance(self.selling_price, str):
            self.selling_price = Decimal(self.selling_price)


@dataclass
class ProductUpdateData:
    """Data for updating a product (all fields optional)"""
    product_name: Optional[str] = None
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    unit_price: Optional[Decimal] = None
    selling_price: Optional[Decimal] = None
    stock_quantity: Optional[int] = None
    min_stock_level: Optional[int] = None
    barcode: Optional[str] = None
    description: Optional[str] = None

    def __post_init__(self):
        if self.unit_price is not None:
            if isinstance(self.unit_price, (int, float)):
                self.unit_price = Decimal(str(self.unit_price))
            elif isinstance(self.unit_price, str):
                self.unit_price = Decimal(self.unit_price)
        if self.selling_price is not None:
            if isinstance(self.selling_price, (int, float)):
                self.selling_price = Decimal(str(self.selling_price))
            elif isinstance(self.selling_price, str):
                self.selling_price = Decimal(self.selling_price)

    def to_dict(self) -> dict:
        """Convert to dict, excluding None values"""
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class UserData:
    """Data for creating/updating a user"""
    username: str
    password: str
    full_name: str
    role: str  # 'Admin' or 'Staff'
    email: Optional[str] = None
    phone: Optional[str] = None


@dataclass
class UserUpdateData:
    """Data for updating a user (all fields optional)"""
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class SaleItemData:
    """Single item in a sale"""
    product_id: int
    quantity: int
    unit_price: Decimal

    def __post_init__(self):
        if isinstance(self.unit_price, (int, float)):
            self.unit_price = Decimal(str(self.unit_price))
        elif isinstance(self.unit_price, str):
            self.unit_price = Decimal(self.unit_price)

    @property
    def total_price(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class SaleData:
    """Data for creating a sale"""
    items: List[SaleItemData]
    sale_date: date
    customer_id: Optional[int] = None
    tax_rate: Decimal = Decimal('0')
    discount_amount: Decimal = Decimal('0')
    payment_method: Optional[str] = None
    created_by: Optional[int] = None

    def __post_init__(self):
        if isinstance(self.tax_rate, (int, float)):
            self.tax_rate = Decimal(str(self.tax_rate))
        elif isinstance(self.tax_rate, str):
            self.tax_rate = Decimal(self.tax_rate)
        if isinstance(self.discount_amount, (int, float)):
            self.discount_amount = Decimal(str(self.discount_amount))
        elif isinstance(self.discount_amount, str):
            self.discount_amount = Decimal(self.discount_amount)


@dataclass
class PurchaseItemData:
    """Single item in a purchase"""
    product_id: int
    quantity: int
    unit_price: Decimal

    def __post_init__(self):
        if isinstance(self.unit_price, (int, float)):
            self.unit_price = Decimal(str(self.unit_price))
        elif isinstance(self.unit_price, str):
            self.unit_price = Decimal(self.unit_price)

    @property
    def total_price(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class PurchaseData:
    """Data for creating a purchase"""
    items: List[PurchaseItemData]
    supplier_id: int
    purchase_date: date
    invoice_number: str
    paid_amount: Decimal = Decimal('0')
    payment_status: str = 'Pending'  # 'Paid', 'Partial', 'Pending'
    notes: Optional[str] = None
    created_by: Optional[int] = None

    def __post_init__(self):
        if isinstance(self.paid_amount, (int, float)):
            self.paid_amount = Decimal(str(self.paid_amount))
        elif isinstance(self.paid_amount, str):
            self.paid_amount = Decimal(self.paid_amount)


@dataclass
class CategoryData:
    """Data for creating/updating a category"""
    category_name: str
    description: Optional[str] = None


@dataclass
class SupplierData:
    """Data for creating/updating a supplier"""
    supplier_name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None


@dataclass
class CustomerData:
    """Data for creating/updating a customer"""
    customer_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None


@dataclass
class ExpenseData:
    """Data for creating an expense"""
    expense_type: str
    amount: Decimal
    expense_date: date
    description: Optional[str] = None
    created_by: Optional[int] = None

    def __post_init__(self):
        if isinstance(self.amount, (int, float)):
            self.amount = Decimal(str(self.amount))
        elif isinstance(self.amount, str):
            self.amount = Decimal(self.amount)


@dataclass
class StockUpdateData:
    """Data for updating stock"""
    product_id: int
    quantity_change: int
    transaction_type: str  # 'Purchase', 'Sale', 'Adjustment'
    reference_id: Optional[int] = None
    notes: Optional[str] = None
    created_by: Optional[int] = None


@dataclass
class SettingsData:
    """Data for updating settings"""
    currency: Optional[str] = None
    tax_rate: Optional[Decimal] = None
    discount_enabled: Optional[bool] = None
    theme: Optional[str] = None
    low_stock_threshold: Optional[int] = None
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None

    def __post_init__(self):
        if self.tax_rate is not None:
            if isinstance(self.tax_rate, (int, float)):
                self.tax_rate = Decimal(str(self.tax_rate))
            elif isinstance(self.tax_rate, str):
                self.tax_rate = Decimal(self.tax_rate)