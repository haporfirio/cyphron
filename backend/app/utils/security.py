from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
import secrets

password_hash = PasswordHash((BcryptHasher(),))


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)
