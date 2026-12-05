"""Password hashing with Argon2id (owner: Authentication & MFA).

Working baseline so login and RBAC can be tested from day one.
Uses argon2-cffi's default Argon2id parameters (RFC 9106 recommendations)."""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_ph = PasswordHasher()


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, plain)
    except (VerifyMismatchError, InvalidHashError):
        return False
