"""
main.py
=======

Start the Music Playlist Sorter from the command line:

    python main.py

Log in with username ``user123`` and password ``Givemetheykey123``.
"""

from playlist_sorter.console import ConsoleApp


def main() -> None:
    """Create the console application and run it until the user exits.

    ``KeyboardInterrupt`` (Ctrl+C) is caught so the program closes cleanly
    instead of printing a long error trace.
    """
    try:
        ConsoleApp().run()
    except KeyboardInterrupt:
        print("\n  Program closed by user.")


# Only run when executed directly, not when imported by the tests.
if __name__ == "__main__":
    main()
