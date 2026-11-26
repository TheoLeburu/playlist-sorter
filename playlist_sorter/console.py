# The console menu - everything the user sees and types goes through here.
# The real work is done by Authenticator and PlaylistManager.
# input_func/output_func can be swapped out so the tests can "type" for the user.

from __future__ import annotations

import getpass
from typing import Callable, Dict, Optional, Tuple

from .auth import Authenticator, LoginResult
from .file_handler import PlaylistFileError
from .manager import PlaylistError, PlaylistManager


class ConsoleApp:
    """Login screen and numbered menu."""

    LINE = "=" * 52

    def __init__(self, manager: Optional[PlaylistManager] = None,
                 authenticator: Optional[Authenticator] = None,
                 input_func: Callable[[str], str] = input,
                 output_func: Callable[..., None] = print,
                 password_func: Optional[Callable[[str], str]] = None) -> None:
        """Sets up the app. By default it uses input/print and getpass
        (so the password isn't shown). The tests pass in their own functions."""
        self.manager = manager or PlaylistManager()
        self.auth = authenticator or Authenticator()
        self.ask = input_func
        self.say = output_func
        if password_func is not None:
            self.ask_password = password_func
        elif input_func is input:
            self.ask_password = getpass.getpass
        else:
            self.ask_password = input_func
        self.running = True

        # option number -> (menu text, method to run)
        # having it in one table means the menu and the actions always match
        self.menu: Dict[str, Tuple[str, Callable[[], None]]] = {
            "1": ("Load playlists from a file", self.load_playlists),
            "2": ("Add a song to a playlist", self.add_song),
            "3": ("Change song details in a playlist", self.change_song),
            "4": ("Rename a playlist", self.rename_playlist),
            "5": ("Remove a playlist (and all its songs)", self.remove_playlist),
            "6": ("Remove a song from a playlist", self.remove_song),
            "7": ("Find duplicated songs", self.show_duplicates),
            "8": ("Sort playlists by name (A-Z)", self.sort_playlists),
            "9": ("Sort songs in each playlist by name (A-Z)", self.sort_songs),
            "10": ("Shuffle songs in each playlist", self.shuffle_songs),
            "11": ("Export playlists to a text file", self.export_playlists),
            "12": ("View all playlists and songs", self.view_playlists),
            "0": ("Log out and exit", self.exit_app),
        }

    # ---------- input helpers ----------

    def prompt(self, message: str, allow_blank: bool = False) -> str:
        """Keeps asking until the user types something.
        allow_blank=True lets them press Enter to skip."""
        while True:
            answer = self.ask(message).strip()
            if answer or allow_blank:
                return answer
            self.say("  This value cannot be empty, please try again.")

    def confirm(self, message: str) -> bool:
        """Asks a yes/no question. True for y or yes."""
        return self.prompt(f"{message} (y/n): ").lower() in ("y", "yes")

    def require_playlists(self) -> bool:
        """Returns False (with a message) if there are no playlists yet."""
        if not self.manager.playlists:
            self.say("  There are no playlists yet. Load a file (1) or add a song (2) first.")
            return False
        return True

    def choose_playlist_name(self) -> str:
        """Shows the playlist names and asks the user to pick one."""
        self.say("  Playlists: " + ", ".join(p.name for p in self.manager.playlists))
        return self.prompt("  Playlist name: ")

    # ---------- login ----------

    def login(self) -> bool:
        """Login screen. Returns True when logged in, False if the user quits.
        While locked, it shows how long is left."""
        self.say(self.LINE)
        self.say("        MUSIC PLAYLIST SORTER - LOGIN")
        self.say(self.LINE)
        while True:
            if self.auth.is_locked():
                minutes, seconds = divmod(self.auth.seconds_remaining(), 60)
                self.say(f"  Account locked after {Authenticator.MAX_ATTEMPTS} failed "
                         f"attempts. Try again in {minutes}m {seconds:02d}s.")
                if self.ask("  Press Enter to retry or type 'q' to quit: ").strip().lower() == "q":
                    return False
                continue

            username = self.ask("  Username: ")
            password = self.ask_password("  Password: ")
            result = self.auth.login(username, password)

            if result is LoginResult.SUCCESS:
                self.say(f"\n  Login successful. Welcome, {username.strip()}!")
                return True
            if result is LoginResult.FAILED:
                self.say(f"  Invalid username or password. "
                         f"{self.auth.attempts_left} attempt(s) left.")
            # if LOCKED, the top of the loop shows the lock message

    # ---------- main menu ----------

    def show_menu(self) -> None:
        """Prints the menu options."""
        self.say("\n" + self.LINE)
        self.say("                  MAIN MENU")
        self.say(self.LINE)
        for key, (label, _) in self.menu.items():
            self.say(f"  Option {key:>2}. {label}")
        self.say(self.LINE)

    def handle_choice(self, choice: str) -> None:
        """Runs the chosen option. Errors are shown as a message
        so the program doesn't crash."""
        entry = self.menu.get(choice.strip())
        if entry is None:
            self.say("  Invalid option. Please enter one of the numbers shown.")
            return
        try:
            entry[1]()
        except (PlaylistError, PlaylistFileError, ValueError, KeyError) as exc:
            # KeyError puts quotes around its message, so strip them off
            self.say(f"  Error: {str(exc).strip(chr(39))}")

    def run(self) -> None:
        """Starts the app: login first, then show the menu until exit."""
        if not self.login():
            self.say("  Goodbye.")
            return
        while self.running:
            self.show_menu()
            self.handle_choice(self.ask("  Choose an option: "))

    # ---------- menu options ----------

    def load_playlists(self) -> None:
        """Option 1 - load playlists from a file (Enter = playlists.txt)."""
        path = self.prompt("  File to load [playlists.txt]: ", allow_blank=True) or "playlists.txt"
        count = self.manager.load_from_file(path)
        self.say(f"  Loaded {count} playlist(s) from '{path}'.")

    def add_song(self) -> None:
        """Option 2 - add a song. Asks to create the playlist if it's new."""
        if self.manager.playlists:
            self.say("  Playlists: " + ", ".join(p.name for p in self.manager.playlists))
        playlist_name = self.prompt("  Playlist name: ")
        create = False
        if self.manager.find_playlist(playlist_name) is None:
            create = self.confirm(f"  Playlist '{playlist_name}' does not exist. Create it?")
            if not create:
                self.say("  Song not added.")
                return
        name = self.prompt("  Song name: ")
        singer = self.prompt("  Singer name: ")
        genre = self.prompt("  Genre: ")
        song = self.manager.add_song(playlist_name, name, singer, genre, create_if_missing=create)
        self.say(f"  Added '{song}' to '{playlist_name}'.")

    def change_song(self) -> None:
        """Option 3 - change a song's name, singer or genre."""
        if not self.require_playlists():
            return
        playlist_name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(playlist_name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{playlist_name}' does not exist.")
        self.print_songs(playlist)
        song_name = self.prompt("  Song to change: ")
        self.say("  Press Enter to keep the current value.")
        new_name = self.prompt("  New song name: ", allow_blank=True)
        new_singer = self.prompt("  New singer: ", allow_blank=True)
        new_genre = self.prompt("  New genre: ", allow_blank=True)
        song = self.manager.update_song(playlist_name, song_name, new_name, new_singer, new_genre)
        self.say(f"  Song updated: {song}")

    def rename_playlist(self) -> None:
        """Option 4 - rename a playlist."""
        if not self.require_playlists():
            return
        old_name = self.choose_playlist_name()
        new_name = self.prompt("  New playlist name: ")
        self.manager.rename_playlist(old_name, new_name)
        self.say(f"  Playlist '{old_name}' renamed to '{new_name}'.")

    def remove_playlist(self) -> None:
        """Option 5 - delete a playlist and its songs (asks to confirm first)."""
        if not self.require_playlists():
            return
        name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{name}' does not exist.")
        if not self.confirm(f"  Delete '{playlist.name}' and its {len(playlist)} song(s)?"):
            self.say("  Nothing was deleted.")
            return
        self.manager.remove_playlist(name)
        self.say(f"  Playlist '{playlist.name}' and its songs were removed.")

    def remove_song(self) -> None:
        """Option 6 - remove a song from a playlist."""
        if not self.require_playlists():
            return
        playlist_name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(playlist_name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{playlist_name}' does not exist.")
        self.print_songs(playlist)
        song_name = self.prompt("  Song to remove: ")
        song = self.manager.remove_song(playlist_name, song_name)
        self.say(f"  Removed '{song}' from '{playlist.name}'.")

    def show_duplicates(self) -> None:
        """Option 7 - show duplicated songs and which playlists have them."""
        if not self.require_playlists():
            return
        duplicates = self.manager.find_duplicates()
        if not duplicates:
            self.say("  No duplicated songs found.")
            return
        self.say("  Duplicated songs:")
        for label, names in duplicates.items():
            self.say(f"   - {label}: found {len(names)} times in {', '.join(names)}")
        self.say("  Playlists containing duplicates: "
                 + ", ".join(self.manager.playlists_with_duplicates()))

    def sort_playlists(self) -> None:
        """Option 8 - sort playlists A to Z."""
        if not self.require_playlists():
            return
        self.manager.sort_playlists()
        self.say("  Playlists sorted: " + ", ".join(p.name for p in self.manager.playlists))

    def sort_songs(self) -> None:
        """Option 9 - sort songs A to Z in every playlist."""
        if not self.require_playlists():
            return
        self.manager.sort_all_songs()
        self.say("  Songs in every playlist sorted by name.")
        self.view_playlists()

    def shuffle_songs(self) -> None:
        """Option 10 - shuffle songs in every playlist."""
        if not self.require_playlists():
            return
        self.manager.shuffle_all()
        self.say("  Songs in every playlist shuffled.")
        self.view_playlists()

    def export_playlists(self) -> None:
        """Option 11 - save all playlists to a text file."""
        if not self.require_playlists():
            return
        path = self.prompt("  Export to [exported_playlists.txt]: ", allow_blank=True) \
            or "exported_playlists.txt"
        count = self.manager.export_to_file(path)
        self.say(f"  Exported {count} playlist(s) to '{path}'.")

    def view_playlists(self) -> None:
        """Option 12 - show every playlist and its songs."""
        if not self.require_playlists():
            return
        for playlist in self.manager.playlists:
            self.print_songs(playlist)

    def print_songs(self, playlist) -> None:
        """Prints one playlist with its songs numbered."""
        self.say(f"\n  {playlist}")
        if not playlist.songs:
            self.say("     (empty)")
        for number, song in enumerate(playlist.songs, start=1):
            self.say(f"     {number}. {song}")

    def exit_app(self) -> None:
        """Option 0 - stop the menu loop."""
        self.running = False
        self.say("  Logged out. Goodbye!")
