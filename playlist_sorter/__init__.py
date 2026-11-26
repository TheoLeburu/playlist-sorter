"""
Music Playlist Sorter package.

Modules:
    models        - Song and Playlist classes.
    auth          - Authenticator with three-attempt / five-minute lockout.
    file_handler  - Load and export playlists as text files.
    manager       - PlaylistManager with all system operations.
    console       - ConsoleApp, the numbered-menu user interface.
"""

from .auth import Authenticator, LoginResult
from .file_handler import PlaylistFileError, PlaylistFileHandler
from .manager import PlaylistError, PlaylistManager
from .models import Playlist, Song

__all__ = [
    "Authenticator", "LoginResult", "PlaylistFileError", "PlaylistFileHandler",
    "PlaylistError", "PlaylistManager", "Playlist", "Song",
]
