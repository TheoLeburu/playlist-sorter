"""
End-to-end tests of the console interface.

Keyboard input is replaced by a list of scripted answers and screen output is
captured into a list, so a whole user session can be run automatically.
"""

import unittest

from playlist_sorter.console import ConsoleApp
from playlist_sorter.manager import PlaylistManager


def run_session(answers, manager=None):
    """Run the app with scripted answers and return (app, all printed text)."""
    inputs = iter(answers)
    printed = []
    app = ConsoleApp(manager=manager or PlaylistManager(),
                     input_func=lambda _prompt: next(inputs),
                     output_func=lambda *args: printed.append(" ".join(map(str, args))))
    app.run()
    return app, "\n".join(printed)


class TestConsole(unittest.TestCase):
    """Login flow and menu dispatch."""

    def test_login_then_add_song_then_exit(self):
        app, out = run_session([
            "user123", "Givemetheykey123",          # login
            "2", "Chill", "y", "Halo", "Beyonce", "R&B",  # add song, create playlist
            "0",                                    # exit
        ])
        self.assertIn("Login successful", out)
        self.assertIn("Added 'Halo by Beyonce [R&B]' to 'Chill'", out)
        self.assertEqual(len(app.manager.find_playlist("Chill")), 1)

    def test_retry_after_wrong_password(self):
        _, out = run_session(["user123", "nope", "user123", "Givemetheykey123", "0"])
        self.assertIn("2 attempt(s) left", out)
        self.assertIn("Login successful", out)

    def test_three_failures_lock_and_user_can_quit(self):
        _, out = run_session(["a", "1", "b", "2", "c", "3", "q"])
        self.assertIn("Account locked", out)
        self.assertIn("Try again in 5m 00s", out)
        self.assertNotIn("MAIN MENU", out)

    def test_invalid_option_and_friendly_error(self):
        _, out = run_session(["user123", "Givemetheykey123", "99", "4", "0"])
        self.assertIn("Invalid option", out)
        self.assertIn("There are no playlists yet", out)

    def test_error_from_manager_is_shown_not_crash(self):
        manager = PlaylistManager()
        manager.add_song("Chill", "Halo", "Beyonce", "R&B", create_if_missing=True)
        _, out = run_session(["user123", "Givemetheykey123",
                              "6", "Chill", "Missing Song", "0"], manager)
        self.assertIn("Error: Song 'Missing Song' is not in playlist 'Chill'.", out)


if __name__ == "__main__":
    unittest.main()
