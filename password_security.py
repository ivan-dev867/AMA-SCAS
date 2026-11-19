import hashlib
import hmac
import secrets


_HASH_ALGORITHM = "pbkdf2_sha256"
_HASH_ITERATIONS = 600_000
_SALT_BYTES = 16
_HASH_BYTES = 32


def hash_password(password):
    salt = secrets.token_bytes(_SALT_BYTES)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _HASH_ITERATIONS, dklen=_HASH_BYTES
    )
    return f"{_HASH_ALGORITHM}${_HASH_ITERATIONS}${salt.hex()}${password_hash.hex()}"


def verify_password(password, stored_password):
    parsed_hash = _parse_password_hash(stored_password)
    if parsed_hash is None:
        return False
    iterations, salt, expected_hash = parsed_hash
    actual_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=_HASH_BYTES
    )
    return hmac.compare_digest(actual_hash, expected_hash)


def _parse_password_hash(stored_password):
    if not isinstance(stored_password, str):
        return None
    try:
        algorithm, iterations_text, salt_hex, hash_hex = stored_password.split("$")
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
    except ValueError:
        return None

    if (
        algorithm != _HASH_ALGORITHM
        or not 100_000 <= iterations <= _HASH_ITERATIONS
        or not salt
        or len(expected_hash) != _HASH_BYTES
    ):
        return None
    return iterations, salt, expected_hash


def migrate_plaintext_passwords(connection):
    cursor = connection.cursor()
    cursor.execute("SELECT id, password FROM users")
    for user_id, stored_password in cursor.fetchall():
        if not isinstance(stored_password, str) or _parse_password_hash(stored_password):
            continue
        cursor.execute(
            "UPDATE users SET password = ? WHERE id = ?",
            (hash_password(stored_password), user_id),
        )
