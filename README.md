# Music Playlist Sorter

A console-based music playlist sorter written in Python 3 (standard library only).

## How to run

```
python main.py
```

Login: username `user123`, password `Givemetheykey123`.
Three wrong attempts lock the login for five minutes.

Then choose **Option 1** and press Enter to load the sample file `playlists.txt`.

## How to run the automated tests

```
python -m unittest -v
```

There are 46 tests in `tests/` covering authentication, add/change/remove songs,
rename/remove playlists, duplicate detection, sorting, shuffling, file load/export
and the console menu.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Entry point, starts `ConsoleApp` |
| `playlist_sorter/models.py` | `Song` and `Playlist` classes |
| `playlist_sorter/auth.py` | `Authenticator`: login check, 3 attempts, 5-minute lock |
| `playlist_sorter/file_handler.py` | `PlaylistFileHandler`: load and export text files |
| `playlist_sorter/manager.py` | `PlaylistManager`: all playlist operations (business logic) |
| `playlist_sorter/console.py` | `ConsoleApp`: login screen and numbered menu |
| `playlists.txt` | Sample playlist file (includes duplicates for the demo) |
| `tests/` | Automated `unittest` tests |

## File format

One playlist per line. Lines starting with `#` are comments.

```
Playlist name: Song | Singer | Genre; Song | Singer | Genre
```

Exported files use the same format, so they can be loaded again with Option 1.

## Menu

| Option | Feature |
|---|---|
| 1 | Load playlists from a file |
| 2 | Add a song to a playlist (offers to create a new playlist) |
| 3 | Change song details (name, singer, genre) |
| 4 | Rename a playlist |
| 5 | Remove a playlist and all its songs |
| 6 | Remove a song from a playlist |
| 7 | Find duplicated songs and the playlists that contain them |
| 8 | Sort playlists by name (A-Z) |
| 9 | Sort songs in each playlist by name (A-Z) |
| 10 | Shuffle songs in each playlist |
| 11 | Export playlists to a text file |
| 12 | View all playlists and songs |
| 0 | Log out and exit |

## Design notes

- **Separation of concerns:** the models and manager never print or read input, so
  they can be tested directly; only `console.py` talks to the user.
- **Dependency injection:** `Authenticator` takes a `clock` function and `ConsoleApp`
  takes `input_func`/`output_func`, so tests can fake time and keyboard input.
- **Menu as data:** the menu is a dictionary of option to (label, method), so the
  menu text and the actions cannot get out of sync.
- **Duplicates** are matched on song name + singer, ignoring case. Genre is ignored
  because the same song may be tagged differently in two playlists.

## Known limitations

- Data is only kept in memory; changes are lost unless exported (Option 11).
- The lockout is in memory, so restarting the program clears it (the brief allows a
  message-only lock).
- The username and password are hard-coded as the brief specifies; a real system
  would store a salted password hash and support multiple users.
- `|`, `;` and `:` are reserved by the file format, so they cannot appear in names.
- `getpass` hides the password in a normal terminal, but some IDE consoles
  (e.g. IDLE) may show a warning or echo the password.
- Changing or removing a song selects the first match by name; if a playlist has
  two songs with the same name, only the first is affected per operation.
