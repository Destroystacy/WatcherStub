# ops/crypto.py
import hashlib, hmac, os, json

def _key() -> bytes:
    k = os.getenv("ATTEST_KEY", "")
    if not k:
        # dev fallback only; set ATTEST_KEY in production
        k = "dev-attest-key"
    return k.encode()

def canonical(obj) -> bytes:
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()

def sign_record(payload: dict) -> dict:
    data = canonical(payload)
    sig = hmac.new(_key(), data, hashlib.sha256).hexdigest()
    return {"payload": payload, "sig_alg": "HMAC-SHA256", "sig": sig}

def verify_record(record: dict) -> bool:
    expected = hmac.new(_key(), canonical(record["payload"]), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, record.get("sig", ""))