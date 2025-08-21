# core/ports/repositories/user.py
from dataclasses import dataclass
from typing import Protocol, Optional, List


@dataclass(frozen=True)
class UserDTO:
    id: int
    username: str
    name: str
    password: str
    active: bool


class UserRepo(Protocol):
    """Port for user persistence. Password hashing is handled outside this port."""

    def create(self, *, username: str, name: str, password_hash: str, active: bool = True) -> int:
        """Insert a new user (with pre-hashed password) and return its id."""
        ...

    def get_by_id(self, user_id: int) -> Optional[UserDTO]:
        """Return a user by id or None."""
        ...

    def get_by_username(self, username: str) -> Optional[UserDTO]:
        """Return a user by username or None."""
        ...

    def set_active(self, user_id: int, active: bool) -> None:
        """Soft-enable/disable a user."""
        ...

    def list_all(self, *, limit: int = 100, offset: int = 0) -> List[UserDTO]:
        """Return a paginated list of users."""
        ...
