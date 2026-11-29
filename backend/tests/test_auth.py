"""Test auth_service SHA-256 user verification and OTP flow against Neon DB."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from services.auth_service import (
    login_user,
    register_user,
    verify_otp,
    verify_user_sha_access,
)
from services.db import get_db_connection


def run_test():
    test_email = "sha-verify-test@vidhwanlabs.example"
    # Clean any prior test run
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE email = %s;", (test_email,))
        conn.commit()

    # 1. Register -> generates user_id, SHA-256 key, and OTP
    reg = register_user(email=test_email, password="StrongPassword123", name="Sha Test User")
    uid = reg["user_id"]
    sha = reg["user_sha_key"]
    assert len(sha) == 64, f"Expected 64-hex SHA-256 key, got {len(sha)}"

    # 2. Before OTP verification, access must be denied
    try:
        verify_user_sha_access(uid, sha)
        raise AssertionError("Unverified user should be denied")
    except PermissionError:
        pass

    # 3. Verify registration OTP
    ver = verify_otp(email=test_email, otp=reg["otp_code"], provided_sha_key=sha)
    assert ver["verified"] is True

    # 4. Valid user_id + matching SHA key succeeds
    ok = verify_user_sha_access(uid, sha)
    assert ok["authorized"] is True and ok["email"] == test_email

    # 5. Tampered SHA key is rejected!
    try:
        verify_user_sha_access(uid, "0" * 64)
        raise AssertionError("Tampered SHA key should be rejected")
    except PermissionError:
        pass

    # 6. Login issues fresh OTP and keeps same SHA key
    log = login_user(email=test_email, password="StrongPassword123")
    assert log["user_sha_key"] == sha
    ver2 = verify_otp(email=test_email, otp=log["otp_code"], provided_sha_key=sha)
    assert ver2["verified"] is True

    # Clean up test user
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE email = %s;", (test_email,))
        conn.commit()

    print("AUTH + SHA-256 + OTP NEON TEST PASSED!")


if __name__ == "__main__":
    run_test()
