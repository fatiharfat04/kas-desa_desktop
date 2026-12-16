"""Penyunting logo di halaman Pengaturan Desa. Draf hanya hidup di halaman ini."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from components.notification import show_toast
from core.exceptions import AppError
from core.logging_config import get_logger
from services import settings_service
from theme import COLORS as C, FONTS, panel
from utils.logo import BACKGROUNDS, FRAMES, SAMPLES, Logo, choose_file, render_logo, sample

logger = get_logger("logo_editor")


def _icon(kind, color):
    image = Image.new("RGBA", (48, 48))
    pen = ImageDraw.Draw(image)
    if kind == "image":
        pen.rounded_rectangle((4, 7, 43, 40), 5, outline=color, width=4)
        pen.ellipse((12, 13, 19, 20), fill=color)
        pen.line((6, 35, 17, 26, 22, 31, 32, 20, 42, 31), fill=color, width=4)
    elif kind == "trash":
        pen.line((4, 11, 44, 11), fill=color, width=4)
        pen.line((17, 5, 31, 5), fill=color, width=4)
        pen.line((10, 12, 13, 42, 35, 42, 38, 12), fill=color, width=4)
        for x in (20, 28):
            pen.line((x, 18, x, 35), fill=color, width=3)
    else:
        pen.line((5, 25, 18, 38, 42, 10), fill=color, width=6)
    return ctk.CTkImage(image, size=(16, 16))


class LogoEditor(ctk.CTkFrame):
    def __init__(self, master, session, can_edit, on_changed):
        super().__init__(master, fg_color=C["background"], corner_radius=0)
        self.session = session
        self.can_edit = can_edit
        self.on_changed = on_changed
        self.state = "normal" if can_edit else "disabled"
        self.saved = self.draft = Logo()
        self.source = self.draft.image()
        self.warning = ""
        self.busy = False
        self.pending = None
        self.frame = tk.StringVar(self)
        self.background = tk.StringVar(self)
        self.scale = tk.IntVar(self, 100)
        self.sidebar = tk.BooleanVar(self)
        self.report = tk.BooleanVar(self)
        self.groups = []
        self._build()
        self.bind("<Unmap>", self._cancel_preview)

    def px(self, n):
        return round(self._apply_widget_scaling(n))

    def font(self, name):
        family, size, *weight = FONTS[name]
        return (family, -self.px(size), *weight)

    def _label(self, master, text, font="body", color="text", **options):
        return tk.Label(master, text=text, font=self.font(font), fg=C[color],
                        bg=master.cget("bg"), padx=0, pady=0, **options)

    def _caption(self, master, title, note="", top=0):
        row = tk.Frame(master, bg=master.cget("bg"))
        row.pack(fill="x", pady=(self.px(top), self.px(8)))
        self._label(row, title, "small_bold", "text_muted").pack(side="left")
        caption = self._label(row, note, "small", "text_muted")
        caption.pack(side="right")
        return caption

    def _button(self, parent, text, icon, command):
        danger = icon == "trash"
        return ctk.CTkButton(
            parent, text=text, command=command, height=36, width=141,
            font=FONTS["h3"], state=self.state, corner_radius=6,
            image=_icon(icon, C["danger"] if danger else C["white"]),
            fg_color=C["white"] if danger else C["primary"],
            border_width=1 if danger else 0, border_color=C["danger_text"],
            text_color=C["danger"] if danger else C["white"],
            hover_color=C["danger_soft"] if danger else C["primary_hover"])

    def _build(self):
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x")
        head.columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="Pengaturan Logo Desa", font=FONTS["h2"],
                     text_color=C["text"]).grid(row=0, column=0, sticky="w")
        self.upload = self._button(head, "Unggah Logo", "image", self._pick)
        self.upload.grid(row=0, column=1, sticky="e")
        self.description = ctk.CTkLabel(
            self, text="Unggah lambang resmi desa untuk ditampilkan pada bilah samping "
                       "aplikasi dan kepala laporan PDF/Excel.",
            text_color=C["text_muted"], font=FONTS["body"], anchor="w", justify="left")
        self.description.pack(fill="x", pady=(2, 12))

        card = self.card = panel(self)
        card.pack(fill="x")
        card.columnconfigure(0, weight=58, uniform="logo")
        card.columnconfigure(1, weight=42, uniform="logo")
        self.left = tk.Frame(card, bg=C["white"], padx=self.px(20), pady=self.px(18))
        self.right = tk.Frame(card, bg=C["border"])
        preview = tk.Frame(self.right, bg=C["background"], padx=self.px(20), pady=self.px(18))
        preview.pack(fill="both", expand=True, padx=(1, 0))
        self._build_inputs()
        self._build_previews(preview)

        footer = tk.Frame(card, bg=C["border"])
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=(0, 4))
        actions = tk.Frame(footer, bg=C["white"], padx=self.px(17), pady=self.px(12))
        actions.pack(fill="x", pady=(1, 0))
        actions.columnconfigure(0, weight=1)
        self.status = self._label(actions, "", color="text_muted", justify="left")
        self.status.grid(row=0, column=0, sticky="w")
        buttons = tk.Frame(actions, bg=C["white"])
        buttons.grid(row=0, column=1, sticky="e")
        self.delete = self._button(buttons, "Hapus Logo", "trash", self._delete)
        self.delete.pack(side="left", padx=(0, 10))
        self.save = self._button(buttons, "Simpan Logo", "check", self._save)
        self.save.pack(side="left")
        self._actions()
        card.bind("<Configure>", self._layout)

    def _layout(self, event):
        width = int(self._reverse_widget_scaling(event.width))
        if width < 10:
            return
        stacked = width < 900
        self.left.grid(row=0, column=0, columnspan=2 if stacked else 1,
                       sticky="nsew", padx=(3, 3 if stacked else 0), pady=(4, 0))
        self.right.grid(row=int(stacked), column=0 if stacked else 1,
                        columnspan=2 if stacked else 1, sticky="nsew",
                        padx=(3 if stacked else 0, 3), pady=(0 if stacked else 4, 0))
        self.upload.grid_configure(row=int(width < 380), column=int(width >= 380))
        self.description.configure(wraplength=width - 8)
        self.status.grid_configure(columnspan=2 if width < 590 else 1)
        self.status.configure(wraplength=self.px(max(120, width - (44 if width < 590 else 358))))
        self.save.master.grid_configure(row=int(width < 590), pady=(8 if width < 590 else 0, 0))
        columns = 1 if width < 510 else 2
        for idx, group in enumerate(self.groups):
            group.grid(row=idx // columns, column=idx % columns, sticky="new",
                       columnspan=3 - columns, pady=(self.px(14), 0),
                       padx=(self.px(10) if columns == 2 and idx % 2 else 0,
                             self.px(10) if columns == 2 and not idx % 2 else 0))

    def _build_inputs(self):
        left = self.left
        self.meta = self._caption(left, "BERKAS LOGO")
        self.drop = tk.Canvas(
            left, bg=C["secondary_soft"], height=self.px(102), width=1,
            highlightthickness=1, highlightbackground=C["white"],
            highlightcolor=C["primary"], takefocus=self.can_edit,
            cursor="hand2" if self.can_edit else "")
        self.drop.pack(fill="x")
        self.dnd = False
        if self.can_edit:
            for event in ("<Button-1>", "<Return>", "<space>"):
                self.drop.bind(event, self._pick)
            try:
                from tkinterdnd2 import DND_FILES, TkinterDnD
                TkinterDnD.require(self.winfo_toplevel())
                self.drop.drop_target_register(DND_FILES)
                self.drop.dnd_bind("<<Drop>>", self._drop)
                self.dnd = True
            except (ImportError, RuntimeError, tk.TclError, OSError):
                logger.warning("Seret-lepas tidak tersedia. Gunakan dialog berkas.")
        self.drop.bind("<Configure>", self._draw_drop)
        self._caption(left, "CONTOH LAMBANG CEPAT", top=16)
        samples = tk.Frame(left, bg=C["white"])
        samples.pack(fill="x")
        self.samples = {}
        for i, (key, name) in enumerate(SAMPLES.items()):
            samples.columnconfigure(i, weight=1, uniform="samples")
            try:
                emblem = sample(key)
            except (AppError, OSError):
                logger.warning("Contoh logo %s tidak tersedia", key)
                self._label(samples, name + "\nTidak tersedia", "small", "text_muted").grid(
                    row=0, column=i)
                continue
            icon = ImageTk.PhotoImage(emblem.resize((self.px(27),) * 2, Image.Resampling.LANCZOS),
                                      master=self)
            outline = tk.Frame(samples, bg=C["border"], padx=1, pady=1)
            outline.grid(row=0, column=i, sticky="nsew", padx=(5 if i else 0, 0))
            btn = tk.Button(outline, text="  " + name, image=icon, compound="left",
                            font=self.font("small_bold"), fg=C["text"], state=self.state,
                            relief="flat", bd=0, activebackground=C["primary_soft"],
                            wraplength=self.px(105), padx=3, pady=self.px(7),
                            command=lambda k=key: self._sample(k))
            btn.image = icon
            btn.pack(fill="both", expand=True)
            self.samples[key] = btn
        tk.Frame(left, height=1, bg=C["border"]).pack(fill="x", pady=(self.px(16), 0))
        controls = tk.Frame(left, bg=C["white"])
        controls.pack(fill="x")
        controls.columnconfigure((0, 1), weight=1, uniform="controls")
        for title in ("Bentuk Bingkai", "Latar Belakang Logo", "Skala Gambar", "Lokasi Tampilan"):
            group = tk.Frame(controls, bg=C["white"])
            self.groups.append(group)
            row = tk.Frame(group, bg=C["white"])
            row.pack(fill="x", pady=(0, self.px(7)))
            self._label(row, title, "body_bold").pack(side="left")
            if title == "Skala Gambar":
                self.percent = self._label(row, "", "body_bold", "primary")
                self.percent.pack(side="right")
        for group, var, values in ((self.groups[0], self.frame, FRAMES),
                                   (self.groups[1], self.background, BACKGROUNDS)):
            choices = tk.Frame(group, bg=C["border"], padx=1, pady=1)
            choices.pack(fill="x")
            for i, (key, text) in enumerate(values.items()):
                choices.columnconfigure(i, weight=1, uniform="segment")
                tk.Radiobutton(
                    choices, variable=var, value=key, text=text.replace(" ", "\n"),
                    indicatoron=False, relief="flat", offrelief="flat", bd=0,
                    bg=C["white"], fg=C["primary"], font=self.font("small_bold"),
                    selectcolor=C["primary_soft"], activebackground=C["badge_primary"],
                    state=self.state, pady=self.px(5), height=2, command=self._changed,
                ).grid(row=0, column=i, sticky="nsew", padx=(int(i > 0), 0))
        self.slider = tk.Scale(
            self.groups[2], orient="horizontal", from_=50, to=150, resolution=5,
            variable=self.scale, showvalue=False, bg=C["primary"], activebackground=C["primary_hover"],
            troughcolor=C["border"], sliderrelief="flat", sliderlength=self.px(16),
            width=self.px(14), bd=0, highlightthickness=0, state=self.state,
            command=self._changed)
        self.slider.pack(fill="x", pady=self.px(6))
        ttk.Style(self).configure("Logo.TCheckbutton", background=C["white"],
                                  foreground=C["text"], font=self.font("body"))
        for title, var in (("Bilah Samping", self.sidebar), ("Kop Laporan", self.report)):
            ttk.Checkbutton(self.groups[3], text=title, variable=var, command=self._changed,
                            style="Logo.TCheckbutton", state=self.state).pack(anchor="w")

    def _draw_drop(self, event):
        area = self.drop
        area.delete("all")
        w, h = event.width, event.height
        x, y = w // 2, self.px(22)
        area.create_rectangle(2, 2, w-3, h-3, dash=(5, 4), outline=C["secondary"])
        area.create_line(x, y+7, x, y-9, arrow=tk.LAST, width=2, fill=C["primary"])
        area.create_line(x-10, y+5, x-10, y+11, x+10, y+11, x+10, y+5, width=2, fill=C["primary"])
        hint = "Klik untuk memilih berkas" + (" atau seret & lepas di sini" if self.dnd else "")
        area.create_text(x, self.px(52), text=hint if self.can_edit else "Hanya Admin dapat mengubah logo",
                         font=self.font("h3"), fill=C["primary"], width=w-16, justify="center")
        area.create_text(x, self.px(79), text="Format PNG, JPG, SVG, atau WEBP · Maksimal 2 MB · Disarankan rasio 1:1",
                         font=self.font("small"), fill=C["text_muted"], width=w-16, justify="center")

    def _build_previews(self, master):
        self._caption(master, "PRATINJAU BILAH SAMPING", "Tampilan Logo")
        strip = tk.Frame(master, bg=C["primary"], padx=self.px(16), pady=self.px(14))
        strip.pack(fill="x")
        strip.columnconfigure(1, weight=1)
        self.side_image = self._label(strip, "")
        self._label(strip, "KAS DESA", "h2", "white").grid(row=0, column=1, sticky="w")
        self.subtitle = self._label(strip, "", "small", "primary_soft_text", justify="left")
        self.subtitle.grid(row=1, column=1, sticky="w", pady=(3, 0))
        strip.bind("<Configure>", lambda e: self.subtitle.configure(wraplength=max(50, e.width-self.px(100))))
        self._caption(master, "PRATINJAU KOP LAPORAN", "PDF / Excel", top=24)
        page = tk.Frame(master, bg=C["white"], highlightthickness=1,
                        highlightbackground=C["border_strong"], padx=self.px(14), pady=self.px(18))
        page.pack(fill="both", expand=True)
        head = self.report_head = tk.Frame(page, bg=C["white"])
        head.pack(fill="x", expand=True)
        head.columnconfigure(1, weight=1)
        self.paper_image = self._label(head, "")
        self.lines = []
        for i, font in enumerate(("small_bold", "small_bold", "h3", "tiny")):
            line = self._label(head, "", font, "text" if i < 3 else "text_muted")
            line.grid(row=i, column=1, pady=2)
            self.lines.append(line)
        head.bind("<Configure>", lambda _: self._wrap_report())
        tk.Frame(page, bg=C["text"], height=2).pack(fill="x", pady=self.px(13))
        self.title = self._label(page, "", "small_bold", wraplength=self.px(280))
        self.title.pack(pady=(0, self.px(6)))

    def _wrap_report(self):
        space = self.px(55) if self.draft.report else 0
        self.report_head.columnconfigure((0, 2), minsize=space)
        for line in self.lines:
            line.configure(wraplength=max(60, self.report_head.winfo_width() - 2 * space - 4))

    def refresh(self, settings):
        year = dt.date.today().year
        village = settings.village_name or "(Nama desa belum diatur)"
        self.subtitle.configure(text=f"{village} · TA {year}" if settings.village_name else "Keuangan Desa")
        region = (settings.regency or "").upper()
        if region and not region.startswith(("KOTA ", "KABUPATEN ")):
            region = "KABUPATEN " + region
        district = (settings.subdistrict or "").upper()
        if district and not district.startswith("KECAMATAN "):
            district = "KECAMATAN " + district
        for label, text in zip(self.lines, ("PEMERINTAH " + region if region else "",
                                           district, village.upper(), settings.address or "")):
            label.configure(text=text)
            if text:
                label.grid()
            else:
                label.grid_remove()
        self.title.configure(text=f"LAPORAN BUKU KAS UMUM · TA {year}")
        saved, image, warning = settings_service.get_logo(self.session)
        if saved != self.saved or warning != self.warning or not self.frame.get():
            self.saved = self.draft = saved
            self.source, self.warning = image, warning
            self._sync()
            self._status(warning, error=bool(warning))
        self._preview()

    def _sync(self):
        for attr in ("frame", "background", "scale", "sidebar", "report"):
            getattr(self, attr).set(getattr(self.draft, attr))
        self.percent.configure(text=f"{self.draft.scale}%")
        for key, button in self.samples.items():
            active = key == self.draft.source
            button.master.configure(bg=C["secondary"] if active else C["border"])
            button.configure(bg=C["secondary_soft"] if active else C["white"],
                             fg=C["primary"] if active else C["text"])
        parts = []
        if self.draft.source not in (".svg", "padi", "pendopo"):
            parts.append(f"{self.source.width} × {self.source.height} px")
        if self.draft.data:
            size = len(self.draft.data)
            parts.append(f"{size / 1024:.1f} KB" if size >= 1024 else f"{size} byte")
        elif self.draft.source != "default":
            parts.append("SVG · " + SAMPLES[self.draft.source])
        self.meta.configure(text=" · ".join(parts))
        self._actions()

    def _actions(self):
        enabled = self.can_edit and not self.busy
        dirty = self.draft != self.saved
        custom = self.saved != self.saved.reset() or self.warning
        self.save.configure(state="normal" if enabled and dirty else "disabled",
                            text="Menyimpan…" if self.busy else "Simpan Logo",
                            fg_color=C["primary"] if dirty or self.busy else C["border"],
                            text_color_disabled=C["white"] if self.busy else C["text_muted"])
        self.delete.configure(state="normal" if enabled and custom else "disabled")

    def _status(self, text="", error=False):
        if not text:
            text = ("Perubahan belum disimpan" if self.draft != self.saved
                    else SAMPLES.get(self.saved.source, "Logo unggahan"))
        self.status.configure(text=text, fg=C["danger"] if error else C["primary"])

    def _pick(self, event=None):
        if not self.can_edit or self.busy:
            return
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(), title="Pilih logo desa",
            filetypes=[("Gambar logo", "*.png *.jpg *.jpeg *.svg *.webp"),
                       ("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg"),
                       ("SVG", "*.svg"), ("WEBP", "*.webp")])
        if path:
            self._import(path)
        # Jangan teruskan Enter ke binding jendela login.
        return "break"

    def _drop(self, event):
        try:
            paths = self.drop.tk.splitlist(event.data)
        except tk.TclError:
            paths = ()
        if len(paths) != 1:
            self._file_error("Pilih hanya satu berkas logo.")
            return "refuse_drop"
        return "copy" if self._import(paths[0]) else "refuse_drop"

    def _file_error(self, text):
        self._status(text, error=True)
        if self.status.winfo_rooty() > self.winfo_toplevel().winfo_rooty() + self.winfo_toplevel().winfo_height():
            show_toast(self.winfo_toplevel(), text, "error")

    def _import(self, path):
        if not self.can_edit or self.busy:
            return False
        try:
            self.draft, self.source = choose_file(self.draft, path)
        except AppError as exc:
            self._file_error(exc.user_message)
            return False
        self._sync()
        self._status()
        self._preview()
        return True

    def _sample(self, key):
        if self.can_edit and not self.busy:
            self.draft = replace(self.draft, source=key, data=None)
            self.source = sample(key)
            self._sync()
            self._status()
            self._preview()

    def _changed(self, _value=None):
        if not self.can_edit or self.busy:
            return
        updated = replace(self.draft, frame=self.frame.get(), background=self.background.get(),
                          scale=self.scale.get(), sidebar=self.sidebar.get(), report=self.report.get())
        if self.draft == updated:
            return
        self.draft = updated
        self.percent.configure(text=f"{self.draft.scale}%")
        self._actions()
        self._status()
        self._cancel_preview()
        self.pending = self.after(45, self._preview)

    def _cancel_preview(self, event=None):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None

    def _preview(self):
        self._cancel_preview()
        self._wrap_report()
        for label, visible, size in ((self.side_image, self.draft.sidebar, 42),
                                     (self.paper_image, self.draft.report, 48)):
            if not visible:
                label.grid_remove()
                continue
            label.image = ImageTk.PhotoImage(render_logo(self.source, self.draft, self.px(size)), master=self)
            label.configure(image=label.image)
            side = label == self.side_image
            label.grid(row=0, column=0, rowspan=2 if side else 4, sticky="w",
                       padx=(0, self.px(12) if side else 0))

    def _delete(self):
        if self.can_edit and not self.busy and messagebox.askyesno(
                "Hapus Logo", "Kembalikan logo dan gaya ke bawaan? Draf yang belum disimpan "
                "akan dibuang. Lokasi tampilan tersimpan tetap berlaku.",
                parent=self.winfo_toplevel()):
            self._save(reset=True)

    def _save(self, reset=False):
        if self.busy or not self.can_edit or (not reset and self.saved == self.draft):
            return
        self.busy = True
        self._actions()
        self.update_idletasks()
        try:
            result = settings_service.save_logo(self.session, None if reset else self.draft)
        except AppError as exc:
            self._status(exc.user_message, error=True)
            return
        except Exception:
            logger.exception("Gagal menyimpan logo")
            self._status("Logo gagal disimpan. Periksa izin tulis dan ruang penyimpanan.", error=True)
            return
        finally:
            self.busy = False
            self._actions()
        self.saved = self.draft = result
        self.warning = ""
        if reset:
            self.source = result.image()
        self._sync()
        self._preview()
        locations = " dan ".join(label for label, active in (
            ("bilah samping", result.sidebar), ("kop laporan", result.report)) if active)
        self._status("Logo dikembalikan ke bawaan" if reset else
                     f"Logo disimpan untuk {locations}" if locations else
                     "Logo disimpan tanpa ditampilkan")
        try:
            self.on_changed()
        except Exception:
            logger.exception("Gagal memperbarui bilah samping")
            self._status("Logo tersimpan. Buka ulang aplikasi untuk memuat bilah samping.", error=True)

    def destroy(self):
        self._cancel_preview()
        super().destroy()
