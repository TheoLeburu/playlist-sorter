# Song and Playlist classes. No printing or input in here,
# so the rest of the program and the tests can both use them.

from __future__ import annotations

import random
from typing import List, Optional


class Song:
    """One song with a name, singer and genre."""

    def __init__(self, name: str, singer: str, genre: str) -> None:
        """Creates the song. Raises ValueError if any field is empty."""
        self.name = self._clean(name, "Song name")
        self.singer = self._clean(singer, "Singer name")
        self.genre = self._clean(genre, "Genre")

    @staticmethod
    def _clean(value: str, field_label: str) -> str:
        """Trims spaces and checks the value is not empty.
        | and ; are blocked because the text file uses them as separators."""
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError(f"{field_label} cannot be empty.")
        if "|" in cleaned or ";" in cleaned:
            raise ValueError(f"{field_label} cannot contain '|' or ';'.")
        return cleaned

    def update(self, name: Optional[str] = None, singer: Optional[str] = None,
               genre: Optional[str] = None) -> None:
        """Changes the song details. Anything left blank stays the same."""
        if name:
            self.name = self._clean(name, "Song name")
        if singer:
            self.singer = self._clean(singer, "Singer name")
        if genre:
            self.genre = self._clean(genre, "Genre")

    def key(self) -> tuple:
        """Used to spot duplicates: same name and singer, ignoring capitals.
        Genre is left out since the same song can have different genres."""
        return (self.name.lower(), self.singer.lower())

    def to_line(self) -> str:
        """Song as text for the file: name | singer | genre"""
        return f"{self.name} | {self.singer} | {self.genre}"

    def __str__(self) -> str:
        """How the song shows on screen."""
        return f"{self.name} by {self.singer} [{self.genre}]"

    def __repr__(self) -> str:
        """Shown when debugging or when a test fails."""
        return f"Song({self.name!r}, {self.singer!r}, {self.genre!r})"

    def __eq__(self, other: object) -> bool:
        """Two songs are equal if all three fields match."""
        if not isinstance(other, Song):
            return NotImplemented
        return (self.name, self.singer, self.genre) == (other.name, other.singer, other.genre)


class Playlist:
    """A playlist: a name and a list of songs in order."""

    def __init__(self, name: str, songs: Optional[List[Song]] = None) -> None:
        """Creates the playlist. The songs list is copied so the
        original list passed in doesn't get changed."""
        self.name = self._clean_name(name)
        self.songs: List[Song] = list(songs) if songs else []

    @staticmethod
    def _clean_name(name: str) -> str:
        """Trims and checks the playlist name.
        : | ; are not allowed because the file format uses them."""
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Playlist name cannot be empty.")
        if any(ch in cleaned for ch in ":|;"):
            raise ValueError("Playlist name cannot contain ':', '|' or ';'.")
        return cleaned

    def rename(self, new_name: str) -> None:
        """Changes the playlist name."""
        self.name = self._clean_name(new_name)

    def add_song(self, song: Song) -> None:
        """Adds a song to the end."""
        self.songs.append(song)

    def find_song(self, song_name: str) -> Optional[Song]:
        """Finds a song by name (ignores capitals). Returns None if not found."""
        target = song_name.strip().lower()
        return next((s for s in self.songs if s.name.lower() == target), None)

    def remove_song(self, song_name: str) -> Song:
        """Removes a song by name and returns it.
        Raises KeyError if the song isn't in the playlist."""
        song = self.find_song(song_name)
        if song is None:
            raise KeyError(f"Song '{song_name}' was not found in playlist '{self.name}'.")
        self.songs.remove(song)
        return song

    def sort_songs(self) -> None:
        """Sorts songs A to Z by name. lower() stops capitals going first."""
        self.songs.sort(key=lambda song: song.name.lower())

    def shuffle(self, rng: Optional[random.Random] = None) -> None:
        """Puts the songs in random order.
        rng lets the tests use a fixed seed so results repeat."""
        (rng or random).shuffle(self.songs)

    def __len__(self) -> int:
        """Number of songs, so len(playlist) works."""
        return len(self.songs)

    def __str__(self) -> str:
        """Shows e.g. 'Workout (3 songs)'."""
        count = len(self.songs)
        return f"{self.name} ({count} song{'s' if count != 1 else ''})"
