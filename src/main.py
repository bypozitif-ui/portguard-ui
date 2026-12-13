#!/usr/bin/env python3
"""
PortGuard UI v1.0.0
Lightweight Windows Port & Process Monitor GUI
Built by İnci Bilgi Teknolojileri (https://incibt.com)
"""

import csv
import os
import socket
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

try:
    import psutil
except ImportError:
    psutil = None

VERSION = "1.0.0"
BRAND_NAME = "İnci Bilgi Teknolojileri"
BRAND_DOMAIN = "incibt.com"
BRAND_URL = "https://incibt.com"

PROTECTED_PROCESSES = {
    "system",
    "system idle process",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "winlogon.exe",
}

# Light Theme Palette
BG_MAIN = "#F8FAFC"
BG_CARD = "#FFFFFF"
BORDER_COLOR = "#E2E8F0"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#64748B"
ACCENT_BLUE = "#2563EB"
ACCENT_BLUE_LIGHT = "#EFF6FF"
ACCENT_GREEN = "#16A34A"
ACCENT_RED = "#DC2626"
ACCENT_RED_BG = "#FEF2F2"


class PortGuardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"PortGuard UI v{VERSION}")
        self.root.geometry("1040x650")
        self.root.minsize(880, 540)
        self.root.configure(bg=BG_MAIN)

        self.all_records: list[dict] = []
        self.filtered_records: list[dict] = []
        self.current_filter = "ALL"  # ALL, LISTEN, ESTAB
        self.search_var = tk.StringVar()
        self.refresh_interval_var = tk.StringVar(value="5 sn")
        self.after_id = None

        self._setup_styles()
        self._build_ui()

        if psutil is None:
            messagebox.showerror(
                "Eksik Kütüphane",
                "psutil kütüphanesi bulunamadı.\nLütfen 'pip install psutil' komutunu çalıştırın.",
            )
            return

        self.refresh_data()
        self._schedule_auto_refresh()

    def _setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Treeview",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            fieldbackground=BG_CARD,
            rowheight=30,
            borderwidth=0,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#F1F5F9",
            foreground=TEXT_MUTED,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padding=(8, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", ACCENT_BLUE_LIGHT)],
            foreground=[("selected", TEXT_PRIMARY)],
        )

    def _build_ui(self):
        # 1. Top Header Bar
        header = tk.Frame(self.root, bg=BG_MAIN, padx=20, pady=14)
        header.pack(fill="x")

        title_wrap = tk.Frame(header, bg=BG_MAIN)
        title_wrap.pack(side="left")

        tk.Label(
            title_wrap,
            text="PortGuard UI",
            font=("Segoe UI", 16, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_MAIN,
        ).pack(side="left")

        tk.Label(
            title_wrap,
            text=f" v{VERSION}",
            font=("Segoe UI", 10),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(side="left", padx=(4, 0), pady=(4, 0))

        ctrl_wrap = tk.Frame(header, bg=BG_MAIN)
        ctrl_wrap.pack(side="right")

        tk.Label(
            ctrl_wrap,
            text="Canlı Yenileme:",
            font=("Segoe UI", 9),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(side="left", padx=(0, 6))

        interval_cb = ttk.Combobox(
            ctrl_wrap,
            textvariable=self.refresh_interval_var,
            values=["Kapalı", "3 sn", "5 sn", "10 sn"],
            state="readonly",
            width=8,
            font=("Segoe UI", 9),
        )
        interval_cb.pack(side="left", padx=(0, 8))
        interval_cb.bind("<<ComboboxSelected>>", lambda e: self._schedule_auto_refresh())

        refresh_btn = tk.Button(
            ctrl_wrap,
            text="Yenile",
            command=self.refresh_data,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground="#F1F5F9",
            relief="solid",
            bd=1,
            padx=14,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        refresh_btn.pack(side="left")

        # 2. KPI Summary Cards
        cards_frame = tk.Frame(self.root, bg=BG_MAIN, padx=20)
        cards_frame.pack(fill="x", pady=(0, 14))
        cards_frame.columnconfigure(0, weight=1)
        cards_frame.columnconfigure(1, weight=1)
        cards_frame.columnconfigure(2, weight=1)

        self.lbl_listen_val = self._create_kpi_card(
            cards_frame, 0, "DİNLENEN PORTLAR", "0 Port (LISTEN)", ACCENT_GREEN, pad_right=10
        )
        self.lbl_estab_val = self._create_kpi_card(
            cards_frame, 1, "AKTİF BAĞLANTILAR", "0 Bağlantı (ESTAB)", ACCENT_BLUE, pad_right=10
        )
        self.lbl_proc_val = self._create_kpi_card(
            cards_frame, 2, "KULLANAN UYGULAMA", "0 Farklı Süreç", TEXT_PRIMARY, pad_right=0
        )

        # 3. Search & Filter Bar
        filter_bar = tk.Frame(self.root, bg=BG_MAIN, padx=20)
        filter_bar.pack(fill="x", pady=(0, 12))

        search_box = tk.Frame(
            filter_bar,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        search_box.pack(side="left", fill="x", expand=True, padx=(0, 12))

        tk.Label(
            search_box, text="🔍", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9), padx=8
        ).pack(side="left")

        self.search_entry = tk.Entry(
            search_box,
            textvariable=self.search_var,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="flat",
            font=("Segoe UI", 9),
        )
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.search_var.trace_add("write", lambda *_: self.apply_filters())

        tabs_frame = tk.Frame(
            filter_bar,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        tabs_frame.pack(side="right")

        self.tab_buttons = {}
        for key, label in [
            ("ALL", "Tümü"),
            ("LISTEN", "Dinlenen (LISTEN)"),
            ("ESTAB", "Dış Bağlantılar"),
        ]:
            btn = tk.Button(
                tabs_frame,
                text=label,
                command=lambda k=key: self.set_filter(k),
                relief="flat",
                bd=0,
                padx=12,
                pady=5,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            )
            btn.pack(side="left")
            self.tab_buttons[key] = btn
        self._update_tab_styles()

        # 4. Data Table Container
        table_container = tk.Frame(
            self.root,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        table_container.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        columns = ("port", "proto", "status", "name", "pid", "ram", "path")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings", selectmode="browse")

        headers = {
            "port": ("Port", 75, "center"),
            "proto": ("Protokol", 75, "center"),
            "status": ("Durum", 115, "center"),
            "name": ("Uygulama Adı", 165, "w"),
            "pid": ("PID", 75, "center"),
            "ram": ("Bellek (RAM)", 100, "e"),
            "path": ("Dosya Yolu", 360, "w"),
        }
        for col, (text, width, anchor) in headers.items():
            self.tree.heading(col, text=text, command=lambda c=col: self.sort_column(c, False))
            self.tree.column(col, width=width, anchor=anchor)

        self.tree.tag_configure("LISTEN", foreground=ACCENT_GREEN)
        self.tree.tag_configure("ESTAB", foreground=ACCENT_BLUE)

        vsb = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<Double-1>", lambda e: self.open_file_location())

        # 5. Action Buttons Bar
        actions_bar = tk.Frame(self.root, bg=BG_MAIN, padx=20)
        actions_bar.pack(fill="x", pady=(0, 10))

        right_actions = tk.Frame(actions_bar, bg=BG_MAIN)
        right_actions.pack(side="right")

        self.btn_kill = tk.Button(
            right_actions,
            text="🗑 Süreci Sonlandır (Kill)",
            command=self.kill_selected_process,
            bg=ACCENT_RED_BG,
            fg=ACCENT_RED,
            activebackground="#FEE2E2",
            relief="solid",
            bd=1,
            padx=14,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            state="disabled",
            cursor="hand2",
        )
        self.btn_kill.pack(side="left", padx=(0, 8))

        self.btn_folder = tk.Button(
            right_actions,
            text="📁 Dosya Konumunu Aç",
            command=self.open_file_location,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground="#F1F5F9",
            relief="solid",
            bd=1,
            padx=14,
            pady=5,
            font=("Segoe UI", 9),
            state="disabled",
            cursor="hand2",
        )
        self.btn_folder.pack(side="left", padx=(0, 8))

        btn_export = tk.Button(
            right_actions,
            text="⬇ CSV Olarak Dışa Aktar",
            command=self.export_csv,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground="#F1F5F9",
            relief="solid",
            bd=1,
            padx=14,
            pady=5,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        btn_export.pack(side="left")

        # 6. Bottom Status & Brand Bar
        status_bar = tk.Frame(
            self.root,
            bg="#F1F5F9",
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=20,
            pady=7,
        )
        status_bar.pack(fill="x", side="bottom")

        self.status_label = tk.Label(
            status_bar,
            text="● Hazır • Taranıyor...",
            font=("Segoe UI", 8.5),
            fg=TEXT_MUTED,
            bg="#F1F5F9",
        )
        self.status_label.pack(side="left")

        brand_link = tk.Label(
            status_bar,
            text=f"{BRAND_NAME} • {BRAND_DOMAIN}",
            font=("Segoe UI", 8.5, "bold"),
            fg=ACCENT_BLUE,
            bg="#F1F5F9",
            cursor="hand2",
        )
        brand_link.pack(side="right")
        brand_link.bind("<Button-1>", lambda e: webbrowser.open(BRAND_URL))

    def _create_kpi_card(self, parent, col, title, default_val, val_color, pad_right=0):
        card = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        card.grid(row=0, column=col, sticky="ew", padx=(0, pad_right))

        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 8, "bold"),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        ).pack(anchor="w")

        val_lbl = tk.Label(
            card,
            text=default_val,
            font=("Segoe UI", 13, "bold"),
            fg=val_color,
            bg=BG_CARD,
        )
        val_lbl.pack(anchor="w", pady=(4, 0))
        return val_lbl

    def _update_tab_styles(self):
        for key, btn in self.tab_buttons.items():
            if key == self.current_filter:
                btn.configure(bg="#E2E8F0", fg=TEXT_PRIMARY)
            else:
                btn.configure(bg=BG_CARD, fg=TEXT_MUTED)

    def set_filter(self, filter_key: str):
        self.current_filter = filter_key
        self._update_tab_styles()
        self.apply_filters()

    def collect_connections(self) -> list[dict]:
        records = []
        proc_cache: dict[int, tuple[str, float, str]] = {}

        try:
            conns = psutil.net_connections(kind="inet")
        except Exception:
            conns = []

        for c in conns:
            if not c.laddr:
                continue
            port = c.laddr.port
            proto = "TCP" if c.type == socket.SOCK_STREAM else "UDP"
            status = c.status if c.status else ("UDP" if proto == "UDP" else "-")
            pid = c.pid or 0

            if pid not in proc_cache:
                if pid == 0:
                    proc_cache[pid] = ("System Idle Process", 0.0, "-")
                else:
                    try:
                        p = psutil.Process(pid)
                        name = p.name()
                        ram_mb = round(p.memory_info().rss / (1024 * 1024), 1)
                        try:
                            exe_path = p.exe()
                        except Exception:
                            exe_path = "Erişim Kısıtlı (Sistem Süreci)"
                        proc_cache[pid] = (name, ram_mb, exe_path)
                    except Exception:
                        proc_cache[pid] = ("Bilinmeyen Süreç", 0.0, "-")

            name, ram_mb, exe_path = proc_cache[pid]
            records.append(
                {
                    "port": port,
                    "proto": proto,
                    "status": status,
                    "name": name,
                    "pid": pid,
                    "ram_mb": ram_mb,
                    "path": exe_path,
                }
            )

        # Sort by listening first, then port ascending
        records.sort(key=lambda r: (0 if r["status"] == "LISTEN" else 1, r["port"], r["pid"]))
        return records

    def refresh_data(self):
        if psutil is None:
            return
        selected_pid_port = self._get_selected_key()
        self.all_records = self.collect_connections()

        listen_count = sum(1 for r in self.all_records if r["status"] == "LISTEN")
        estab_count = sum(1 for r in self.all_records if r["status"] == "ESTABLISHED")
        unique_procs = len({r["pid"] for r in self.all_records if r["pid"] > 0})

        self.lbl_listen_val.configure(text=f"{listen_count} Port (LISTEN)")
        self.lbl_estab_val.configure(text=f"{estab_count} Bağlantı (ESTAB)")
        self.lbl_proc_val.configure(text=f"{unique_procs} Farklı Süreç")

        self.apply_filters(restore_key=selected_pid_port)

    def apply_filters(self, restore_key=None):
        query = self.search_var.get().strip().lower()
        filtered = []

        for r in self.all_records:
            if self.current_filter == "LISTEN" and r["status"] != "LISTEN":
                continue
            if self.current_filter == "ESTAB" and r["status"] != "ESTABLISHED":
                continue

            if query:
                haystack = f"{r['port']} {r['name']} {r['pid']} {r['status']} {r['path']}".lower()
                if query not in haystack:
                    continue
            filtered.append(r)

        self.filtered_records = filtered
        self._populate_tree(restore_key)
        self.status_label.configure(
            text=f"● Hazır • {len(filtered)} aktif kayıt listelendi (Toplam: {len(self.all_records)})"
        )

    def _populate_tree(self, restore_key=None):
        for item in self.tree.get_children():
            self.tree.delete(item)

        target_iid = None
        for idx, r in enumerate(self.filtered_records):
            iid = f"{r['pid']}_{r['port']}_{idx}"
            tag = "LISTEN" if r["status"] == "LISTEN" else ("ESTAB" if r["status"] == "ESTABLISHED" else "")
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    r["port"],
                    r["proto"],
                    r["status"],
                    r["name"],
                    r["pid"],
                    f"{int(r['ram_mb'])} MB",
                    r["path"],
                ),
                tags=(tag,) if tag else (),
            )
            if restore_key and (r["pid"], r["port"]) == restore_key:
                target_iid = iid

        if target_iid:
            self.tree.selection_set(target_iid)
        self._on_row_select()

    def _get_selected_key(self):
        sel = self.tree.selection()
        if not sel:
            return None
        vals = self.tree.item(sel[0], "values")
        if not vals:
            return None
        return (int(vals[4]), int(vals[0]))

    def _get_selected_record(self) -> dict | None:
        sel = self.tree.selection()
        if not sel:
            return None
        vals = self.tree.item(sel[0], "values")
        if not vals:
            return None
        return {
            "port": int(vals[0]),
            "proto": vals[1],
            "status": vals[2],
            "name": vals[3],
            "pid": int(vals[4]),
            "ram": vals[5],
            "path": vals[6],
        }

    def _on_row_select(self, event=None):
        rec = self._get_selected_record()
        if not rec or rec["pid"] <= 4:
            self.btn_kill.configure(state="disabled")
            self.btn_folder.configure(state="disabled")
            return

        self.btn_kill.configure(state="normal")
        if rec["path"] and os.path.exists(rec["path"]):
            self.btn_folder.configure(state="normal")
        else:
            self.btn_folder.configure(state="disabled")

    def kill_selected_process(self):
        rec = self._get_selected_record()
        if not rec:
            return

        if rec["name"].lower() in PROTECTED_PROCESSES or rec["pid"] <= 4:
            messagebox.showwarning(
                "Korumalı Sistem Süreci",
                f"{rec['name']} (PID: {rec['pid']}) kritik bir Windows sistem sürecidir ve sonlandırılamaz.",
            )
            return

        confirm = messagebox.askyesno(
            "Süreci Sonlandır",
            f"Port {rec['port']} üzerindeki '{rec['name']}' (PID: {rec['pid']}) sürecini sonlandırmak istediğinize emin misiniz?",
        )
        if not confirm:
            return

        try:
            proc = psutil.Process(rec["pid"])
            proc.terminate()
            proc.wait(timeout=2)
            self.refresh_data()
        except psutil.AccessDenied:
            messagebox.showerror(
                "Erişim Reddedildi",
                "Bu süreci sonlandırmak için programı 'Yönetici Olarak Çalıştır' seçeneğiyle açmalısınız.",
            )
        except Exception as exc:
            messagebox.showerror("Hata", f"Süreç sonlandırılamadı:\n{exc}")

    def open_file_location(self):
        rec = self._get_selected_record()
        if not rec or not rec["path"] or not os.path.exists(rec["path"]):
            return
        if sys.platform == "win32":
            subprocess.run(["explorer", "/select,", os.path.normpath(rec["path"])])
        else:
            webbrowser.open(os.path.dirname(rec["path"]))

    def export_csv(self):
        if not self.filtered_records:
            messagebox.showinfo("Bilgi", "Dışa aktarılacak kayıt bulunamadı.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Dosyası", "*.csv")],
            initialfile="portguard-rapor.csv",
        )
        if not filepath:
            return

        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Port", "Protokol", "Durum", "Uygulama Adı", "PID", "RAM (MB)", "Dosya Yolu"])
            for r in self.filtered_records:
                writer.writerow([r["port"], r["proto"], r["status"], r["name"], r["pid"], r["ram_mb"], r["path"]])

        messagebox.showinfo("Başarılı", f"Rapor kaydedildi:\n{filepath}")

    def sort_column(self, col: str, reverse: bool):
        key_map = {
            "port": lambda r: r["port"],
            "proto": lambda r: r["proto"],
            "status": lambda r: r["status"],
            "name": lambda r: r["name"].lower(),
            "pid": lambda r: r["pid"],
            "ram": lambda r: r["ram_mb"],
            "path": lambda r: r["path"].lower(),
        }
        self.filtered_records.sort(key=key_map[col], reverse=reverse)
        self._populate_tree()
        self.tree.heading(col, command=lambda: self.sort_column(col, not reverse))

    def _schedule_auto_refresh(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        val = self.refresh_interval_var.get()
        mapping = {"3 sn": 3000, "5 sn": 5000, "10 sn": 10000}
        ms = mapping.get(val)
        if ms:
            self.after_id = self.root.after(ms, self._auto_refresh_tick)

    def _auto_refresh_tick(self):
        self.refresh_data()
        self._schedule_auto_refresh()


def main():
    root = tk.Tk()
    PortGuardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
