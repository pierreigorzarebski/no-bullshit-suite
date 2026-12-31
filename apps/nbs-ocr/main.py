import logging
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageGrab

from desktop import Window, button, colors, label, row
from recognize import extract
from screen import capture, select


class OCR(Window):
    def __init__(self):
        super().__init__("OCR", "Read images and PDFs with Windows OCR.", 850, 600)
        self.status = tk.StringVar(
            value="Uses the OCR language available for your Windows profile."
        )
        bar = row(self.body, pady=(0, 12))
        self.inputs = []
        for title, fn in [
            ("Select region", lambda: select(self, self.region)),
            ("Open image or PDF", self.open),
            ("Paste image", self.paste),
        ]:
            control = button(bar, title, fn, primary=not self.inputs)
            control.pack(side="left", padx=(0, 6))
            self.inputs.append(control)
        button(bar, "Save text", self.save).pack(side="right")
        button(bar, "Copy all", self.copy).pack(side="right", padx=6)
        label(self.body, textvariable=self.status, anchor="w", color=colors.muted).pack(
            side="bottom", fill="x", pady=(12, 0)
        )
        self.editor = tk.Text(
            self.body,
            undo=True,
            wrap="word",
            bg=colors.surface,
            fg=colors.text,
            insertbackground=colors.text,
            bd=0,
            padx=18,
            pady=14,
            font=("Segoe UI", 12),
            spacing3=6,
        )
        rail = ttk.Scrollbar(self.body, command=self.editor.yview)
        rail.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=rail.set)
        self.editor.pack(fill="both", expand=True)

    def open(self):
        if path := filedialog.askopenfilename(
            filetypes=[
                (
                    "Pictures and documents",
                    "*.pdf *.png *.jpg *.jpeg *.tiff *.tif *.bmp *.webp",
                ),
                ("All files", "*.*"),
            ]
        ):
            self.start(path)

    def region(self, rect, point):
        try:
            image = capture(rect)
        except OSError as exc:
            self.deiconify()
            messagebox.showerror("Screen region", str(exc))
            return
        self.deiconify()
        self.start(image)

    def paste(self):
        try:
            image = ImageGrab.grabclipboard()
            if isinstance(image, Image.Image):
                self.start(image)
            else:
                self.status.set("Copy an image to the clipboard first.")
        except OSError as exc:
            messagebox.showerror("Clipboard", str(exc))

    def start(self, source):
        if self.editor.get("1.0", "end-1c") and not messagebox.askyesno(
            "Replace text?", "Replace the current text after recognition?"
        ):
            return
        self.busy(True)

        def work():
            try:
                content = extract(source, lambda s: self.after(0, self.status.set, s))
            except Exception as exc:
                logging.getLogger(__name__).exception("OCR failed")
                self.after(0, self.finish, "", str(exc))
            else:
                self.after(0, self.finish, content, None)

        threading.Thread(target=work, daemon=True).start()

    def busy(self, flag):
        for widget in [*self.inputs, self.editor]:
            widget.configure(state="disabled" if flag else "normal")

    def finish(self, content, error):
        self.busy(False)
        if error is not None:
            self.status.set("Could not read the document.")
            messagebox.showerror("Windows OCR", error)
        elif content.strip():
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", content)
            self.status.set(
                f"{len(content):,} characters   ·   Check the text before using it."
            )
        else:
            self.status.set(
                "No words found. Try a clearer crop or check your Windows OCR languages."
            )

    def copy(self):
        if content := self.editor.get("1.0", "end-1c"):
            self.clipboard_clear()
            self.clipboard_append(content)
            self.status.set("Text copied.")

    def save(self):
        if path := filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("UTF-8 text", "*.txt")]
        ):
            try:
                Path(path).write_text(
                    self.editor.get("1.0", "end-1c"), encoding="utf-8"
                )
                self.status.set(f"Saved {Path(path).name}")
            except OSError as exc:
                messagebox.showerror("Save text", str(exc))


if __name__ == "__main__":
    OCR().run()
