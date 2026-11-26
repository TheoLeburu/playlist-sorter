# Tests the menu from start to finish. The answers list "types" for the user
# and everything printed is saved so we can check it.

import unittest

from playlist_sorter.console import ConsoleApp
from playlist_sorter.manager import PlaylistManager


def run_session(answers, manager=None):
    """Runs the app with the given answers. Returns the app and what was printed.
    pause is off so the tests don't need to press Enter after every option."""
    inputs = iter(answers)
    printed = []
    app = ConsoleApp(manager=manager or PlaylistManager(),
                     input_func=lambda _prompt: next(inputs),
                     output_func=lambda *args: printed.append(" ".join(map(str, args))),
                     pause=False)
    app.run()
    return app, "\n".join(printed)


class TestConsole(unittest.TestCase):
    """Login and menu tests."""

    def test_login_then_add_song_then_exit(self):
        app, out = run_session([
            "user123", "Givemetheykey123",                # login
            "1", "Chill", "y", "Halo", "Beyonce", "R&B",  # add song, make new playlist
            "0",                                          # log out
        ])
        self.assertIn("you are logged in", out)
        self.assertIn("OK: added 'Halo by Beyonce [R&B]' to 'Chill'", out)
        self.assertEqual(len(app.manager.find_playlist("Chill")), 1)

    def test_retry_after_wrong_password(self):
        _, out = run_session(["user123", "nope", "user123", "Givemetheykey123", "0"])
        self.assertIn("2 tries left", out)
        self.assertIn("you are logged in", out)

    def test_three_failures_lock_and_user_can_quit(self):
        _, out = run_session(["a", "1", "b", "2", "c", "3", "q"])
        self.assertIn("Locked for 5m 00s", out)
        self.assertNotIn("Choose (0-12)", out)
        self.assertNotIn("you are logged in", out)

    def test_invalid_option_and_friendly_error(self):
        _, out = run_session(["user123", "Givemetheykey123", "99", "3", "0"])
        self.assertIn("pick a number from the menu", out)
        self.assertIn("no playlists yet", out)

    def test_error_from_manager_is_shown_not_crash(self):
        manager = PlaylistManager()
        manager.add_song("Chill", "Halo", "Beyonce", "R&B", create_if_missing=True)
        _, out = run_session(["user123", "Givemetheykey123",
                              "5", "Chill", "Missing Song", "0"], manager)
        self.assertIn("Error: Song 'Missing Song' is not in playlist 'Chill'.", out)

    def test_status_line_counts(self):
        manager = PlaylistManager()
        manager.add_song("A", "Halo", "Beyonce", "R&B", create_if_missing=True)
        manager.add_song("A", "Water", "Tyla", "Amapiano")
        _, out = run_session(["user123", "Givemetheykey123", "0"], manager)
        self.assertIn("1 playlists | 2 songs", out)


if __name__ == "__main__":
    unittest.main()
