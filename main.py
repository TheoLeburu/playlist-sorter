# Run this file to start the program: python main.py
# Login: user123 / Givemetheykey123

from playlist_sorter.console import ConsoleApp


def main() -> None:
    """Starts the app. Ctrl+C closes it without showing an error."""
    try:
        ConsoleApp().run()
    except KeyboardInterrupt:
        print("\n  Program closed by user.")


# only runs when started directly, not when imported by the tests
if __name__ == "__main__":
    main()
