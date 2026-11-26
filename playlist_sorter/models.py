"""
models.py
=========

Domain classes for the Music Playlist Sorter.

This module contains the two core data classes of the system:

* ``Song``     - a single track described by its name, singer and genre.
* ``Playlist`` - a named, ordered collection of ``Song`` objects together
                 with the operations that act on one playlist only
                 (add, find, remove, sort, shuffle).

Keeping these classes free of any input/output code means they can be
re-used by the console interface, the file handler and the automated tests.
"""

from __future__ import annotations

import random
from typing import List, Optional


class Song:
    """A single song in a playlist.

    Attributes:
        name (str):   The title of the song, e.g. ``"Halo"``.
        singer (str): The artist who performs the song, e.g. ``"Beyonce"``.
        genre (str):  The song type / genre, e.g. ``"R&B"``.
    """

    def __init__(self, name: str, singer: str, genre: str) -> None:
        """Create a new song after validating every field.

        Args:
            name:   Song title. Must not be empty.
            singer: Singer name. Must not be empty.
            genre:  Song type / genre. Must not be empty.

        Raises:
            ValueError: If any field is empty or only whitespace.
        """
        self.name = self._clean(name, "Song name")
        self.singer = self._clean(singer, "Singer name")
        self.genre = self._clean(genre, "Genre")

    @staticmethod
    def _clean(value: str, field_label: str) -> str:
        """Strip surrounding spaces from a field and check it is not empty.

        This is a *static* helper because it does not need any instance data.

        Args:
            value:       The raw text entered by the user or read from a file.
            field_label: A friendly name for the field, used in the error text.

        Returns:
            The trimmed value.

        Raises:
            ValueError: If the trimmed value is empty, or contains the
                characters ``|`` or ``;`` which are reserved by the file format.
        """
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError(f"{field_label} cannot be empty.")
        if "|" in cleaned or ";" in cleaned:
            raise ValueError(f"{field_label} cannot contain '|' or ';'.")
        return cleaned

    def update(self, name: Optional[str] = None, singer: Optional[str] = None,
               genre: Optional[str] = None) -> None:
        """Change one or more details of the song.

        Any argument left as ``None`` (or an empty string) keeps its old value,
        so the user can change just the singer, for example.

        Args:
            name:   New song name, or ``None`` to keep the current one.
            singer: New singer name, or ``None`` to keep the current one.
            genre:  New genre, or ``None`` to keep the current one.
        """
        if name:
            self.name = self._clean(name, "Song name")
        if singer:
            self.singer = self._clean(singer, "Singer name")
        if genre:
            self.genre = self._clean(genre, "Genre")

    def key(self) -> tuple:
        """Return a case-insensitive identity used to detect duplicates.

        Two songs are treated as the *same* song when both the name and the
        singer match, ignoring upper/lower case. Genre is ignored because the
        same track can be tagged differently in two playlists.

        Returns:
            A ``(name, singer)`` tuple in lower case.
        """
        return (self.name.lower(), self.singer.lower())

    def to_line(self) -> str:
        """Return the song in the ``name | singer | genre`` text format."""
        return f"{self.name} | {self.singer} | {self.genre}"

    def __str__(self) -> str:
        """Human-friendly text used when printing songs on screen."""
        return f"{self.name} by {self.singer} [{self.genre}]"

    def __repr__(self) -> str:
        """Developer-friendly text used in debugging and test failures."""
        return f"Song({self.name!r}, {self.singer!r}, {self.genre!r})"

    def __eq__(self, other: object) -> bool:
        """Two songs are equal when every field matches exactly."""
        if not isinstance(other, Song):
            return NotImplemented
        return (self.name, self.singer, self.genre) == (other.name, other.singer, other.genre)


class Playlist:
    """A named, ordered list of songs.

    Attributes:
        name (str):         The playlist name, e.g. ``"Workout"``.
        songs (List[Song]): The songs in the order they will be played.
    """

    def __init__(self, name: str, songs: Optional[List[Song]] = None) -> None:
        """Create a playlist.

        Args:
            name:  The playlist name. Must not be empty.
            songs: Optional starting list of songs. A copy is stored so the
                   caller's list is never changed by accident.

        Raises:
            ValueError: If the name is empty or contains reserved characters.
        """
        self.name = self._clean_name(name)
        self.songs: List[Song] = list(songs) if songs else []

    @staticmethod
    def _clean_name(name: str) -> str:
        """Validate and trim a playlist name.

        Raises:
            ValueError: If the name is empty or contains ``:`` ``|`` or ``;``,
                which are used as separators in the text file format.
        """
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Playlist name cannot be empty.")
        if any(ch in cleaned for ch in ":|;"):
            raise ValueError("Playlist name cannot contain ':', '|' or ';'.")
        return cleaned

    def rename(self, new_name: str) -> None:
        """Give the playlist a new (validated) name."""
        self.name = self._clean_name(new_name)

    def add_song(self, song: Song) -> None:
        """Append a song to the end of the playlist."""
        self.songs.append(song)

    def find_song(self, song_name: str) -> Optional[Song]:
        """Return the first song whose name matches, ignoring case.

        Args:
            song_name: The song title to look for.

        Returns:
            The matching ``Song`` or ``None`` when it is not in the playlist.
        """
        target = song_name.strip().lower()
        # next() with a default returns None instead of raising StopIteration.
        return next((s for s in self.songs if s.name.lower() == target), None)

    def remove_song(self, song_name: str) -> Song:
        """Remove the first song with the given name.

        Args:
            song_name: The title of the song to remove (case-insensitive).

        Returns:
            The removed ``Song`` so the caller can show what was deleted.

        Raises:
            KeyError: If no song with that name exists in this playlist.
        """
        song = self.find_song(song_name)
        if song is None:
            raise KeyError(f"Song '{song_name}' was not found in playlist '{self.name}'.")
        self.songs.remove(song)
        return song

    def sort_songs(self) -> None:
        """Sort the songs by name in ascending (A to Z) order.

        ``str.lower`` is used as the key so "apple" and "Banana" sort the way a
        person expects instead of putting all capital letters first.
        """
        self.songs.sort(key=lambda song: song.name.lower())

    def shuffle(self, rng: Optional[random.Random] = None) -> None:
        """Put the songs in a random order.

        Args:
            rng: Optional random number generator. Tests pass in a seeded
                 ``random.Random`` so the result is repeatable; normal use
                 leaves it as ``None`` and Python's global generator is used.
        """
        (rng or random).shuffle(self.songs)

    def __len__(self) -> int:
        """Number of songs, so ``len(playlist)`` works."""
        return len(self.songs)

    def __str__(self) -> str:
        """Short summary used in menus, e.g. ``Workout (3 songs)``."""
        count = len(self.songs)
        return f"{self.name} ({count} song{'s' if count != 1 else ''})"
