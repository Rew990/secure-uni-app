"""TOTP multi-factor authentication (owner: Authentication & MFA).

Interface the rest of the app relies on. Implement with PyOTP so codes work
with Microsoft Authenticator. Login already calls `verify_totp` for any user
whose `mfa_enabled` is True.

The secret is stored encrypted (app.security.crypto.encrypt_field); the
/auth/mfa/setup and /auth/mfa/verify routes live in app/routers/auth.py, and
login, MFA verify and password reset are rate limited to 5/minute (SlowApi).
"""

import pyotp
import time
import hmac


def generate_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(secret: str, username: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name="SecureUni")


def verify_totp(secret: str, code: str) -> bool:
    return pyotp.TOTP(secret).verify(code, valid_window=1)

def accepted_step(secret: str, code: str, last_step: int | None) -> int | None:
    totp = pyotp.TOTP(secret)
    now = int(time.time() // totp.interval)
    for step in (now - 1, now, now + 1):
        if last_step is not None and step <= last_step:
            continue
        if hmac.compare_digest(totp.generate_otp(step), code):
            return step
    return None