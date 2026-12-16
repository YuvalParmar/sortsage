"""User model for SortSage

Simple user management for demo/hackathon purposes.
Production should use Supabase Auth or similar.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class User:
    """User account."""

    id: str
    email: str | None = None
    name: str | None = None
    avatar_url: str | None = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "avatar_url": self.avatar_url,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
        }


# In-memory storage (replace with database in production)
_users: dict[str, User] = {}


def create_user(
    email: str | None = None,
    name: str | None = None,
    avatar_url: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> User:
    """Create a new user."""
    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=email,
        name=name,
        avatar_url=avatar_url,
        metadata=metadata or {},
    )
    _users[user_id] = user
    return user


def get_user(user_id: str) -> User | None:
    """Get user by ID."""
    return _users.get(user_id)


def get_user_by_email(email: str) -> User | None:
    """Get user by email."""
    for user in _users.values():
        if user.email == email:
            return user
    return None


def update_user(user_id: str, **kwargs) -> User | None:
    """Update user fields."""
    user = _users.get(user_id)
    if not user:
        return None
    for key, value in kwargs.items():
        if hasattr(user, key) and key not in ("id", "created_at"):
            setattr(user, key, value)
    user.updated_at = datetime.utcnow().isoformat()
    return user


def delete_user(user_id: str) -> bool:
    """Delete user."""
    if user_id in _users:
        del _users[user_id]
        return True
    return False
