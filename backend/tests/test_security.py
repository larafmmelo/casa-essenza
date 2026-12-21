from app.core.security import hash_password, verify_password


def test_password_is_hashed_not_stored_as_plain_text() -> None:
    password_hash = hash_password("senha-segura-123")

    assert password_hash != "senha-segura-123"
    assert password_hash.startswith("$argon2")


def test_verify_password_accepts_correct_password() -> None:
    password_hash = hash_password("senha-segura-123")

    assert verify_password("senha-segura-123", password_hash) is True


def test_verify_password_rejects_wrong_password() -> None:
    password_hash = hash_password("senha-segura-123")

    assert verify_password("outra-senha-456", password_hash) is False


def test_verify_password_returns_false_for_malformed_hash() -> None:
    assert verify_password("qualquer-senha", "isto-nao-e-um-hash") is False
