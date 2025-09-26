import argparse
import curses
import curses.textpad
from curses import panel
from queue import Queue, Empty
from threading import Thread
from os import walk
from os.path import join

from handler import content_handler, build_docs

PARSER = argparse.ArgumentParser(description="CLI version of the documentation from Kivy")
PARSER.add_argument('--update', type=str, help='Update and fetch the documentation pages', default='')
PARSER.add_argument('--force-update', type=str, help='Force update and fetch the documentation pages', default='')
PARSER.add_argument('--find', type=str, help='Search through the documentation', default='boxlayout')
ARGS = PARSER.parse_args()


class TextEditor:
    UP = -1
    DOWN = 1
    top = 0
    current = 0

    def __init__(self, window, path):
        self.window = window
        curses.noecho()
        curses.cbreak()
        curses.curs_set(0)
        curses.start_color()
        curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_CYAN)

        with open(path, encoding='utf-8') as f:
            self.items = f.read().splitlines()

        self.max_lines = self.window.getmaxyx()[0]
        self.bottom = len(self.items)
        self.page = self.bottom // self.max_lines

    def run(self):
        try:
            self.input_stream()
        except KeyboardInterrupt:
            pass
        finally:
            curses.endwin()

    def input_stream(self):
        while True:
            self.display()

            ch = self.window.getch()
            if ch == curses.KEY_UP:
                self.scroll(self.UP)
            elif ch == curses.KEY_DOWN:
                self.scroll(self.DOWN)
            elif ch == curses.KEY_LEFT:
                self.paging(self.UP)
            elif ch == curses.KEY_RIGHT:
                self.paging(self.DOWN)
            elif ch in (curses.ascii.ESC, 81, 113):
                # 81: Q, 113: q
                break

    def scroll(self, direction):
        next_line = self.current + direction
        if (direction == self.UP) and (self.top > 0 and self.current == 0):
            self.top += direction
            return
        if (direction == self.DOWN) and (next_line == self.max_lines) and (self.top + self.max_lines < self.bottom):
            self.top += direction
            return
        if (direction == self.UP) and (self.top > 0 or self.current > 0):
            self.current = next_line
            return
        if (direction == self.DOWN) and (next_line < self.max_lines) and (self.top + next_line < self.bottom):
            self.current = next_line
            return

    def paging(self, direction):
        current_page = (self.top + self.current) // self.max_lines
        next_page = current_page + direction
        if next_page == self.page:
            self.current = min(self.current, self.bottom % self.max_lines - 1)
        if (direction == self.UP) and (current_page > 0):
            self.top = max(0, self.top - self.max_lines)
            return
        if (direction == self.DOWN) and (current_page < self.page):
            self.top += self.max_lines
            return

    def display(self):
        self.window.erase()
        height, width = self.window.getmaxyx()
        for idx, item in enumerate(self.items[self.top:self.top + height]):
            # Ensure the item is not empty and fits within the window width
            if item:
                display_text = item[:width]
                self.window.addstr(idx, 0, display_text, curses.color_pair(2 if idx == self.current else 1))
        self.window.refresh()


class Search:
    current: int = 0
    key_press: dict = {curses.KEY_UP: -1, curses.KEY_DOWN: 1}
    top: int = 0

    def __init__(self, stdscreen, search_pattern: str):
        self.window = stdscreen
        self.window.nodelay(1)
        self.window.keypad(1)
        curses.curs_set(0)
        self.panel = panel.new_panel(self.window)
        self.panel.hide()
        panel.update_panels()
        self.items = []
        self.search_pattern = search_pattern.lower()
        self.items.append(("exit", "exit"))
        self.data_queue = Queue()

    def worker_thread(self, data_queue):
        for (dirpath, dirnames, filenames) in walk("documentation"):
            for filename in filenames:
                if filename.endswith('.txt') and self.search_pattern in filename:
                    path = join(dirpath, filename)
                    data_queue.put((filename[:-4], path))

    def find(self):
        Thread(target=self.worker_thread, args=(self.data_queue, ), daemon=True).start()
        self.panel.top()
        self.panel.show()
        self.window.clear()

        while True:
            self.window.erase()
            max_y, max_x = self.window.getmaxyx()
            visible_items = self.items[self.top : self.top + max_y - 2]

            try:
                message = self.data_queue.get_nowait()
                self.items.insert(-1, message)
            except Empty:
                pass

            for index, item in enumerate(visible_items, 1):
                mode = curses.A_REVERSE if (index - 1) == self.current else curses.A_NORMAL
                self.window.addstr(index, 1, "%d. %s" % (self.top + index, item[0]), mode)

            key_code = self.window.getch()
            items_amount = len(self.items) - 1

            if key_code in (curses.KEY_ENTER, ord("\n")):
                selected_item_index = self.top + self.current
                if selected_item_index == items_amount:
                    break
                self.panel.hide()
    
                editor_window = curses.newwin(max_y, max_x, 0, 0)
                editor_window.keypad(1)
                editor_panel = curses.panel.new_panel(editor_window)

                editor = TextEditor(editor_window, self.items[selected_item_index][-1])
                editor.run()
                editor_panel.hide()
                self.panel.show()
                curses.panel.update_panels()
                curses.doupdate()
            elif key_code in (curses.ascii.ESC, 81, 113):
                # ESC, 81: Q, 113: q
                break
            elif value := self.key_press.get(key_code):
                next_line = self.current + value
                if value == -1 and self.top > 0 and self.current == 0:
                    self.top -= 1
                elif value == 1 and next_line == max_y - 2 and self.top + next_line < len(self.items):
                    self.top += 1
                elif 0 <= next_line < min(max_y - 2, len(self.items)):
                    self.current = next_line
                elif value == 1 and self.top + next_line >= len(self.items):
                    self.current = min(self.current, len(self.items) - self.top - 1)

        self.window.clear()
        self.panel.hide()
        panel.update_panels()
        curses.doupdate()


def main(stdscreen):
    max_y, max_x = stdscreen.getmaxyx()
    stdscreen.addstr(0, 1, "Kivy-Docs", curses.A_BOLD)
    stdscreen.addstr(0, 10, " CLI (0.01) - Searching for: %s" % ARGS.find.lower(), curses.A_NORMAL)
    search_window = curses.newwin(max_y - 1, max_x, 1, 0)
    search_window.keypad(1)
    main_menu = Search(search_window, ARGS.find)
    stdscreen.refresh()
    main_menu.find()


if __name__ == "__main__":
    if content_handler():
        build_docs()
    curses.wrapper(main)