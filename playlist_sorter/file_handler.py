# Loads playlists from a text file and exports them back to one.
#
# One playlist per line, like this:
#   Workout: Stronger | Kanye West | Hip Hop; Halo | Beyonce | R&B
# ':' comes after the playlist name, ';' splits songs, '|' splits name/singer/genre.
# Lines starting with # are skipped. Export uses the same format so it can be loaded again.

from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from .models import Playlist, Song


class PlaylistFileError(Exception):
    """Raised when a file can't be read/written or a line is wrong."""


class PlaylistFileHandler:
    """Reads and writes playlist files. Doesn't store anything itself,
    so all the methods are static/class methods."""

    COMMENT = "#"
    NAME_SEP = ":"
    SONG_SEP = ";"
    FIELD_SEP = "|"

    @staticmethod
    def parse_line(line: str, line_number: int = 0) -> Playlist:
        """Turns one line of the file into a Playlist.
        line_number is only used in the error message."""
        if PlaylistFileHandler.NAME_SEP not in line:
            raise PlaylistFileError(
                f"Line {line_number}: expected 'Playlist name: songs...' but got {line!r}")

        # split on the first ':' only
        name, _, songs_text = line.partition(PlaylistFileHandler.NAME_SEP)
        try:
            playlist = Playlist(name)
            for chunk in songs_text.split(PlaylistFileHandler.SONG_SEP):
                if not chunk.strip():
                    continue  # empty playlist or extra ';' at the end
                fields = [f.strip() for f in chunk.split(PlaylistFileHandler.FIELD_SEP)]
                if len(fields) != 3:
                    raise PlaylistFileError(
                        f"Line {line_number}: song {chunk.strip()!r} must be "
                        f"'name | singer | genre'")
                playlist.add_song(Song(*fields))
        except ValueError as exc:
            # e.g. an empty song name - add the line number to the message
            raise PlaylistFileError(f"Line {line_number}: {exc}") from exc
        return playlist

    @classmethod
    def load(cls, path: str) -> List[Playlist]:
        """Reads all playlists from the file at path.
        Raises PlaylistFileError if the file is missing or has a bad line."""
        try:
            with open(path, "r", encoding="utf-8") as handle:
                lines = handle.readlines()
        except OSError as exc:
            raise PlaylistFileError(f"Could not read '{path}': {exc.strerror}") from exc

        playlists: List[Playlist] = []
        for number, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line.startswith(cls.COMMENT):
                continue
            playlists.append(cls.parse_line(line, number))
        return playlists

    @classmethod
    def format_playlist(cls, playlist: Playlist) -> str:
        """Turns one playlist into one line of text."""
        songs = f"{cls.SONG_SEP} ".join(song.to_line() for song in playlist.songs)
        return f"{playlist.name}{cls.NAME_SEP} {songs}".rstrip()

    @classmethod
    def export(cls, path: str, playlists: Iterable[Playlist]) -> int:
        """Writes the playlists to a file (replaces it if it exists).
        Adds a short header explaining the format. Returns how many were written."""
        playlists = list(playlists)
        header = [
            "# Music Playlist Sorter export",
            f"# Created: {datetime.now():%Y-%m-%d %H:%M}",
            "# Format: Playlist name: Song | Singer | Genre; Song | Singer | Genre",
            "",
        ]
        body = [cls.format_playlist(p) for p in playlists]
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(header + body) + "\n")
        except OSError as exc:
            raise PlaylistFileError(f"Could not write '{path}': {exc.strerror}") from exc
        return len(playlists)
