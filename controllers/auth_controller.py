"""
Authentication Controller
Handles user authentication and session management
Part 9: Refactored to use new DatabaseManager with specific exceptions and DTOs
"""

from src.models.database import DatabaseManager, get_db_manager
from src.models.dtos import UserData, UserUpdateData
from src.models.exceptions import (
    AuthenticationError, ValidationError, RequiredFieldError,
    InvalidFieldError, DuplicateValueError, InventoryError
)
from typing import Optional, Dict, Any, Tuple


class AuthController:
    """Controller for authentication operations"""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db or get_db_manager()
        self.current_user: Optional[Dict[str, Any]] = None

    def login(self, username: str, password: str) -> Tuple[bool, Any]:
        """
        Authenticate user and create session

        Args:
            username: User's username
            password: User's password

        Returns:
            Tuple of (success, user_data or error_message)
        """
        if not username or not username.strip():
            return False, "Username is required"

        if not password:
            return False, "Password is required"

        try:
            user = self.db.authenticate_user(username.strip(), password)

            if user:
                self.current_user = user
                return True, user
            else:
                return False, "Invalid username or password"
        except AuthenticationError as e:
            return False, str(e)
        except InventoryError as e:
            return False, f"Authentication error: {e}"

    def logout(self) -> None:
        """Clear current session"""
        self.current_user = None

    def is_authenticated(self) -> bool:
        """Check if user is authenticated"""
        return self.current_user is not None

    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Get current logged-in user"""
        return self.current_user

    def is_admin(self) -> bool:
        """Check if current user is admin"""
        return self.current_user and self.current_user.get('role') == 'Admin'

    def create_user(self, username: str, password: str, full_name: str,
                    role: str, email: Optional[str] = None,
                    phone: Optional[str] = None) -> Tuple[bool, Any]:
        """Create a new user"""
        if not username or not username.strip():
            return False, "Username is required"
        if not password:
            return False, "Password is required"
        if not full_name or not full_name.strip():
            return False, "Full name is required"
        if role not in ('Admin', 'Staff'):
            return False, "Role must be 'Admin' or 'Staff'"

        try:
            data = UserData(
                username=username.strip(),
                password=password,
                full_name=full_name.strip(),
                role=role,
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None
            )
            user_id = self.db.add_user(data)
            return True, {"user_id": user_id, "username": data.username}
        except DuplicateValueError:
            return False, "Username already exists"
        except InventoryError as e:
            return False, f"Failed to create user: {e}"

    def update_user(self, user_id: int, full_name: Optional[str] = None,
                    email: Optional[str] = None, phone: Optional[str] = None,
                    role: Optional[str] = None) -> Tuple[bool, str]:
        """Update user information"""
        try:
            data = UserUpdateData(
                full_name=full_name.strip() if full_name else None,
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None,
                role=role
            )
            success = self.db.update_user(user_id, data)
            if success:
                # Update current user if it's the same user
                if self.current_user and self.current_user['user_id'] == user_id:
                    if full_name:
                        self.current_user['full_name'] = full_name.strip()
                    if role:
                        self.current_user['role'] = role
                return True, "User updated successfully"
            return False, "User not found"
        except InventoryError as e:
            return False, f"Failed to update user: {e}"

    def change_password(self, user_id: int, new_password: str) -> Tuple[bool, str]:
        """Change user password"""
        if not new_password or len(new_password) < 6:
            return False, "Password must be at least 6 characters"

        try:
            success = self.db.change_password(user_id, new_password)
            if success:
                return True, "Password changed successfully"
            return False, "User not found"
        except InventoryError as e:
            return False, f"Failed to change password: {e}"

    def deactivate_user(self, user_id: int) -> Tuple[bool, str]:
        """Deactivate a user account"""
        try:
            success = self.db.deactivate_user(user_id)
            if success:
                return True, "User deactivated successfully"
            return False, "User not found"
        except InventoryError as e:
            return False, f"Failed to deactivate user: {e}"

    def activate_user(self, user_id: int) -> Tuple[bool, str]:
        """Activate a user account"""
        try:
            success = self.db.activate_user(user_id)
            if success:
                return True, "User activated successfully"
            return False, "User not found"
        except InventoryError as e:
            return False, f"Failed to activate user: {e}"

    def get_all_users(self) -> list:
        """Get all users"""
        try:
            return self.db.get_all_users()
        except InventoryError:
            return []

    def get_user_by_id(self, user_id: int):
        """Get user by ID"""
        try:
            return self.db.get_user_by_id(user_id)
        except InventoryError:
            return None