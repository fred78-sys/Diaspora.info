from app.auth import create_password_hash, verify_password, hash_token

def test_password_hash_verifies_and_is_not_plaintext():
    hashed = create_password_hash("a-strong-development-password")
    assert hashed != "a-strong-development-password"
    assert verify_password("a-strong-development-password", hashed)
    assert not verify_password("wrong-password", hashed)

def test_token_hash_is_stable_and_not_raw():
    value = "a-long-random-session-token"
    assert hash_token(value) == hash_token(value)
    assert hash_token(value) != value
