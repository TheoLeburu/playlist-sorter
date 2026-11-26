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

    LINE = "-" * 45

    def __init__(self, manager: Optional[PlaylistManager] = None,
                 authenticator: Optional[Authenticator] = None,
                 input_func: Callable[[str], str] = input,
                 output_func: Callable[..., None] = print,
                 password_func: Optional[Callable[[str], str]] = None,
                 pause: bool = True) -> None:
        """Sets up the app. By default it uses input/print and getpass
        (so the password isn't shown). The tests pass in their own functions.
        pause=True waits for Enter after each option so the result can be read."""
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
        self.pause = pause
        self.running = True

        # option number -> (menu text, method to run)
        # 1-10 are in the same order as the features in the brief
        self.menu: Dict[str, Tuple[str, Callable[[], None]]] = {
            "1": ("Add a song", self.add_song),
            "2": ("Change a song", self.change_song),
            "3": ("Rename a playlist", self.rename_playlist),
            "4": ("Delete a playlist", self.remove_playlist),
            "5": ("Remove a song", self.remove_song),
            "6": ("Find duplicate songs", self.show_duplicates),
            "7": ("Sort playlists A-Z", self.sort_playlists),
            "8": ("Sort songs A-Z", self.sort_songs),
            "9": ("Shuffle songs", self.shuffle_songs),
            "10": ("Export to file", self.export_playlists),
            "11": ("Load from file", self.load_playlists),
            "12": ("Show all playlists", self.view_playlists),
            "0": ("Log out", self.exit_app),
        }

    # ---------- input/output helpers ----------

    def prompt(self, message: str, allow_blank: bool = False) -> str:
        """Keeps asking until the user types something.
        allow_blank=True lets them press Enter to skip."""
        while True:
            answer = self.ask(message).strip()
            if answer or allow_blank:
                return answer
            self.say("Error: this can't be empty, try again.")

    def confirm(self, message: str) -> bool:
        """Asks a yes/no question. True for y or yes."""
        return self.prompt(f"{message} (y/n): ").lower() in ("y", "yes")

    def ok(self, message: str) -> None:
        """Prints a success message."""
        self.say(f"OK: {message}")

    def require_playlists(self) -> bool:
        """Returns False (with a message) if there are no playlists yet."""
        if not self.manager.playlists:
            self.say("Error: no playlists yet. Load a file (11) or add a song (1) first.")
            return False
        return True

    def choose_playlist_name(self) -> str:
        """Shows the playlist names and asks the user to pick one."""
        self.say("Playlists: " + ", ".join(p.name for p in self.manager.playlists))
        return self.prompt("Playlist name: ")

    # ---------- login ----------

    def login(self) -> bool:
        """Login screen. Returns True when logged in, False if the user quits.
        While locked, it shows how long is left."""
        self.say(self.LINE)
        self.say("PLAYLIST SORTER - please log in")
        self.say(self.LINE)
        while True:
            if self.auth.is_locked():
                minutes, seconds = divmod(self.auth.seconds_remaining(), 60)
                self.say(f"Too many wrong tries. Locked for {minutes}m {seconds:02d}s.")
                if self.ask("Press Enter to try again or q to quit: ").strip().lower() == "q":
                    return False
                continue

            username = self.ask("Username: ")
            password = self.ask_password("Password: ")
            result = self.auth.login(username, password)

            if result is LoginResult.SUCCESS:
                self.say(f"\nWelcome {username.strip()}, you are logged in.")
                return True
            if result is LoginResult.FAILED:
                self.say(f"Wrong username or password. {self.auth.attempts_left} tries left.")
            # if LOCKED, the top of the loop shows the lock message

    # ---------- main menu ----------

    def status_line(self) -> str:
        """Short summary shown at the top of the menu, e.g. '4 playlists | 17 songs'."""
        playlists = len(self.manager.playlists)
        songs = sum(len(p) for p in self.manager.playlists)
        return f"{playlists} playlists | {songs} songs"

    def show_menu(self) -> None:
        """Prints the menu options."""
        self.say("\n" + self.LINE)
        self.say(f"PLAYLIST SORTER{self.status_line():>30}")
        self.say(self.LINE)
        for key, (label, _) in self.menu.items():
            if key == "11":
                self.say("")  # small gap before the extra options
            self.say(f" {key:>2}. {label}")
        self.say(self.LINE)

    def handle_choice(self, choice: str) -> None:
        """Runs the chosen option. Errors are shown as a message
        so the program doesn't crash."""
        entry = self.menu.get(choice.strip())
        if entry is None:
            self.say("Error: pick a number from the menu.")
            return
        self.say("")
        try:
            entry[1]()
        except (PlaylistError, PlaylistFileError, ValueError, KeyError) as exc:
            # KeyError puts quotes around its message, so strip them off
            self.say(f"Error: {str(exc).strip(chr(39))}")
        if self.pause and self.running:
            self.ask("\nPress Enter to go back to the menu...")

    def run(self) -> None:
        """Starts the app: login first, then show the menu until log out."""
        if not self.login():
            self.say("Goodbye.")
            return
        while self.running:
            self.show_menu()
            self.handle_choice(self.ask("Choose (0-12): "))

    # ---------- menu options ----------

    def add_song(self) -> None:
        """Option 1 - add a song. Asks to create the playlist if it's new."""
        if self.manager.playlists:
            self.say("Playlists: " + ", ".join(p.name for p in self.manager.playlists))
        playlist_name = self.prompt("Playlist name: ")
        create = False
        if self.manager.find_playlist(playlist_name) is None:
            create = self.confirm(f"'{playlist_name}' doesn't exist. Make a new playlist?")
            if not create:
                self.say("Song not added.")
                return
        name = self.prompt("Song name: ")
        singer = self.prompt("Singer: ")
        genre = self.prompt("Genre: ")
        song = self.manager.add_song(playlist_name, name, singer, genre, create_if_missing=create)
        self.ok(f"added '{song}' to '{playlist_name}'.")

    def change_song(self) -> None:
        """Option 2 - change a song's name, singer or genre."""
        if not self.require_playlists():
            return
        playlist_name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(playlist_name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{playlist_name}' does not exist.")
        self.print_songs(playlist)
        song_name = self.prompt("Song to change: ")
        self.say("(press Enter to keep the old value)")
        new_name = self.prompt("New name: ", allow_blank=True)
        new_singer = self.prompt("New singer: ", allow_blank=True)
        new_genre = self.prompt("New genre: ", allow_blank=True)
        song = self.manager.update_song(playlist_name, song_name, new_name, new_singer, new_genre)
        self.ok(f"song is now '{song}'.")

    def rename_playlist(self) -> None:
        """Option 3 - rename a playlist."""
        if not self.require_playlists():
            return
        old_name = self.choose_playlist_name()
        new_name = self.prompt("New name: ")
        self.manager.rename_playlist(old_name, new_name)
        self.ok(f"'{old_name}' renamed to '{new_name}'.")

    def remove_playlist(self) -> None:
        """Option 4 - delete a playlist and its songs (asks to confirm first)."""
        if not self.require_playlists():
            return
        name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{name}' does not exist.")
        if not self.confirm(f"Delete '{playlist.name}' and its {len(playlist)} songs?"):
            self.say("Nothing deleted.")
            return
        self.manager.remove_playlist(name)
        self.ok(f"'{playlist.name}' and its songs were deleted.")

    def remove_song(self) -> None:
        """Option 5 - remove a song from a playlist."""
        if not self.require_playlists():
            return
        playlist_name = self.choose_playlist_name()
        playlist = self.manager.find_playlist(playlist_name)
        if playlist is None:
            raise PlaylistError(f"Playlist '{playlist_name}' does not exist.")
        self.print_songs(playlist)
        song_name = self.prompt("Song to remove: ")
        song = self.manager.remove_song(playlist_name, song_name)
        self.ok(f"removed '{song}' from '{playlist.name}'.")

    def show_duplicates(self) -> None:
        """Option 6 - show duplicated songs and which playlists have them."""
        if not self.require_playlists():
            return
        duplicates = self.manager.find_duplicates()
        if not duplicates:
            self.say("No duplicate songs found.")
            return
        self.say("Duplicate songs:")
        for label, names in duplicates.items():
            self.say(f"  {label} - {len(names)} times, in: {', '.join(names)}")
        self.say("\nPlaylists with duplicates: "
                 + ", ".join(self.manager.playlists_with_duplicates()))

    def sort_playlists(self) -> None:
        """Option 7 - sort playlists A to Z."""
        if not self.require_playlists():
            return
        self.manager.sort_playlists()
        self.ok("playlists sorted.")
        for number, playlist in enumerate(self.manager.playlists, start=1):
            self.say(f"  {number}. {playlist}")

    def sort_songs(self) -> None:
        """Option 8 - sort songs A to Z in every playlist."""
        if not self.require_playlists():
            return
        self.manager.sort_all_songs()
        self.ok("songs in every playlist sorted A-Z.")
        self.view_playlists()

    def shuffle_songs(self) -> None:
        """Option 9 - shuffle songs in every playlist."""
        if not self.require_playlists():
            return
        self.manager.shuffle_all()
        self.ok("songs in every playlist shuffled.")
        self.view_playlists()

    def export_playlists(self) -> None:
        """Option 10 - save all playlists to a text file."""
        if not self.require_playlists():
            return
        path = self.prompt("Save as (Enter for exported_playlists.txt): ", allow_blank=True) \
            or "exported_playlists.txt"
        count = self.manager.export_to_file(path)
        self.ok(f"{count} playlists saved to '{path}'.")

    def load_playlists(self) -> None:
        """Option 11 - load playlists from a file (Enter = playlists.txt)."""
        path = self.prompt("File name (Enter for playlists.txt): ", allow_blank=True) \
            or "playlists.txt"
        count = self.manager.load_from_file(path)
        self.ok(f"loaded {count} playlists from '{path}'.")

    def view_playlists(self) -> None:
        """Option 12 - show every playlist and its songs."""
        if not self.require_playlists():
            return
        for playlist in self.manager.playlists:
            self.print_songs(playlist)

    def print_songs(self, playlist) -> None:
        """Prints one playlist as a small table: number, song, singer, genre.
        Column widths fit the longest song and singer name."""
        self.say(f"\n{playlist}")
        if not playlist.songs:
            self.say("  (empty)")
            return
        name_w = max(len("Song"), *(len(s.name) for s in playlist.songs))
        singer_w = max(len("Singer"), *(len(s.singer) for s in playlist.songs))
        self.say(f"  {'#':>2}  {'Song':<{name_w}}  {'Singer':<{singer_w}}  Genre")
        for number, song in enumerate(playlist.songs, start=1):
            self.say(f"  {number:>2}  {song.name:<{name_w}}  {song.singer:<{singer_w}}  {song.genre}")

    def exit_app(self) -> None:
        """Option 0 - stop the menu loop."""
        self.running = False
        self.say("Logged out. Bye!")
