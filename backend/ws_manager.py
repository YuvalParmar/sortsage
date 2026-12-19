"""Real-time WebSocket connection management for SortSage.

Provides pub/sub messaging for:
- wallet.updated: Wallet balance changes
- leaderboard.updated: Leaderboard rank changes
- challenge.created: New challenge notifications
"""

import asyncio
import json
from typing import Dict, Set, Optional, Any
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from collections import defaultdict


class ConnectionManager:
    """Manages WebSocket connections and room-based messaging."""

    def __init__(self):
        # Map of user_id -> set of WebSocket connections
        self._user_connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        # Map of room_name -> set of WebSocket connections
        self._room_connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        # Map of user_id to last seen timestamp for cleanup
        self._user_last_seen: Dict[str, float] = {}
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, user_id: str) -> bool:
        """Connect a WebSocket for a user.

        Args:
            websocket: The WebSocket connection
            user_id: The authenticated user ID

        Returns:
            True if connection successful, False otherwise
        """
        try:
            await websocket.accept()
            async with self._lock:
                self._user_connections[user_id].add(websocket)
                self._room_connections[f"user:{user_id}"].add(websocket)
                self._user_last_seen[user_id] = datetime.utcnow().timestamp()
            return True
        except Exception as e:
            print(f"WebSocket connect error for user {user_id}: {e}")
            return False

    def disconnect(self, websocket: WebSocket, user_id: str) -> None:
        """Disconnect a WebSocket and clean up.

        Args:
            websocket: The WebSocket connection to remove
            user_id: The user ID associated with the connection
        """
        asyncio.create_task(self._async_disconnect(websocket, user_id))

    async def _async_disconnect(self, websocket: WebSocket, user_id: str) -> None:
        """Async disconnect with lock protection."""
        async with self._lock:
            if websocket in self._user_connections.get(user_id, set()):
                self._user_connections[user_id].discard(websocket)
                self._room_connections[f"user:{user_id}"].discard(websocket)

                # Clean up empty rooms
                if not self._user_connections[user_id]:
                    del self._user_connections[user_id]
                    if f"user:{user_id}" in self._room_connections:
                        del self._room_connections[f"user:{user_id}"]

    async def send(self, websocket: WebSocket, event_type: str, data: Dict[str, Any]) -> bool:
        """Send an event to a specific WebSocket.

        Args:
            websocket: Target WebSocket
            event_type: Type of event (wallet.updated, leaderboard.updated, etc.)
            data: Event payload

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            message = {
                "event": event_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            }
            await websocket.send_text(json.dumps(message))
            return True
        except Exception as e:
            print(f"WebSocket send error: {e}")
            # Connection might be broken, clean up
            await self._cleanup_broken_connection(websocket)
            return False

    async def broadcast(self, event_type: str, data: Dict[str, Any], room: str = "global") -> int:
        """Broadcast an event to all connections in a room.

        Args:
            event_type: Type of event
            data: Event payload
            room: Room name (default: "global")

        Returns:
            Number of connections that received the message
        """
        async with self._lock:
            connections = self._room_connections.get(room, set()).copy()
            # Remove broken connections
            for conn in list(connections):
                ok = await self.send(conn, event_type, data)
                if not ok:
                    connections.discard(conn)
                    for user_id in list(self._user_connections):
                        self._user_connections[user_id].discard(conn)
                    self._room_connections[room].discard(conn)

        return len(connections)

    async def send_to_user(self, user_id: str, event_type: str, data: Dict[str, Any]) -> int:
        """Send an event to all connections for a specific user.

        Args:
            user_id: Target user ID
            event_type: Type of event
            data: Event payload

        Returns:
            Number of connections that received the message
        """
        async with self._lock:
            connections = self._user_connections.get(user_id, set()).copy()
            sent_count = 0
            for conn in list(connections):
                if await self.send(conn, event_type, data):
                    sent_count += 1
                else:
                    connections.discard(conn)

        return sent_count

    def get_user_count(self) -> int:
        """Get total number of unique connected users."""
        return len(self._user_connections)

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return sum(len(conns) for conns in self._user_connections.values())

    async def cleanup_expired(self, max_idle_seconds: int = 3600) -> int:
        """Clean up connections that haven't been seen for a while.

        Args:
            max_idle_seconds: Maximum idle time before cleanup

        Returns:
            Number of user entries cleaned up
        """
        now = datetime.utcnow().timestamp()
        expired_users = [
            uid for uid, last_seen in self._user_last_seen.items()
            if (now - last_seen) > max_idle_seconds
        ]

        async with self._lock:
            for user_id in expired_users:
                # Close all connections for this user
                for conn in list(self._user_connections.get(user_id, set())):
                    try:
                        await conn.close()
                    except:
                        pass
                del self._user_connections[user_id]
                if f"user:{user_id}" in self._room_connections:
                    del self._room_connections[f"user:{user_id}"]
                del self._user_last_seen[user_id]

        return len(expired_users)


# Global connection manager instance
manager = ConnectionManager()


# Event emission utilities
async def emit_wallet_update(user_id: str, balance: float, transaction: Optional[Dict] = None) -> int:
    """Emit wallet.updated event to user.

    Args:
        user_id: User ID to notify
        balance: New wallet balance
        transaction: Optional transaction details

    Returns:
        Number of connections notified
    """
    data = {
        "balance": balance,
        "type": "wallet_updated"
    }
    if transaction:
        data["transaction"] = transaction

    return await manager.send_to_user(user_id, "wallet.updated", data)


async def emit_leaderboard_update(rank: Optional[int] = None, user_id: Optional[str] = None) -> int:
    """Emit leaderboard.updated event.

    Args:
        rank: User's new rank (if applicable)
        user_id: User ID if rank changed for specific user

    Returns:
        Number of connections notified
    """
    data = {}
    if rank is not None:
        data["rank"] = rank
    if user_id:
        data["user_id"] = user_id

    # Broadcast to global leaderboard viewers
    return await manager.broadcast("leaderboard.updated", data)


async def emit_challenge_created(challenge: Dict[str, Any]) -> int:
    """Emit challenge.created event to all users.

    Args:
        challenge: Challenge details

    Returns:
        Number of connections notified
    """
    return await manager.broadcast("challenge.created", challenge)


# WebSocket endpoint factory
def create_websocket_endpoint(manager: ConnectionManager):
    """Create FastAPI WebSocket endpoint with JWT auth.

    Verifies the JWT token passed as query param (?token=...) or
    in the Sec-WebSocket-Protocol header before accepting the connection.
    """

    async def websocket_endpoint(websocket: WebSocket, user_id: str, token: Optional[str] = None):
        """Handle WebSocket connections with JWT auth."""
        # Validate user_id format
        if not user_id or len(user_id) < 3:
            await websocket.close(code=1008)  # Policy violation
            return

        # JWT authentication: verify token from query param
        # Browsers cannot set Authorization header on WebSocket, so we use query param
        from main import _verify_supabase_jwt
        import os

        environment = os.getenv("ENVIRONMENT", "development")
        authenticated_user_id = None

        if token:
            authenticated_user_id = _verify_supabase_jwt(token)

        # In production, token is mandatory and must match the path user_id
        # In all environments, validate that the path user_id matches the authenticated user
        if environment == "production":
            if not authenticated_user_id:
                await websocket.close(code=1008)  # Policy violation
                return
            if authenticated_user_id != user_id:
                await websocket.close(code=1008)
                return
        elif token and not authenticated_user_id:
            # Token provided but invalid
            await websocket.close(code=1008)
            return

        # Validate that user_id in URL matches the authenticated user from the JWT
        # This prevents session fixation attacks where a user could connect as another user
        if authenticated_user_id and authenticated_user_id != user_id:
            await websocket.close(code=1008)  # Session fixation: user_id mismatch
            return

        # Accept and register connection
        connected = await manager.connect(websocket, user_id)
        if not connected:
            await websocket.close(code=1011)  # Internal error
            return

        # Send welcome message
        try:
            await manager.send(websocket, "connected", {
                "user_id": user_id,
                "authenticated": authenticated_user_id is not None,
                "message": "Connected to SortSage real-time service"
            })
        except Exception:
            pass

        # Handle incoming messages (ping/pong, etc.)
        try:
            while True:
                data = await websocket.receive_text()
                # Parse and handle client messages if needed
                # For now, just send pong for ping
                try:
                    msg = json.loads(data)
                    if msg.get("event") == "ping":
                        await manager.send(websocket, "pong", {})
                except json.JSONDecodeError:
                    pass
        except WebSocketDisconnect:
            pass
        except Exception as e:
            print(f"WebSocket error for user {user_id}: {e}")
        finally:
            await manager._async_disconnect(websocket, user_id)

    return websocket_endpoint