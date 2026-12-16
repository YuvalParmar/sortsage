"""Wallet and Recoins Economy for SortSage

Simple in-memory wallet system for demo/hackathon purposes.
Production should use persistent database storage.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Wallet:
    """User wallet with Recoins balance."""

    user_id: str
    balance: float = 0.0
    transactions: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "balance": self.balance,
            "transactions": self.transactions,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


# In-memory storage (replace with database in production)
_wallets: dict[str, Wallet] = {}


# Material earning rates (Recoins per item)
MATERIAL_RATES = {
    "plastic_1": 10.0,  # PET
    "plastic_2": 8.0,  # HDPE
    "plastic_5": 5.0,  # PP
    "plastic_7": 3.0,  # Other
    "metal": 15.0,  # Aluminum/steel
    "organic": 5.0,  # Food waste
}

# City multipliers (bonus for certain cities)
CITY_MULTIPLIERS = {
    "san_francisco": 1.2,
    "new_york": 1.1,
    "seattle": 1.15,
}

# Partner deals for spending Recoins
PARTNER_DEALS = {
    "target": {
        "name": "Target",
        "description": "10% off grocery purchase",
        "cost": 100.0,
        "discount": "10%",
        "category": "retail",
    },
    "whole_foods": {
        "name": "Whole Foods",
        "description": "$5 off $25+ purchase",
        "cost": 75.0,
        "discount": "$5 off $25",
        "category": "grocery",
    },
    "amazon": {
        "name": "Amazon",
        "description": "$10 credit for eco-friendly products",
        "cost": 150.0,
        "discount": "$10 credit",
        "category": "online",
    },
    "local_cafe": {
        "name": "Local Eco Cafe",
        "description": "Free reusable cup with drink",
        "cost": 30.0,
        "discount": "Free cup",
        "category": "food",
    },
}


def create_or_get_wallet(user_id: str) -> Wallet:
    """Create or retrieve user wallet."""
    if user_id not in _wallets:
        _wallets[user_id] = Wallet(user_id=user_id)
    return _wallets[user_id]


def earn_recoins(
    user_id: str,
    amount: float = 10.0,
    material: str = "plastic_1",
    city: str = "san_francisco",
) -> dict[str, Any]:
    """Earn Recoins for verified sorting activity."""
    wallet = create_or_get_wallet(user_id)

    # Validate material
    if material not in MATERIAL_RATES:
        return {"error": f"Invalid material: {material}"}

    # Calculate earnings with city multiplier
    base_rate = MATERIAL_RATES[material]
    multiplier = CITY_MULTIPLIERS.get(city, 1.0)
    earnings = base_rate * multiplier

    # Cap at requested amount
    earnings = min(earnings, amount)

    # Update wallet
    wallet.balance += earnings
    wallet.updated_at = datetime.utcnow().isoformat()

    # Record transaction
    transaction = {
        "id": str(uuid.uuid4())[:8],
        "type": "earn",
        "amount": earnings,
        "material": material,
        "city": city,
        "timestamp": wallet.updated_at,
        "balance_after": wallet.balance,
    }
    wallet.transactions.append(transaction)

    return {
        "status": "success",
        "earned": earnings,
        "new_balance": wallet.balance,
        "transaction": transaction,
    }


def spend_recoins(user_id: str, deal_key: str) -> dict[str, Any]:
    """Spend Recoins on partner discounts."""
    wallet = create_or_get_wallet(user_id)

    if deal_key not in PARTNER_DEALS:
        return {"error": f"Invalid deal: {deal_key}"}

    deal = PARTNER_DEALS[deal_key]
    cost = deal["cost"]

    if wallet.balance < cost:
        return {"error": f"Insufficient balance. Need {cost}, have {wallet.balance}"}

    # Deduct from balance
    wallet.balance -= cost
    wallet.updated_at = datetime.utcnow().isoformat()

    # Record transaction
    transaction = {
        "id": str(uuid.uuid4())[:8],
        "type": "spend",
        "amount": -cost,
        "deal": deal_key,
        "deal_name": deal["name"],
        "timestamp": wallet.updated_at,
        "balance_after": wallet.balance,
    }
    wallet.transactions.append(transaction)

    return {
        "status": "success",
        "deal": deal,
        "cost": cost,
        "new_balance": wallet.balance,
        "transaction": transaction,
    }


def get_leaderboard(limit: int = 50) -> list[dict[str, Any]]:
    """Get community sorting leaderboard."""
    sorted_wallets = sorted(_wallets.values(), key=lambda w: w.balance, reverse=True)
    return [
        {
            "rank": i + 1,
            "user_id": w.user_id[:8] + "...",
            "balance": w.balance,
            "transactions": len(w.transactions),
        }
        for i, w in enumerate(sorted_wallets[:limit])
    ]


def get_partner_deals() -> dict[str, Any]:
    """Get available partner discount deals."""
    return PARTNER_DEALS
