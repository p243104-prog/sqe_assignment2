"""
Custom Exception Hierarchy for Inventory Management System
Part 9: Refactoring - Replace generic exception handling with specific exceptions
"""

from typing import Optional, Any


class InventoryError(Exception):
    """Base exception for all inventory system errors"""

    def __init__(self, message: str, details: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self):
        if self.details:
            return f"{self.message} (Details: {self.details})"
        return self.message


# --- Database Exceptions ---
class DatabaseError(InventoryError):
    """Base class for database-related errors"""
    pass


class ConnectionError(DatabaseError):
    """Failed to connect to database"""
    pass


class QueryError(DatabaseError):
    """Error executing a query"""
    def __init__(self, message: str, query: str = "", params: tuple = (), details: Optional[dict] = None):
        super().__init__(message, details)
        self.query = query
        self.params = params


class IntegrityError(DatabaseError):
    """Database integrity constraint violation (UNIQUE, FOREIGN KEY, etc.)"""
    pass


class TransactionError(DatabaseError):
    """Error during transaction management"""
    pass


# --- Validation Exceptions ---
class ValidationError(InventoryError):
    """Base class for validation errors"""
    def __init__(self, message: str, field: str = "", value: Any = None, details: Optional[dict] = None):
        super().__init__(message, details)
        self.field = field
        self.value = value


class RequiredFieldError(ValidationError):
    """Required field is missing or empty"""
    pass


class InvalidFieldError(ValidationError):
    """Field value is invalid"""
    pass


class DuplicateValueError(ValidationError):
    """Unique constraint would be violated"""
    pass


class InvalidInputError(ValidationError):
    """General invalid input"""
    pass


# --- Business Logic Exceptions ---
class BusinessLogicError(InventoryError):
    """Base class for business logic errors"""
    pass


class InsufficientStockError(BusinessLogicError):
    """Not enough stock for operation"""
    def __init__(self, product_id: int, requested: int, available: int):
        super().__init__(
            f"Insufficient stock for product {product_id}: requested {requested}, available {available}",
            {"product_id": product_id, "requested": requested, "available": available}
        )
        self.product_id = product_id
        self.requested = requested
        self.available = available


class ProductNotFoundError(BusinessLogicError):
    """Product does not exist"""
    pass


class UserNotFoundError(BusinessLogicError):
    """User does not exist"""
    pass


class AuthenticationError(BusinessLogicError):
    """Authentication failed"""
    pass


class AuthorizationError(BusinessLogicError):
    """User not authorized for operation"""
    pass


class SaleValidationError(BusinessLogicError):
    """Sale data validation failed"""
    pass


class PurchaseValidationError(BusinessLogicError):
    """Purchase data validation failed"""
    pass


# --- Concurrency Exceptions ---
class ConcurrencyError(InventoryError):
    """Concurrency-related errors (race conditions, etc.)"""
    pass


class SKUGenerationError(ConcurrencyError):
    """Failed to generate unique SKU after retries"""
    pass


# --- Data Integrity Exceptions ---
class DataIntegrityError(InventoryError):
    """Data integrity violations"""
    pass


class ReferentialIntegrityError(DataIntegrityError):
    """Foreign key reference is invalid"""
    pass


class FinancialCalculationError(DataIntegrityError):
    """Error in financial calculations"""
    pass