import json
import base64
from typing import List, Any, Dict, Optional
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

from agents.memory.session import SessionABC
from agents.items import TResponseInputItem
from agent_trees.core.logger import internal_logger as logger


def _ensure_fernet_key_bytes(master_key: str) -> bytes:
    """
    Accept either a Fernet key (urlsafe-b64, 32 bytes after decode) or a raw string.
    Returns raw bytes suitable for HKDF input.
    """
    if not master_key:
        raise ValueError("ENCRYPTION_KEY missing; required for EncryptedSession.")
    try:
        key_bytes = base64.urlsafe_b64decode(master_key)
        if len(key_bytes) == 32:
            return key_bytes
    except Exception:
        pass
    return master_key.encode("utf-8")


def _derive_session_fernet_key(master_key_bytes: bytes, session_id: str) -> Fernet:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=session_id.encode("utf-8"),
        info=b"agents.session-store.hkdf.v1",
    )
    derived = hkdf.derive(master_key_bytes)
    return Fernet(base64.urlsafe_b64encode(derived))


def _to_json_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, separators=(",", ":"), default=str
    ).encode("utf-8")


def _from_json_bytes(data: bytes) -> Dict[str, Any]:
    return json.loads(data.decode("utf-8"))


class EncryptedSession(SessionABC):
    """
    Session wrapper that encrypts all items with Fernet, enforces TTL,
    and actively purges expired sessions.
    """

    def __init__(
        self,
        session_id: str,
        underlying_session: SessionABC,
        encryption_key: str,
        ttl: int = 600,
    ):
        """
        Args:
            session_id: ID for this session
            underlying_session: The real session store (e.g. SQLiteSession)
            encryption_key: Master key (Fernet key or raw secret)
            ttl: Token time-to-live in seconds (default 10 min)
        """
        self.session_id = session_id
        self.underlying_session = underlying_session
        self.ttl = ttl
        master = _ensure_fernet_key_bytes(encryption_key)
        self.cipher = _derive_session_fernet_key(master, session_id)
        self._kid = "hkdf-v1"
        self._ver = 1

    def _wrap(self, item: TResponseInputItem) -> Dict[str, Any]:
        if isinstance(item, dict):
            payload = item
        elif hasattr(item, "model_dump"):
            payload = item.model_dump()
        elif hasattr(item, "__dict__"):
            payload = item.__dict__
        else:
            payload = dict(item)

        token = self.cipher.encrypt(_to_json_bytes(payload)).decode("utf-8")
        return {"__enc__": 1, "v": self._ver, "kid": self._kid, "payload": token}

    def _unwrap(self, item: TResponseInputItem) -> Optional[TResponseInputItem]:
        if not (isinstance(item, dict) and item.get("__enc__") == 1):
            return item
        try:
            token = item["payload"].encode("utf-8")
            plaintext = self.cipher.decrypt(token, ttl=self.ttl)
            original = _from_json_bytes(plaintext)
            return original
        except InvalidToken:
            # Expired or tampered
            logger.info(
                "Session %s: token expired -> clearing session", self.session_id
            )
            return None

    async def get_items(self, limit: int | None = None) -> List[TResponseInputItem]:
        encrypted_items = await self.underlying_session.get_items(limit)
        valid_items = []
        purge = False
        for enc in encrypted_items:
            item = self._unwrap(enc)
            if item is not None:
                valid_items.append(item)
            else:
                purge = True
        if purge:
            await self.clear_session()
        return valid_items

    async def add_items(self, items: List[TResponseInputItem]) -> None:
        wrapped = [self._wrap(it) for it in items]
        await self.underlying_session.add_items(wrapped)

    async def pop_item(self) -> Optional[TResponseInputItem]:
        enc = await self.underlying_session.pop_item()
        if not enc:
            return None
        item = self._unwrap(enc)
        if item is None:
            await self.clear_session()
        return item

    async def clear_session(self) -> None:
        await self.underlying_session.clear_session()
