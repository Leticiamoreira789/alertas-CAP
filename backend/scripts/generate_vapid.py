"""Gera um par de chaves VAPID e imprime as linhas para o .env.

Uso: python scripts/generate_vapid.py [email]
"""
import base64
import sys

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid


def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def generate(email: str = "admin@example.com") -> dict[str, str]:
    v = Vapid()
    v.generate_keys()
    priv = v.private_key.private_numbers().private_value.to_bytes(32, "big")
    pub = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return {"VAPID_PUBLIC_KEY": b64url(pub), "VAPID_PRIVATE_KEY": b64url(priv), "VAPID_CLAIM_EMAIL": email}


if __name__ == "__main__":
    for k, val in generate(sys.argv[1] if len(sys.argv) > 1 else "admin@example.com").items():
        print(f"{k}={val}")
