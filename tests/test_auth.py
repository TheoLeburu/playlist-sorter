"""
Tests for user authentication (feature: login with 3-attempt / 5-minute lock).

A ``FakeClock`` replaces the real clock so the five-minute lockout can be
tested instantly by moving time forward by hand.
"""

import unittest

from playlist_sorter.auth import Authenticator, LoginResult


class FakeClock:
    """A controllable clock: call it to read the time, use ``advance`` to move it."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestAuthenticator(unittest.TestCase):
    """Checks valid login, invalid login, lockout and lock expiry."""

    def setUp(self):
        """Create a fresh authenticator with a fake clock before every test."""
        self.clock = FakeClock()
        self.auth = Authenticator(clock=self.clock)

    def test_valid_credentials_succeed(self):
        self.assertIs(self.auth.login("user123", "Givemetheykey123"), LoginResult.SUCCESS)

    def test_username_with_spaces_is_trimmed(self):
        self.assertIs(self.auth.login("  user123  ", "Givemetheykey123"), LoginResult.SUCCESS)

    def test_wrong_password_fails(self):
        self.assertIs(self.auth.login("user123", "wrong"), LoginResult.FAILED)
        self.assertEqual(self.auth.attempts_left, 2)

    def test_wrong_username_fails(self):
        self.assertIs(self.auth.login("admin", "Givemetheykey123"), LoginResult.FAILED)

    def test_password_is_case_sensitive(self):
        self.assertIs(self.auth.login("user123", "givemetheykey123"), LoginResult.FAILED)

    def test_third_failure_locks_account(self):
        self.auth.login("user123", "bad1")
        self.auth.login("user123", "bad2")
        self.assertIs(self.auth.login("user123", "bad3"), LoginResult.LOCKED)
        self.assertTrue(self.auth.is_locked())
        self.assertEqual(self.auth.seconds_remaining(), 300)

    def test_correct_password_rejected_while_locked(self):
        for _ in range(3):
            self.auth.login("user123", "bad")
        self.clock.advance(299)  # Still 1 second of lock left.
        self.assertIs(self.auth.login("user123", "Givemetheykey123"), LoginResult.LOCKED)

    def test_lock_expires_after_five_minutes(self):
        for _ in range(3):
            self.auth.login("user123", "bad")
        self.clock.advance(300)
        self.assertFalse(self.auth.is_locked())
        self.assertEqual(self.auth.attempts_left, 3)
        self.assertIs(self.auth.login("user123", "Givemetheykey123"), LoginResult.SUCCESS)

    def test_success_resets_failed_counter(self):
        self.auth.login("user123", "bad")
        self.auth.login("user123", "Givemetheykey123")
        self.assertEqual(self.auth.failed_attempts, 0)


if __name__ == "__main__":
    unittest.main()
