from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

keys = Path(__file__).resolve().parent.parent / "keys"
keys.mkdir(exist_ok=True)
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

(keys / "jwt_private.pem").write_bytes(key.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
))
(keys / "jwt_public.pem").write_bytes(key.public_key().public_bytes(
    serialization.Encoding.PEM,
    serialization.PublicFormat.SubjectPublicKeyInfo,
))
