"""Прокручиваемая статья с заголовками, формулами и рисунками из PDF."""
from pathlib import Path
import tkinter as tk

from PIL import Image, ImageTk

from . import appearance as visual


ARTICLE_DIR = Path(__file__).resolve().parent.parent / "assets" / "theory"


class TheoryText(tk.Text):
    def __init__(self, parent):
        super().__init__(parent, wrap="word", width=1, height=1, borderwidth=0,
                         highlightthickness=0, padx=24, pady=14, background="white",
                         foreground=visual.UI_COLORS["text"],
                         font=(visual.FONT_FAMILY, visual.BODY_FONT_SIZE), state="disabled")
        for tag, size in (("#", visual.TITLE_FONT_SIZE), ("##", visual.HEADING_FONT_SIZE),
                          ("###", visual.BODY_FONT_SIZE + 2)):
            self.tag_configure(tag, font=(visual.FONT_FAMILY, size, "bold"),
                               spacing1=12, spacing3=8)
        self.tag_configure("body", spacing3=10)
        self.tag_configure("figure", justify="center", spacing1=6, spacing3=12)
        self.tag_configure("caption", justify="center", spacing3=12, foreground=visual.UI_COLORS["muted"])
        self.language = None
        self.photos = {}  # Tk хранит только имена изображений, ссылки нужны до закрытия страницы.
        self._width = 0
        self.bind("<Configure>", self._resize_images)

    def show_language(self, language):
        if language == self.language:
            return
        position = self.yview()[0] if self.language else 0
        blocks = (ARTICLE_DIR / f"{language}.md").read_text(encoding="utf-8").strip().split("\n\n")
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.photos.clear()
        for block in blocks:
            if block.startswith("!["):
                caption, filename = block[2:-1].rsplit("](", 1)
                # Размер уточняется, когда Tk сообщит фактическую ширину окна.
                self.image_create("end", name=filename, image="", align="center")
                self.insert("end", "\n", "figure")
                self.tag_add("figure", filename)
                self.photos[filename] = None
                if filename.startswith("plot-"):
                    self.insert("end", caption + "\n", "caption")
            else:
                marker, _, title = block.partition(" ")
                if marker in ("#", "##", "###"):
                    self.insert("end", title + "\n", marker)
                else:
                    self.insert("end", block + "\n", "body")
        self.configure(state="disabled")
        self.language = language
        self._width = 0
        self._resize_images()
        self.yview_moveto(position)

    def _resize_images(self, event=None):
        if not self.photos:
            return
        # До появления вкладки Tk возвращает ширину 1.
        widget_width = event.width if event else self.winfo_width()
        if widget_width <= 1:
            return
        width = min(1100, max(1, widget_width - 2 * int(self.cget("padx")) - 4))
        if width == self._width:
            return
        self._width = width
        for filename in self.photos:
            with Image.open(ARTICLE_DIR / filename) as source:
                # Формулы выведены из PDF с масштабом 4 пикселя на пункт.
                # Приводим к высоте основного шрифта, графики вписываем по ширине.
                if not filename.startswith("plot-"):
                    font_pixels = self.winfo_fpixels(f"{visual.BODY_FONT_SIZE}p")
                    target = round(source.width * font_pixels / (4 * 11))
                else:
                    target = source.width
                target = max(1, min(width, target))
                previous = self.photos[filename]
                if previous is not None and previous.width() == target:
                    continue
                height = max(1, round(source.height * target / source.width))
                frame = source.resize((target, height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(frame, master=self)
            self.image_configure(filename, image=photo)
            self.photos[filename] = photo
