"""secure-llm style weight vault: AES-256-GCM (default) or AES-128-GCM.
AAD binds name + plaintext SHA-256, so a swapped/tampered blob fails before load."""
import hashlib, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class WeightVault:
    def __init__(self, key: bytes):
        if len(key) not in (16, 32):
            raise ValueError("key must be 16 (AES-128-GCM) or 32 (AES-256-GCM) bytes")
        self.aead, self.bits = AESGCM(key), len(key) * 8

    def seal(self, name: str, data: bytes) -> bytes:
        h = hashlib.sha256(data).hexdigest()
        nonce = os.urandom(12)
        aad = json.dumps({"name": name, "sha256": h, "alg": f"AES-{self.bits}-GCM"}).encode()
        ct = self.aead.encrypt(nonce, data, aad)
        return len(aad).to_bytes(4, "big") + aad + nonce + ct

    def open(self, name: str, blob: bytes) -> bytes:
        n = int.from_bytes(blob[:4], "big"); aad = blob[4:4 + n]
        meta = json.loads(aad)
        if meta["name"] != name:
            raise ValueError("name mismatch")
        data = self.aead.decrypt(blob[4 + n:16 + n], blob[16 + n:], aad)
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            raise ValueError("fingerprint mismatch")
        return data
