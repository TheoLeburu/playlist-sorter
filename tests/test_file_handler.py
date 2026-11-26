"""
Tests for loading playlists from a file and exporting them to a file.

Each test works inside a temporary folder that is deleted afterwards, so the
real ``playlists.txt`` is never touched.
"""

import os
import tempfile
import unittest

from playlist_sorter.file_handler import PlaylistFileError, PlaylistFileHandler
from playlist_sorter.manager import PlaylistManager
from playlist_sorter.models import Song


class TestFileHandler(unittest.TestCase):
    """Load ("download") and export features."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "lists.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text: str) -> None:
        """Helper: write text to the temporary playlist file."""
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_load_valid_file(self):
        self.write("# comment\n\nWorkout: Stronger | Kanye West | Hip Hop; "
                   "Halo | Beyonce | R&B\nEmpty:\n")
        playlists = PlaylistFileHandler.load(self.path)
        self.assertEqual([p.name for p in playlists], ["Workout", "Empty"])
        self.assertEqual(playlists[0].songs[1], Song("Halo", "Beyonce", "R&B"))
        self.assertEqual(len(playlists[1]), 0)

    def test_missing_file_raises(self):
        with self.assertRaises(PlaylistFileError):
            PlaylistFileHandler.load(os.path.join(self.tmp.name, "missing.txt"))

    def test_bad_song_line_raises_with_line_number(self):
        self.write("Workout: Stronger | Kanye West\n")
        with self.assertRaisesRegex(PlaylistFileError, "Line 1"):
            PlaylistFileHandler.load(self.path)

    def test_line_without_colon_raises(self):
        self.write("Just some text\n")
        with self.assertRaises(PlaylistFileError):
            PlaylistFileHandler.load(self.path)

    def test_export_one_line_per_playlist(self):
        manager = PlaylistManager()
        manager.add_song("Chill", "Halo", "Beyonce", "R&B", create_if_missing=True)
        manager.add_song("Chill", "Sunflower", "Post Malone", "Pop")
        manager.add_song("Rock", "Africa", "Toto", "Rock", create_if_missing=True)
        self.assertEqual(manager.export_to_file(self.path), 2)

        with open(self.path, encoding="utf-8") as handle:
            lines = [l.rstrip("\n") for l in handle if l.strip() and not l.startswith("#")]
        self.assertEqual(lines, [
            "Chill: Halo | Beyonce | R&B; Sunflower | Post Malone | Pop",
            "Rock: Africa | Toto | Rock",
        ])

    def test_export_then_load_round_trip(self):
        manager = PlaylistManager()
        manager.add_song("Mix", "Water", "Tyla", "Amapiano", create_if_missing=True)
        manager.export_to_file(self.path)

        reloaded = PlaylistManager()
        reloaded.load_from_file(self.path)
        self.assertEqual(reloaded.playlists[0].songs, [Song("Water", "Tyla", "Amapiano")])

    def test_load_merges_into_existing_playlist(self):
        manager = PlaylistManager()
        manager.add_song("Workout", "Titanium", "David Guetta", "EDM", create_if_missing=True)
        self.write("workout: Stronger | Kanye West | Hip Hop\n")
        manager.load_from_file(self.path)
        self.assertEqual(len(manager.playlists), 1)
        self.assertEqual(len(manager.playlists[0]), 2)


if __name__ == "__main__":
    unittest.main()
