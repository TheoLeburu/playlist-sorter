# All the playlist operations live here (add, change, rename, remove,
# duplicates, sort, shuffle, load, export). No input/print here -
# console.py does that - which is what makes it easy to test.

from __future__ import annotations

import random
from typing import Dict, List, Optional

from .file_handler import PlaylistFileHandler
from .models import Playlist, Song


class PlaylistError(Exception):
    """Raised when something can't be done, e.g. the playlist doesn't exist."""


class PlaylistManager:
    """Holds all the playlists. A list is used instead of a dict
    so the order can be sorted."""

    def __init__(self, playlists: Optional[List[Playlist]] = None) -> None:
        """Starts with the given playlists, or none."""
        self.playlists: List[Playlist] = list(playlists) if playlists else []

    # ---------- helpers ----------

    def find_playlist(self, name: str) -> Optional[Playlist]:
        """Finds a playlist by name (ignores capitals). None if not found."""
        target = name.strip().lower()
        return next((p for p in self.playlists if p.name.lower() == target), None)

    def _get_playlist(self, name: str) -> Playlist:
        """Same as find_playlist but raises PlaylistError if it's missing."""
        playlist = self.find_playlist(name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{name.strip()}' does not exist.")
        return playlist

    def _get_song(self, playlist: Playlist, song_name: str) -> Song:
        """Gets a song from the playlist or raises PlaylistError."""
        song = playlist.find_song(song_name)
        if song is None:
            raise PlaylistError(
                f"Song '{song_name.strip()}' is not in playlist '{playlist.name}'.")
        return song

    # ---------- files ----------

    def load_from_file(self, path: str) -> int:
        """Loads playlists from a file. If a playlist with the same name
        already exists, the songs get added to it instead of making a copy.
        Returns how many playlists were in the file."""
        loaded = PlaylistFileHandler.load(path)
        for playlist in loaded:
            existing = self.find_playlist(playlist.name)
            if existing:
                existing.songs.extend(playlist.songs)
            else:
                self.playlists.append(playlist)
        return len(loaded)

    def export_to_file(self, path: str) -> int:
        """Saves all playlists to a file. Returns how many were saved."""
        return PlaylistFileHandler.export(path, self.playlists)

    # ---------- add song ----------

    def create_playlist(self, name: str) -> Playlist:
        """Makes a new empty playlist. Error if the name is already used."""
        if self.find_playlist(name):
            raise PlaylistError(f"Playlist '{name.strip()}' already exists.")
        playlist = Playlist(name)
        self.playlists.append(playlist)
        return playlist

    def add_song(self, playlist_name: str, name: str, singer: str, genre: str,
                 create_if_missing: bool = False) -> Song:
        """Adds a song to a playlist.
        If create_if_missing is True, a new playlist is made when the name doesn't exist."""
        # make the song first so a bad song doesn't leave behind an empty new playlist
        song = Song(name, singer, genre)
        playlist = self.find_playlist(playlist_name)
        if playlist is None:
            if not create_if_missing:
                raise PlaylistError(f"Playlist '{playlist_name.strip()}' does not exist.")
            playlist = self.create_playlist(playlist_name)
        playlist.add_song(song)
        return song

    # ---------- change song ----------

    def update_song(self, playlist_name: str, song_name: str,
                    new_name: Optional[str] = None, new_singer: Optional[str] = None,
                    new_genre: Optional[str] = None) -> Song:
        """Changes a song's name, singer or genre. Blank values are kept the same."""
        playlist = self._get_playlist(playlist_name)
        song = self._get_song(playlist, song_name)
        song.update(new_name, new_singer, new_genre)
        return song

    # ---------- rename playlist ----------

    def rename_playlist(self, old_name: str, new_name: str) -> Playlist:
        """Renames a playlist. Error if another playlist already has the new name."""
        playlist = self._get_playlist(old_name)
        clash = self.find_playlist(new_name)
        # it's fine if the "clash" is the same playlist (just changing capitals)
        if clash is not None and clash is not playlist:
            raise PlaylistError(f"A playlist called '{new_name.strip()}' already exists.")
        playlist.rename(new_name)
        return playlist

    # ---------- remove playlist ----------

    def remove_playlist(self, name: str) -> Playlist:
        """Deletes a playlist and all its songs. Returns the deleted playlist."""
        playlist = self._get_playlist(name)
        self.playlists.remove(playlist)
        return playlist

    # ---------- remove song ----------

    def remove_song(self, playlist_name: str, song_name: str) -> Song:
        """Removes a song from a playlist. Returns the removed song."""
        playlist = self._get_playlist(playlist_name)
        self._get_song(playlist, song_name)  # gives a clear error if it's not there
        return playlist.remove_song(song_name)

    # ---------- duplicates ----------

    def find_duplicates(self) -> Dict[str, List[str]]:
        """Finds songs that show up more than once - in the same playlist
        or across different ones. Matches on name + singer (see Song.key).

        Returns e.g. {"Halo by Beyonce": ["Workout", "Chill"]}.
        A playlist name shows twice if the song is in it twice."""
        occurrences: Dict[tuple, List[str]] = {}  # song key -> playlists it's in
        labels: Dict[tuple, str] = {}              # song key -> text to show
        for playlist in self.playlists:
            for song in playlist.songs:
                occurrences.setdefault(song.key(), []).append(playlist.name)
                labels.setdefault(song.key(), f"{song.name} by {song.singer}")

        # keep only the songs found more than once
        return {labels[key]: names for key, names in occurrences.items() if len(names) > 1}

    def playlists_with_duplicates(self) -> List[str]:
        """Names of the playlists that have at least one duplicated song."""
        involved = {name for names in self.find_duplicates().values() for name in names}
        return [p.name for p in self.playlists if p.name in involved]

    # ---------- sort and shuffle ----------

    def sort_playlists(self) -> None:
        """Sorts the playlists A to Z by name."""
        self.playlists.sort(key=lambda playlist: playlist.name.lower())

    def sort_all_songs(self) -> None:
        """Sorts the songs A to Z inside every playlist."""
        for playlist in self.playlists:
            playlist.sort_songs()

    def shuffle_all(self, rng: Optional[random.Random] = None) -> None:
        """Shuffles the songs inside every playlist."""
        for playlist in self.playlists:
            playlist.shuffle(rng)
