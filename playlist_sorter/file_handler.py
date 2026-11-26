"""
file_handler.py
===============

Reading playlists from, and writing playlists to, plain text files.

File format (one playlist per line)::

    # Lines starting with '#' are comments and blank lines are ignored.
    Playlist Name: Song | Singer | Genre; Song 2 | Singer 2 | Genre 2

* ``:``  separates the playlist name from its songs.
* ``;``  separates one song from the next.
* ``|``  separates the name, singer and genre of a single song.

The same format is used for loading and exporting, so an exported file can be
loaded back into the program later.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from .models import Playlist, Song


class PlaylistFileError(Exception):
    """Raised when a playlist file cannot be read or has a bad line."""


class PlaylistFileHandler:
    """Converts between ``Playlist`` objects and the text file format.

    All methods are class methods or static methods because the handler keeps
    no state of its own; it is used as a namespace of related functions.
    """

    COMMENT = "#"
    NAME_SEP = ":"
    SONG_SEP = ";"
    FIELD_SEP = "|"

    @staticmethod
    def parse_line(line: str, line_number: int = 0) -> Playlist:
        """Turn one line of text into a ``Playlist``.

        Args:
            line:        The text of the line (without the newline).
            line_number: Used only to make error messages more helpful.

        Returns:
            The playlist described by the line. A playlist with no songs is
            allowed (e.g. ``"Empty List:"``).

        Raises:
            PlaylistFileError: If the line is missing the ``:`` separator or a
                song does not have exactly three ``|``-separated fields.
        """
        if PlaylistFileHandler.NAME_SEP not in line:
            raise PlaylistFileError(
                f"Line {line_number}: expected 'Playlist name: songs...' but got {line!r}")

        # partition splits on the FIRST ':' only. Playlist names may not contain
        # ':', so any later ':' (e.g. inside a song title) is kept safely.
        name, _, songs_text = line.partition(PlaylistFileHandler.NAME_SEP)
        try:
            playlist = Playlist(name)
            for chunk in songs_text.split(PlaylistFileHandler.SONG_SEP):
                if not chunk.strip():
                    continue  # Allows a trailing ';' or an empty playlist.
                fields = [f.strip() for f in chunk.split(PlaylistFileHandler.FIELD_SEP)]
                if len(fields) != 3:
                    raise PlaylistFileError(
                        f"Line {line_number}: song {chunk.strip()!r} must be "
                        f"'name | singer | genre'")
                playlist.add_song(Song(*fields))
        except ValueError as exc:
            # Validation errors from Song/Playlist are re-raised with context.
            raise PlaylistFileError(f"Line {line_number}: {exc}") from exc
        return playlist

    @classmethod
    def load(cls, path: str) -> List[Playlist]:
        """Read every playlist from a text file.

        Args:
            path: Location of the file to read.

        Returns:
            A list of playlists in the order they appear in the file.

        Raises:
            PlaylistFileError: If the file does not exist, cannot be read, or
                contains an invalid line.
        """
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
        """Return one playlist as a single line of the file format."""
        songs = f"{cls.SONG_SEP} ".join(song.to_line() for song in playlist.songs)
        return f"{playlist.name}{cls.NAME_SEP} {songs}".rstrip()

    @classmethod
    def export(cls, path: str, playlists: Iterable[Playlist]) -> int:
        """Write playlists to a text file, one playlist per line.

        A short commented header explains the format so the file is easy to
        read for a person, and it can still be loaded back by ``load``.

        Args:
            path:      Where to write the file. An existing file is replaced.
            playlists: The playlists to save.

        Returns:
            The number of playlists written.

        Raises:
            PlaylistFileError: If the file cannot be written.
        """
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
