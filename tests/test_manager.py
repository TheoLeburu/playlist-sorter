"""
Tests for the playlist operations in ``PlaylistManager`` and the models.

Covers: add song, change song, rename playlist, remove playlist, remove song,
find duplicates, sort playlists, sort songs and shuffle songs.
"""

import random
import unittest

from playlist_sorter.manager import PlaylistError, PlaylistManager
from playlist_sorter.models import Playlist, Song


def build_manager() -> PlaylistManager:
    """Return a manager pre-filled with a small, known set of playlists."""
    workout = Playlist("Workout", [
        Song("Stronger", "Kanye West", "Hip Hop"),
        Song("Eye of the Tiger", "Survivor", "Rock"),
        Song("Halo", "Beyonce", "R&B"),
    ])
    chill = Playlist("Chill", [
        Song("Sunflower", "Post Malone", "Pop"),
        Song("halo", "BEYONCE", "Soul"),  # Same song as in Workout, other case.
    ])
    amapiano = Playlist("amapiano", [
        Song("Water", "Tyla", "Amapiano"),
    ])
    return PlaylistManager([workout, chill, amapiano])


class TestSong(unittest.TestCase):
    """Validation and behaviour of the Song class."""

    def test_fields_are_trimmed(self):
        song = Song("  Halo ", " Beyonce ", " R&B ")
        self.assertEqual((song.name, song.singer, song.genre), ("Halo", "Beyonce", "R&B"))

    def test_empty_field_rejected(self):
        with self.assertRaises(ValueError):
            Song("", "Beyonce", "R&B")
        with self.assertRaises(ValueError):
            Song("Halo", "   ", "R&B")

    def test_reserved_characters_rejected(self):
        with self.assertRaises(ValueError):
            Song("Halo | Live", "Beyonce", "R&B")


class TestAddSong(unittest.TestCase):
    """Feature 1: add a song to a playlist."""

    def setUp(self):
        self.manager = build_manager()

    def test_add_to_existing_playlist(self):
        self.manager.add_song("workout", "Titanium", "David Guetta", "EDM")
        workout = self.manager.find_playlist("Workout")
        self.assertEqual(len(workout), 4)
        self.assertEqual(workout.songs[-1], Song("Titanium", "David Guetta", "EDM"))

    def test_add_to_missing_playlist_raises(self):
        with self.assertRaises(PlaylistError):
            self.manager.add_song("Nope", "Song", "Singer", "Pop")

    def test_add_creates_playlist_when_allowed(self):
        self.manager.add_song("Gospel", "Oceans", "Hillsong", "Gospel", create_if_missing=True)
        self.assertIsNotNone(self.manager.find_playlist("Gospel"))

    def test_invalid_song_does_not_create_playlist(self):
        with self.assertRaises(ValueError):
            self.manager.add_song("Gospel", "", "Hillsong", "Gospel", create_if_missing=True)
        self.assertIsNone(self.manager.find_playlist("Gospel"))


class TestChangeSong(unittest.TestCase):
    """Feature 2: change song name, singer and genre."""

    def setUp(self):
        self.manager = build_manager()

    def test_change_all_details(self):
        self.manager.update_song("Workout", "stronger", "Power", "Kanye", "Rap")
        self.assertEqual(self.manager.find_playlist("Workout").songs[0],
                         Song("Power", "Kanye", "Rap"))

    def test_blank_values_keep_old_details(self):
        self.manager.update_song("Workout", "Stronger", new_genre="Rap")
        self.assertEqual(self.manager.find_playlist("Workout").songs[0],
                         Song("Stronger", "Kanye West", "Rap"))

    def test_change_missing_song_raises(self):
        with self.assertRaises(PlaylistError):
            self.manager.update_song("Workout", "Not Here", "X")


class TestRenameAndRemovePlaylist(unittest.TestCase):
    """Features 3 and 4: rename and remove playlists."""

    def setUp(self):
        self.manager = build_manager()

    def test_rename_playlist(self):
        self.manager.rename_playlist("Chill", "Relax")
        self.assertIsNone(self.manager.find_playlist("Chill"))
        self.assertEqual(len(self.manager.find_playlist("Relax")), 2)

    def test_rename_to_existing_name_raises(self):
        with self.assertRaises(PlaylistError):
            self.manager.rename_playlist("Chill", "workout")

    def test_rename_changing_only_case_allowed(self):
        self.manager.rename_playlist("amapiano", "Amapiano")
        self.assertEqual(self.manager.playlists[2].name, "Amapiano")

    def test_remove_playlist_removes_its_songs(self):
        removed = self.manager.remove_playlist("Workout")
        self.assertEqual(len(removed), 3)
        self.assertEqual([p.name for p in self.manager.playlists], ["Chill", "amapiano"])
        # Halo now only exists once, so it is no longer a duplicate.
        self.assertEqual(self.manager.find_duplicates(), {})

    def test_remove_missing_playlist_raises(self):
        with self.assertRaises(PlaylistError):
            self.manager.remove_playlist("Nope")


class TestRemoveSong(unittest.TestCase):
    """Feature 5: remove a song by playlist name and song name."""

    def setUp(self):
        self.manager = build_manager()

    def test_remove_song(self):
        song = self.manager.remove_song("Workout", "EYE OF THE TIGER")
        self.assertEqual(song.name, "Eye of the Tiger")
        names = [s.name for s in self.manager.find_playlist("Workout").songs]
        self.assertEqual(names, ["Stronger", "Halo"])

    def test_remove_song_missing_playlist(self):
        with self.assertRaises(PlaylistError):
            self.manager.remove_song("Nope", "Halo")

    def test_remove_song_missing_song(self):
        with self.assertRaises(PlaylistError):
            self.manager.remove_song("Workout", "Nope")


class TestDuplicates(unittest.TestCase):
    """Feature 6: find duplicated songs in one or more playlists."""

    def test_duplicate_across_playlists(self):
        manager = build_manager()
        self.assertEqual(manager.find_duplicates(), {"Halo by Beyonce": ["Workout", "Chill"]})
        self.assertEqual(manager.playlists_with_duplicates(), ["Workout", "Chill"])

    def test_duplicate_inside_one_playlist(self):
        manager = PlaylistManager([Playlist("Road Trip", [
            Song("Africa", "Toto", "Rock"),
            Song("Rosanna", "Toto", "Rock"),
            Song("Africa", "Toto", "Rock"),
        ])])
        self.assertEqual(manager.find_duplicates(), {"Africa by Toto": ["Road Trip", "Road Trip"]})
        self.assertEqual(manager.playlists_with_duplicates(), ["Road Trip"])

    def test_same_name_different_singer_not_duplicate(self):
        manager = PlaylistManager([
            Playlist("A", [Song("Hello", "Adele", "Pop")]),
            Playlist("B", [Song("Hello", "Lionel Richie", "Soul")]),
        ])
        self.assertEqual(manager.find_duplicates(), {})


class TestSortAndShuffle(unittest.TestCase):
    """Features 7, 8 and 9: sort playlists, sort songs, shuffle songs."""

    def setUp(self):
        self.manager = build_manager()

    def test_sort_playlists_ascending_case_insensitive(self):
        self.manager.sort_playlists()
        self.assertEqual([p.name for p in self.manager.playlists],
                         ["amapiano", "Chill", "Workout"])

    def test_sort_songs_in_each_playlist(self):
        self.manager.sort_all_songs()
        self.assertEqual([s.name for s in self.manager.find_playlist("Workout").songs],
                         ["Eye of the Tiger", "Halo", "Stronger"])
        self.assertEqual([s.name for s in self.manager.find_playlist("Chill").songs],
                         ["halo", "Sunflower"])

    def test_shuffle_keeps_same_songs(self):
        workout = self.manager.find_playlist("Workout")
        before = sorted(s.name for s in workout.songs)
        self.manager.shuffle_all(random.Random(1))
        self.assertEqual(sorted(s.name for s in workout.songs), before)

    def test_shuffle_changes_order(self):
        # A long playlist makes "same order after shuffle" practically impossible;
        # a seeded generator makes the test repeatable.
        songs = [Song(f"Song {i:02d}", "Singer", "Pop") for i in range(20)]
        manager = PlaylistManager([Playlist("Big", songs)])
        manager.shuffle_all(random.Random(42))
        self.assertNotEqual([s.name for s in manager.playlists[0].songs],
                            [s.name for s in songs])


if __name__ == "__main__":
    unittest.main()
