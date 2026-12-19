"""Wallet and Recoins Economy for SortSage

Persistent wallet system using Supabase database.
"""

import uuid
import random
import string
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


async def generate_referral_code(user_id: str) -> str:
    """Generate a unique 6-char alphanumeric referral code for a user (idempotent).

    Code format: 4 digits + 2 letters (e.g., "1234AB")

    Args:
        user_id: The user's UUID

    Returns:
        The user's referral code
    """
    try:
        # Check if user already has a referral code
        result = (
            supabase.from_("referral_codes")
            .select("code")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        if result.data:
            return result.data.get("code", "")

        # Generate unique code (4 digits + 2 uppercase letters)
        max_attempts = 100
        for _ in range(max_attempts):
            digits = "".join(random.choices(string.digits, k=4))
            letters = "".join(random.choices(string.ascii_uppercase, k=2))
            code = f"{digits}{letters}"

            # Check uniqueness
            existing = (
                supabase.from_("referral_codes")
                .select("id")
                .eq("code", code)
                .single()
                .execute()
            )
            if not existing.data:
                # Insert new code
                supabase.from_("referral_codes").insert({
                    "user_id": user_id,
                    "code": code,
                    "created_at": datetime.utcnow().isoformat(),
                    "uses": 0,
                    "max_uses": 50,
                }).execute()
                return code

        raise RuntimeError("Failed to generate unique referral code after max attempts")
    except Exception as e:
        print(f"Error generating referral code: {e}")
        raise


async def claim_referral(referrer_id: str, referee_id: str) -> Dict[str, Any]:
    """Claim a referral bonus for both referrer and referee.

    Awards 50 Recoins to referrer and 50 to referee (100 total).
    Can only be claimed once per user, and only if code hasn't exceeded max uses.

    Args:
        referrer_id: The user who referred (has the code)
        referee_id: The user who is claiming (first to use the code)

    Returns:
        Dict with status and earnings details
    """
    try:
        # Get referrer's referral code
        result = (
            supabase.from_("referral_codes")
            .select("*")
            .eq("user_id", referrer_id)
            .single()
            .execute()
        )

        if not result.data:
            return {"error": "Referrer has no referral code generated"}

        code_data = result.data
        if code_data.get("uses", 0) >= code_data.get("max_uses", 50):
            return {"error": "Referral code has reached maximum uses"}

        # Check if referee has already claimed
        existing_claim = (
            supabase.from_("referral_claims")
            .select("id")
            .eq("referee_id", referee_id)
            .eq("status", "completed")
            .single()
            .execute()
        )
        if existing_claim.data:
            return {"error": "You have already claimed a referral bonus"}

        # Check if referrer has already claimed from this referee
        duplicate_claim = (
            supabase.from_("referral_claims")
            .select("id")
            .eq("referrer_id", referrer_id)
            .eq("referee_id", referee_id)
            .eq("status", "completed")
            .single()
            .execute()
        )
        if duplicate_claim.data:
            return {"error": "Referral already claimed from this user"}

        # Get referee's wallet to award Recoins
        referee_wallet = await create_or_get_wallet(referee_id)
        referrer_wallet = await create_or_get_wallet(referrer_id)

        if referee_wallet is None:
            return {"error": "Referee wallet not found"}

        # Award 50 Recoins to referee
        referee_new_balance = float(referee_wallet.balance) + 50
        supabase.from_("wallets").update(
            {
                "balance": referee_new_balance,
                "updated_at": datetime.utcnow().isoformat(),
            }
        ).eq("user_id", referee_id).execute()

        # Award 50 Recoins to referrer
        referrer_new_balance = float(referrer_wallet.balance) + 50
        supabase.from_("wallets").update(
            {
                "balance": referrer_new_balance,
                "updated_at": datetime.utcnow().isoformat(),
            }
        ).eq("user_id", referrer_id).execute()

        # Increment code uses
        supabase.from_("referral_codes").update(
            {
                "uses": code_data.get("uses", 0) + 1,
                "updated_at": datetime.utcnow().isoformat(),
            }
        ).eq("user_id", referrer_id).execute()

        # Record the referral claim
        timestamp = datetime.utcnow().isoformat()
        supabase.from_("referral_claims").insert({
            "referrer_id": referrer_id,
            "referee_id": referee_id,
            "code": code_data.get("code"),
            "referrer_bonus": 50.0,
            "referee_bonus": 50.0,
            "status": "completed",
            "created_at": timestamp,
            "completed_at": timestamp,
        }).execute()

        # Record transactions
        referee_transaction = {
            "id": str(uuid.uuid4())[:8],
            "type": "referral_bonus",
            "amount": 50.0,
            "source": "referral_claim",
            "timestamp": timestamp,
            "balance_after": referee_new_balance,
            "referral_code": code_data.get("code"),
        }
        supabase.from_("wallets").update(
            {"transactions": referee_transaction}
        ).eq("user_id", referee_id).execute()

        referrer_transaction = {
            "id": str(uuid.uuid4())[:8],
            "type": "referral_bonus",
            "amount": 50.0,
            "source": "referral_claim",
            "timestamp": timestamp,
            "balance_after": referrer_new_balance,
            "referral_code": code_data.get("code"),
            "referee_id": referee_id,
        }
        supabase.from_("wallets").update(
            {"transactions": referrer_transaction}
        ).eq("user_id", referrer_id).execute()

        return {
            "status": "success",
            "referrer_earned": 50.0,
            "referee_earned": 50.0,
            "total_earned": 100.0,
            "referrer_new_balance": referrer_new_balance,
            "referee_new_balance": referee_new_balance,
            "referral_code": code_data.get("code"),
        }
    except Exception as e:
        print(f"Error claiming referral: {e}")
        return {"error": str(e)}


async def get_referral_stats(user_id: str) -> Dict[str, Any]:
    """Get referral statistics for a user.

    Args:
        user_id: The user's UUID

    Returns:
        Dict with total, pending, completed, and earnings stats
    """
    try:
        # Get user's referral code
        code_result = (
            supabase.from_("referral_codes")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )

        code_data = code_result.data or {}
        referral_code = code_data.get("code", "")
        total_uses = code_data.get("uses", 0)
        max_uses = code_data.get("max_uses", 50)

        # Get referrals where user is referrer
        referred_as_referrer = (
            supabase.from_("referral_claims")
            .select("*")
            .eq("referrer_id", user_id)
            .eq("status", "completed")
            .execute()
        )

        # Get referrals where user is referee
        referred_as_referee = (
            supabase.from_("referral_claims")
            .select("*")
            .eq("referee_id", user_id)
            .eq("status", "completed")
            .execute()
        )

        completed = len(referred_as_referrer.data or [])
        total_earned_from_referrer = sum(
            float(r.get("referrer_bonus", 0)) for r in (referred_as_referrer.data or [])
        )

        completed_as_referee = len(referred_as_referee.data or [])
        total_earned_as_referee = sum(
            float(r.get("referee_bonus", 0)) for r in (referred_as_referee.data or [])
        )

        return {
            "referral_code": referral_code,
            "total_uses": total_uses,
            "max_uses": max_uses,
            "remaining_uses": max_uses - total_uses,
            "completed": completed,
            "completed_as_referee": completed_as_referee,
            "total_earned_from_referrer_role": total_earned_from_referrer,
            "total_earned_as_referee": total_earned_as_referee,
            "total_earned": total_earned_from_referrer + total_earned_as_referee,
        }
    except Exception as e:
        print(f"Error getting referral stats: {e}")
        return {
            "referral_code": "",
            "total_uses": 0,
            "max_uses": 50,
            "remaining_uses": 50,
            "completed": 0,
            "completed_as_referee": 0,
            "total_earned_from_referrer_role": 0.0,
            "total_earned_as_referee": 0.0,
            "total_earned": 0.0,
        }
