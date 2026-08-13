from app.core.crypto import decrypt_token, encrypt_token


def test_encrypt_decrypt_round_trip():
    plaintext = "ya29.a0AfH6SMB_example_refresh_token"
    ciphertext = encrypt_token(plaintext)
    assert ciphertext != plaintext
    assert decrypt_token(ciphertext) == plaintext


def test_ciphertext_is_not_plaintext_substring():
    # Sanity check this isn't a no-op/identity "encryption".
    plaintext = "super-secret-token-value"
    ciphertext = encrypt_token(plaintext)
    assert plaintext not in ciphertext
