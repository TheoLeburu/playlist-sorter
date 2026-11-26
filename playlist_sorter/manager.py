"""
manager.py
==========

Business logic for the Music Playlist Sorter.

``PlaylistManager`` owns the collection of playlists and implements every
system operation from the specification (add, change, rename, remove,
duplicates, sort, shuffle, load and export). It never reads from the keyboard
or prints to the screen; that is the job of ``console.py``. Separating logic
from input/output is what makes the automated tests possible.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional

from .file_handler import PlaylistFileHandler
from .models import Playlist, Song


class PlaylistError(Exception):
    """Raised when an operation cannot be completed, e.g. a missing playlist."""


class PlaylistManager:
    """Stores all playlists and provides the operations a user can perform.

    Attributes:
        playlists (List[Playlist]): All playlists, in display order. A list is
            used (rather than a dict) so the order can be sorted and preserved.
    """

    def __init__(self, playlists: Optional[List[Playlist]] = None) -> None:
        """Create a manager, optionally starting with some playlists."""
        self.playlists: List[Playlist] = list(playlists) if playlists else []

    # ------------------------------------------------------------------ #
    # Helper (private) methods
    # ------------------------------------------------------------------ #
    def find_playlist(self, name: str) -> Optional[Playlist]:
        """Return the playlist with this name (case-insensitive) or ``None``."""
        target = name.strip().lower()
        return next((p for p in self.playlists if p.name.lower() == target), None)

    def _get_playlist(self, name: str) -> Playlist:
        """Like ``find_playlist`` but raises an error when it is missing.

        Raises:
            PlaylistError: If no playlist has this name.
        """
        playlist = self.find_playlist(name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{name.strip()}' does not exist.")
        return playlist

    def _get_song(self, playlist: Playlist, song_name: str) -> Song:
        """Return a song from a playlist or raise ``PlaylistError``."""
        song = playlist.find_song(song_name)
        if song is None:
            raise PlaylistError(
                f"Song '{song_name.strip()}' is not in playlist '{playlist.name}'.")
        return song

    # ------------------------------------------------------------------ #
    # File operations
    # ------------------------------------------------------------------ #
    def load_from_file(self, path: str) -> int:
        """Load playlists from a file and merge them into the collection.

        If a playlist with the same name already exists, the songs from the
        file are appended to it instead of creating a second playlist with
        the same name.

        Args:
            path: The text file to read.

        Returns:
            The number of playlists read from the file.
        """
        loaded = PlaylistFileHandler.load(path)
        for playlist in loaded:
            existing = self.find_playlist(playlist.name)
            if existing:
                existing.songs.extend(playlist.songs)
            else:
                self.playlists.append(playlist)
        return len(loaded)

    def export_to_file(self, path: str) -> int:
        """Write all playlists and their songs to a text file.

        Returns:
            The number of playlists written.
        """
        return PlaylistFileHandler.export(path, self.playlists)

    # ------------------------------------------------------------------ #
    # Feature 1: add a song (creating the playlist if needed)
    # ------------------------------------------------------------------ #
    def create_playlist(self, name: str) -> Playlist:
        """Create a new empty playlist.

        Raises:
            PlaylistError: If a playlist with that name already exists.
        """
        if self.find_playlist(name):
            raise PlaylistError(f"Playlist '{name.strip()}' already exists.")
        playlist = Playlist(name)
        self.playlists.append(playlist)
        return playlist

    def add_song(self, playlist_name: str, name: str, singer: str, genre: str,
                 create_if_missing: bool = False) -> Song:
        """Add a new song to a playlist.

        Args:
            playlist_name:     The playlist to add to.
            name, singer, genre: The song details.
            create_if_missing: When ``True`` a new playlist is created if the
                               name does not exist yet.

        Returns:
            The newly created ``Song``.

        Raises:
            PlaylistError: If the playlist is missing and ``create_if_missing``
                is ``False``.
            ValueError: If any song detail is empty.
        """
        song = Song(name, singer, genre)  # Validate first so nothing half-happens.
        playlist = self.find_playlist(playlist_name)
        if playlist is None:
            if not create_if_missing:
                raise PlaylistError(f"Playlist '{playlist_name.strip()}' does not exist.")
            playlist = self.create_playlist(playlist_name)
        playlist.add_song(song)
        return song

    # ------------------------------------------------------------------ #
    # Feature 2: change song details
    # ------------------------------------------------------------------ #
    def update_song(self, playlist_name: str, song_name: str,
                    new_name: Optional[str] = None, new_singer: Optional[str] = None,
                    new_genre: Optional[str] = None) -> Song:
        """Change the name, singer and/or genre of a song.

        Blank or ``None`` values leave that detail unchanged.

        Returns:
            The updated ``Song``.

        Raises:
            PlaylistError: If the playlist or song does not exist.
        """
        playlist = self._get_playlist(playlist_name)
        song = self._get_song(playlist, song_name)
        song.update(new_name, new_singer, new_genre)
        return song

    # ------------------------------------------------------------------ #
    # Feature 3: rename a playlist
    # ------------------------------------------------------------------ #
    def rename_playlist(self, old_name: str, new_name: str) -> Playlist:
        """Rename a playlist.

        Raises:
            PlaylistError: If the old playlist does not exist, or another
                playlist already uses the new name.
        """
        playlist = self._get_playlist(old_name)
        clash = self.find_playlist(new_name)
        # Allow changing only the capitalisation of the same playlist.
        if clash is not None and clash is not playlist:
            raise PlaylistError(f"A playlist called '{new_name.strip()}' already exists.")
        playlist.rename(new_name)
        return playlist

    # ------------------------------------------------------------------ #
    # Feature 4: remove a playlist and all of its songs
    # ------------------------------------------------------------------ #
    def remove_playlist(self, name: str) -> Playlist:
        """Delete a playlist together with every song in it.

        Returns:
            The removed playlist (so the caller can report how many songs
            were deleted).
        """
        playlist = self._get_playlist(name)
        self.playlists.remove(playlist)
        return playlist

    # ------------------------------------------------------------------ #
    # Feature 5: remove a song from a playlist
    # ------------------------------------------------------------------ #
    def remove_song(self, playlist_name: str, song_name: str) -> Song:
        """Remove a named song from a named playlist.

        Raises:
            PlaylistError: If the playlist or song does not exist.
        """
        playlist = self._get_playlist(playlist_name)
        self._get_song(playlist, song_name)  # Gives a friendly error if missing.
        return playlist.remove_song(song_name)

    # ------------------------------------------------------------------ #
    # Feature 6: find duplicated songs
    # ------------------------------------------------------------------ #
    def find_duplicates(self) -> Dict[str, List[str]]:
        """Find songs that appear more than once across all playlists.

        A song counts as duplicated if it appears twice in the same playlist
        OR once in each of two or more playlists. Songs are matched by name
        and singer, ignoring case (see ``Song.key``).

        Returns:
            A dictionary mapping a readable song label (``"Halo by Beyonce"``)
            to the list of playlist names that contain it. A playlist name is
            repeated if the song appears in it more than once, which shows the
            user exactly where the copies are. Only duplicated songs are
            included.
        """
        # occurrences: song key -> list of playlist names holding that song.
        occurrences: Dict[tuple, List[str]] = {}
        labels: Dict[tuple, str] = {}
        for playlist in self.playlists:
            for song in playlist.songs:
                occurrences.setdefault(song.key(), []).append(playlist.name)
                labels.setdefault(song.key(), f"{song.name} by {song.singer}")

        return {labels[key]: names for key, names in occurrences.items() if len(names) > 1}

    def playlists_with_duplicates(self) -> List[str]:
        """Return the unique names of playlists that hold a duplicated song.

        The order follows the order of ``self.playlists``.
        """
        involved = {name for names in self.find_duplicates().values() for name in names}
        return [p.name for p in self.playlists if p.name in involved]

    # ------------------------------------------------------------------ #
    # Features 7-9: sort and shuffle
    # ------------------------------------------------------------------ #
    def sort_playlists(self) -> None:
        """Sort the playlists themselves by name, A to Z (case-insensitive)."""
        self.playlists.sort(key=lambda playlist: playlist.name.lower())

    def sort_all_songs(self) -> None:
        """Sort the songs inside every playlist by song name, A to Z."""
        for playlist in self.playlists:
            playlist.sort_songs()

    def shuffle_all(self, rng: Optional[random.Random] = None) -> None:
        """Shuffle the songs inside every playlist.

        Args:
            rng: Optional seeded random generator (used by the tests).
        """
        for playlist in self.playlists:
            playlist.shuffle(rng)
