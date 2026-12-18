"""Wallet and Recoins Economy for SortSage

Persistent wallet system using Supabase database.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from supabase_client import supabase


@dataclass
class Wallet:
    """User wallet with Recoins balance."""

    user_id: str
    balance: float = 0.0
    transactions: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "balance": self.balance,
            "transactions": self.transactions,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


# Supabase table schema for wallets
WALLET_SCHEMA = {
    "wallets": {
        "columns": {
            "id": "uuid PRIMARY KEY DEFAULT gen_random_uuid()",
            "user_id": "uuid NOT NULL UNIQUE",
            "balance": "numeric(10,2) NOT NULL DEFAULT 0",
            "created_at": "timestamptz NOT NULL DEFAULT now()",
            "updated_at": "timestamptz NOT NULL DEFAULT now()",
        },
        "indexes": ["user_id"],
    },
}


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


async def create_or_get_wallet(user_id: str) -> Wallet:
    """Create or retrieve user wallet from Supabase."""
    try:
        # Check if wallet exists
        result = (
            supabase.from_("wallets")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        if result.data:
            wallet_data = result.data
            return Wallet(
                user_id=user_id,
                balance=float(wallet_data.get("balance", 0.0)),
                transactions=wallet_data.get("transactions", []),
                created_at=wallet_data.get("created_at"),
                updated_at=wallet_data.get("updated_at"),
            )

        # Create new wallet
        supabase.from_("wallets").insert(
            {
                "user_id": user_id,
                "balance": 0.0,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
            }
        ).execute()
        return Wallet(user_id=user_id)
    except Exception as e:
        print(f"Error fetching/creating wallet: {e}")
        return Wallet(user_id=user_id)


async def earn_recoins(
    user_id: str,
    amount: float = 10.0,
    material: str = "plastic_1",
    city: str = "san_francisco",
) -> Dict[str, Any]:
    """Earn Recoins for verified sorting activity via Supabase."""
    wallet = await create_or_get_wallet(user_id)

    # Validate material
    if material not in MATERIAL_RATES:
        return {"error": f"Invalid material: {material}"}

    # Calculate earnings with city multiplier
    base_rate = MATERIAL_RATES[material]
    multiplier = CITY_MULTIPLIERS.get(city, 1.0)
    earnings = base_rate * multiplier

    # Cap at requested amount
    earnings = min(earnings, amount)

    # Update wallet in Supabase
    new_balance = wallet.balance + earnings
    supabase.from_("wallets").update(
        {
            "balance": new_balance,
            "updated_at": datetime.utcnow().isoformat(),
        }
    ).eq("user_id", user_id).execute()

    # Record transaction
    transaction = {
        "id": str(uuid.uuid4())[:8],
        "type": "earn",
        "amount": earnings,
        "material": material,
        "city": city,
        "timestamp": datetime.utcnow().isoformat(),
        "balance_after": new_balance,
    }
    supabase.from_("wallets").update(
        {"transactions": transaction}
    ).eq("user_id", user_id).execute()

    return {
        "status": "success",
        "earned": earnings,
        "new_balance": new_balance,
        "transaction": transaction,
    }


async def spend_recoins(user_id: str, deal_key: str) -> Dict[str, Any]:
    """Spend Recoins on partner discounts via Supabase."""
    wallet = await create_or_get_wallet(user_id)

    if deal_key not in PARTNER_DEALS:
        return {"error": f"Invalid deal: {deal_key}"}

    deal = PARTNER_DEALS[deal_key]
    cost = deal["cost"]

    if wallet.balance < cost:
        return {"error": f"Insufficient balance. Need {cost}, have {wallet.balance}"}

    # Deduct from balance
    new_balance = wallet.balance - cost
    supabase.from_("wallets").update(
        {
            "balance": new_balance,
            "updated_at": datetime.utcnow().isoformat(),
        }
    ).eq("user_id", user_id).execute()

    # Record transaction
    transaction = {
        "id": str(uuid.uuid4())[:12],
        "type": "spend",
        "amount": -cost,
        "deal": deal_key,
        "deal_name": deal["name"],
        "timestamp": datetime.utcnow().isoformat(),
        "balance_after": new_balance,
    }
    supabase.from_("wallets").update(
        {"transactions": transaction}
    ).eq("user_id", user_id).execute()

    return {
        "status": "success",
        "deal": deal,
        "cost": cost,
        "new_balance": new_balance,
        "transaction": transaction,
    }


async def get_wallet(user_id: str) -> Dict[str, Any]:
    """Get wallet balance and transaction history from Supabase."""
    wallet = await create_or_get_wallet(user_id)
    return wallet.to_dict()


async def get_leaderboard(limit: int = 50) -> List[Dict[str, Any]]:
    """Get community sorting leaderboard from Supabase."""
    try:
        # Fetch wallets with balance ordered by balance desc
        result = (
            supabase.from_("wallets")
            .select(
                "user_id, balance, created_at, updated_at, transactions"
            )
            .order("balance", desc=True)
            .limit(limit)
            .execute()
        )
        if result.data:
            return [
                {
                    "rank": i + 1,
                    "user_id": w["user_id"][:8] + "...",
                    "balance": float(w["balance"]),
                    "transactions": len(w.get("transactions", [])),
                }
                for i, w in enumerate(result.data)
            ]
        return []
    except Exception as e:
        print(f"Error fetching leaderboard: {e}")
        return []


def get_partner_deals() -> Dict[str, Any]:
    """Get available partner discount deals."""
    return PARTNER_DEALS
