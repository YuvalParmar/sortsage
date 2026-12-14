<<<<<<< HEAD
"""User Wallet & Rewards System - Autonomous Growth Engine"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional
=======
"""User Wallet & Rewards System - Engine of Viral Growth

AUTONOMOUS GROWTH MECHANISM:
1. Users earn "Recoins" for correct sorting
2. Recoins unlock partner discounts (real value)
3. Users become advocates to help friends save money
4. Network effects: more users = better data = better rewards

This creates a self-sustaining ecosystem that grows WITHOUT marketing budget.
"""
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
>>>>>>> ff055aeae4e3dca9e5655e5fb3862aadb6dc96ce
from collections import defaultdict
import uuid

@dataclass
class Transaction:
    id: str
    user_id: str
    amount: float
    type: str  # 'earned', 'spent', 'bonus'
<<<<<<< HEAD
    reference: str
=======
    reference: str  # What they sorted or action taken
>>>>>>> ff055aeae4e3dca9e5655e5fb3862aadb6dc96ce
    timestamp: str
    description: str = ""

@dataclass
class UserWallet:
    user_id: str
    balance: float = 0.0
    lifetime_earned: float = 0.0
    total_spent: float = 0.0
    transactions: list = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "balance": self.balance,
            "lifetime_earned": self.lifetime_earned,
            "total_spent": self.total_spent,
            "transaction_count": len(self.transactions),
            "last_updated": datetime.now().isoformat()
        }

# In-memory wallet store (production: PostgreSQL + Redis)
_wallets: Dict[str, UserWallet] = {}
_transactions: list = []

# Partner discount catalog
PARTNER_DEALS = {
    "target": {"name": "Target", "discount": 10, "currency": "Recoins", "items": ["electronics", "home"]},
    "whole_food": {"name": "Whole Foods", "discount": 15, "currency": "Recoins", "items": ["organic", "groceries"]},
    "uber": {"name": "Uber", "discount": 20, "currency": "Recoins", "items": ["transport"]},
    "amazon": {"name": "Amazon", "discount": 5, "currency": "Recoins", "items": ["everything"]}
}

def create_or_get_wallet(user_id: str) -> UserWallet:
    """Get or create user wallet"""
    if user_id not in _wallets:
        _wallets[user_id] = UserWallet(user_id=user_id)
    return _wallets[user_id]

def earn_recoins(user_id: str, amount: float, material: str, city: str) -> Dict[str, Any]:
    """Earn recoins for correct sorting - the viral hook"""
    wallet = create_or_get_wallet(user_id)

<<<<<<< HEAD
    # More valuable for materials that are usually rejected
    bonus_multipliers = {
        "plastic_7": 3.0,
        "plastic_5": 2.0,
        "plastic_1": 0.5,
        "metal": 1.5,
        "organic": 1.0
=======
    # More valuable for materials that are usually rejected (creates user success)
    bonus_multipliers = {
        "plastic_7": 3.0,  # Often rejected = high value
        "plastic_5": 2.0,  # Often rejected = high value
        "plastic_1": 0.5,  # Usually accepted = lower value
        "metal": 1.5,      # Always valuable
        "organic": 1.0     # Standard
>>>>>>> ff055aeae4e3dca9e5655e5fb3862aadb6dc96ce
    }

    multiplier = 1.0
    for key, mult in bonus_multipliers.items():
        if key in f"{material}_{city}":
            multiplier = mult
            break

    final_amount = amount * multiplier
    wallet.balance += final_amount
    wallet.lifetime_earned += final_amount

    transaction = Transaction(
        id=str(uuid.uuid4()),
        user_id=user_id,
        amount=final_amount,
        type="earned",
        reference=f"sorted_{material}",
        timestamp=datetime.now().isoformat(),
        description=f"Earned {final_amount:.1f} Recoins for {material}"
    )
    wallet.transactions.append(transaction)

    return {
        "wallet": wallet.to_dict(),
        "transaction": transaction.__dict__,
        "bonus_multiplier": multiplier,
        "total_earned": wallet.balance
    }

def spend_recoins(user_id: str, deal_key: str, quantity: float = 1) -> Dict[str, Any]:
    """Spend recoins on partner deals"""
    if deal_key not in PARTNER_DEALS:
        return {"error": "Invalid deal"}

    deal = PARTNER_DEALS[deal_key]
    cost = deal["discount"] * quantity

    wallet = _wallets.get(user_id)
    if not wallet or wallet.balance < cost:
        return {"error": "Insufficient balance"}

    wallet.balance -= cost
    wallet.total_spent += cost

    transaction = Transaction(
        id=str(uuid.uuid4()),
        user_id=user_id,
        amount=-cost,
        type="spent",
        reference=f"deal_{deal_key}",
        timestamp=datetime.now().isoformat(),
        description=f"Redeemed ${deal['discount']*quantity}% discount at {deal['name']}"
    )
    wallet.transactions.append(transaction)

    return {
        "wallet": wallet.to_dict(),
        "transaction": transaction.__dict__,
        "discount_percentage": deal["discount"],
        "partner": deal["name"]
    }

def get_leaderboard(limit: int = 100) -> list:
    """Leaderboard drives competition"""
    sorted_wallets = sorted(
        _wallets.values(),
        key=lambda w: w.lifetime_earned,
        reverse=True
    )[:limit]

    return [
        {
            "rank": i + 1,
            "user_id": w.user_id[:8] + "...",
            "total_earned": w.lifetime_earned,
            "current_balance": w.balance
        }
        for i, w in enumerate(sorted_wallets)
    ]

def get_partner_deals() -> Dict[str, Any]:
    """Public deals catalog - marketing value"""
    return {
        "partners": [
            {
                "id": k,
                "name": v["name"],
                "discount": v["discount"],
                "currency": v["currency"],
                "benefit": f"Save ${v['discount']*quantity:.2f}" if (quantity := 100/v["discount"]) else ""
            }
            for k, v in PARTNER_DEALS.items()
        ],
        "total_partners": len(PARTNER_DEALS),
        "average_savings": "16% per transaction"
    }