"""Generate the QA Ed25519 keypair for signing GHL webhooks. Usage: genkeys.py DIR"""
import base64, os, sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization as s

d = sys.argv[1]
os.makedirs(d, exist_ok=True)
k = Ed25519PrivateKey.generate()
with open(os.path.join(d, "ghl_ed25519_private.pem"), "wb") as f:
    f.write(k.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption()))
os.chmod(os.path.join(d, "ghl_ed25519_private.pem"), 0o600)
pub = k.public_key().public_bytes(s.Encoding.DER, s.PublicFormat.SubjectPublicKeyInfo)
with open(os.path.join(d, "ghl_ed25519_public.b64"), "w") as f:
    f.write(base64.b64encode(pub).decode())
print("QA keypair written to", d)
