"""User Model - Foundation for Identity & Wallet System"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

@dataclass
class User:
    """User identity record"""
    user_id: str
    email: str
    name: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_login: str = field(default_factory=lambda: datetime.now().isoformat())
    is_verified: bool = False
    preferences: Dict[str, Any] = field(default_factory=dict)
    location: Optional[Dict[str, Any]] = None  # {city, lat, lng}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "created_at": self.created_at,
            "last_login": self.last_login,
            "is_verified": self.is_verified,
            "preferences": self.preferences,
            "location": self.location
        }

# In-memory user store (production: Supabase Auth + PostgreSQL)
_users: Dict[str, User] = {}

# Allowed fields that users can update - prevents Mass Assignment / Authorization Bypass
ALLOWED_FIELDS = {"name", "preferences", "location"}

def create_user(email: str, name: Optional[str] = None) -> User:
    """Create new user record"""
    user_id = str(uuid.uuid4())
    user = User(
        user_id=user_id,
        email=email.lower(),
        name=name or email.split("@")[0]
    )
    _users[user_id] = user
    return user

def get_user(user_id: str) -> Optional[User]:
    """Get user by ID"""
    return _users.get(user_id)

def get_user_by_email(email: str) -> Optional[User]:
    """Get user by email"""
    email = email.lower()
    for user in _users.values():
        if user.email == email:
            return user
    return None

def update_user(user_id: str, updates: Dict[str, Any]) -> Optional[User]:
    """Update user record - only allows safe fields
    FIX: Restricts updates to a safe allowlist of user-editable fields.
    """
    user = _users.get(user_id)
    if not user:
        return None

    for key, value in updates.items():
        # FIX: Only allow safe fields - prevents Mass Assignment / Authorization Bypass
        if key in ALLOWED_FIELDS and hasattr(user, key):
            setattr(user, key, value)

    user.last_login = datetime.now().isoformat()
    return user