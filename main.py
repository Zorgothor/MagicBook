from ui import MagicBookApp
import tkinter as tk


def main():
    root = tk.Tk()
    root.title("MagicBook — Книга заклинаний")
    root.geometry("1120x760")
    root.minsize(960, 640)
    app = MagicBookApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
