#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Flydigi Firmware Checker — macOS/Windows GUI using curl for verified HTTPS."""

import json
import itertools
import shutil
import subprocess
from urllib.parse import urlencode
import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import urlparse, unquote

API_URL = "https://space_station.flydigi.com/api/Update/firmware"
TEST_API_URL = "https://testapi.flydigi.com/pc/Update/firmware"
API_URLS = (API_URL, TEST_API_URL)

LEGACY_API_BASE = "http://api.flydigi.com//android/v3/Firmwares/"
LEGACY_PROFILES = {
    "Vader 4 Pro — основная": ("F4", "ch573", "ru", "6.9.3.0"),
    "Vader 4 Pro — приёмник": ("F4DONGLE", "ch571", "ru", "0.4.5.6"),
    "Apex 3 — основная": ("k1", "ch573", "ru", "6.4.6.3"),
    "Apex 3 — приёмник": ("DONGLE", "ch571", "ru", "1.0.2.8"),
    "Apex 3 — курки": ("K1TRIGGER", "ch573", "ru", "2.1.9"),
    "Apex 4 — основная": ("k2", "ch573", "ru", "6.8.2.8"),
    "Apex 4 — приёмник": ("K2DONGLE", "ch571", "ru", "0.4.1.5"),
    "Apex 4 — экран": ("K2LCD", "ch573", "ru", "0.1.2.0"),
    "Apex 4 Black Myth — экран": ("K2LCD", "ch573", "ru", "0.2.0.3"),
    "Apex 4 — курки": ("K2TRIGGER", "ch573", "ru", "3.0.9"),
    "Vader 3 / 3 Pro — основная": ("F3", "ch573", "ru", "6.7.4.9"),
    "Vader 3 / 3 Pro — приёмник": ("F3DONGLE", "ch571", "ru", "0.4.1.7"),
    "Vader 3 / 3 Pro — SI": ("F3SI", "kaizhi", "cn", "3.0.2"),
    "DireWolf 1 — основная": ("fp1", "ch573", "ru", "6.5.2.7"),
    "DireWolf 1 — приёмник": ("FP1DONGLE", "ch571", "ru", "2.0.0.9"),
    "DireWolf 2 — основная": ("fp2", "ch573", "ru", "5.1.1.1"),
    "DireWolf 2 — приёмник": ("FP1DONGLE", "ch571", "ru", "2.0.0.9"),
}
TEST_DEFAULTS = {
    "device_code": "k6", "device_id": "149", "app_version": "5.1.0.12",
    "main_chip": "9.0.9.2", "dongle_chip": "", "screen_chip": "0.1.4.1",
    "si_chip": "0.1.0.9", "rf_chip": "1.0.6.6",
}
FIELDS = [
    ("device_code", "Код устройства", "F5"),
    ("device_id", "ID устройства", "130"),
    ("app_version", "Версия приложения", "5.0.0"),
    ("main_chip", "Main chip", "7.2.2.0"),
    ("dongle_chip", "Dongle chip", "0.4.8.0"),
    ("screen_chip", "Screen chip", "0.1.4.1"),
    ("si_chip", "SI chip", "3.6.0.0"),
    ("rf_chip", "RF chip", "1.0.4.0"),
]

class FirmwareChecker:
    def __init__(self, root):
        self.root = root
        root.title("Flydigi Firmware Checker")
        root.geometry("900x940")
        root.minsize(700, 720)
        self.vars = {}
        self._build()
        self._on_api_url_selected()

    def _build(self):
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Flydigi Firmware Checker",
                  font=("TkDefaultFont", 17, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Поиск актуальных прошивок по версиям компонентов",
                  foreground="#777").pack(anchor="w", pady=(2, 14))

        endpoint = ttk.LabelFrame(outer, text="Адрес API", padding=10)
        endpoint.pack(fill="x", pady=(0, 12))
        self.url_var = tk.StringVar(value=API_URL)
        ttk.Combobox(
            endpoint, textvariable=self.url_var,
            values=API_URLS, state="normal"
        ).pack(fill="x")
        self.url_combo = endpoint.winfo_children()[-1]
        self.url_combo.bind("<<ComboboxSelected>>", self._on_api_url_selected)
        ttk.Label(endpoint, text="Режим API:").pack(anchor="w", pady=(8, 2))
        self.mode_var = tk.StringVar(value="Современный API (POST)")
        ttk.Combobox(endpoint, textvariable=self.mode_var,
                     values=("Современный API (POST)", "Старый API (GET)"),
                     state="readonly").pack(fill="x")
        ttk.Label(endpoint, text="Профиль старого устройства:").pack(anchor="w", pady=(8, 2))
        self.legacy_profile_var = tk.StringVar(value="Vader 4 Pro — основная")
        ttk.Combobox(endpoint, textvariable=self.legacy_profile_var,
                     values=tuple(LEGACY_PROFILES), state="readonly").pack(fill="x")
        ttk.Label(endpoint, text="Список прошивок старого API:").pack(anchor="w", pady=(8, 2))
        self.legacy_endpoint_var = tk.StringVar(value="pcNew — новые прошивки")
        ttk.Combobox(endpoint, textvariable=self.legacy_endpoint_var,
                     values=("pcNew — новые прошивки", "pcOld — новые и старые"),
                     state="readonly").pack(fill="x")
        ttk.Label(
            endpoint, text="Выберите сервер из списка или введите собственный HTTPS-адрес",
            foreground="#777"
        ).pack(anchor="w", pady=(4, 0))

        fields = ttk.LabelFrame(outer, text="Параметры устройства", padding=10)
        fields.pack(fill="x", pady=(0, 12))
        for i, (key, label, default) in enumerate(FIELDS):
            row, col = divmod(i, 2)
            cell = ttk.Frame(fields)
            cell.grid(row=row, column=col, sticky="ew",
                      padx=(0 if col == 0 else 14, 8), pady=5)
            ttk.Label(cell, text=label).pack(anchor="w")
            var = tk.StringVar(value=default)
            self.vars[key] = var
            ttk.Entry(cell, textvariable=var).pack(fill="x", pady=(3, 0))
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=1)

        options = ttk.Frame(outer)
        options.pack(fill="x", pady=(0, 10))
        ttk.Label(options, text="Формат тела запроса:").pack(side="left")
        self.format_var = tk.StringVar(value="JSON")
        ttk.Combobox(options, textvariable=self.format_var,
                     values=("JSON", "Form URL Encoded"),
                     state="readonly", width=20).pack(side="left", padx=8)
        ttk.Label(options, text="Метод: POST · HTTPS-проверка включена").pack(side="left", padx=10)
        self.omit_app_version_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            outer, text="Не отправлять app_version (экспериментальный режим)",
            variable=self.omit_app_version_var
        ).pack(anchor="w", pady=(0, 10))

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(0, 10))
        self.send_btn = ttk.Button(actions, text="Отправить запрос", command=self.send_request)
        self.send_btn.pack(side="left")
        self.firmware_btn = ttk.Button(actions, text="Окно найденных прошивок",
                                       command=self.show_firmware_window, state="disabled")
        self.firmware_btn.pack(side="left", padx=8)
        self.last_response = None
        self.last_response_source = None
        self.probe_btn = ttk.Button(actions, text="Автоперебор вариантов", command=self.auto_probe)
        self.probe_btn.pack(side="left", padx=8)
        ttk.Button(actions, text="Очистить", command=self.clear_output).pack(side="left", padx=4)
        ttk.Button(actions, text="Копировать ответ", command=self.copy_output).pack(side="left")

        self.status_var = tk.StringVar(value="Готово к отправке")
        ttk.Label(outer, textvariable=self.status_var,
                  foreground="#666").pack(anchor="w", pady=(0, 6))

        result_frame = ttk.LabelFrame(outer, text="Ответ сервера", padding=8)
        result_frame.pack(fill="both", expand=True)
        self.output = tk.Text(result_frame, wrap="word", height=20,
                              font=("TkFixedFont", 10), undo=False)
        scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=scrollbar.set)
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.output.insert("1.0", "Здесь появится ответ сервера.\n")

        ttk.Label(outer,
                  text="Запрос отправляется системным curl. Проверка сертификата и имени сервера сохраняется; если Windows не может проверить отзыв сертификата, выполняется повтор без CRL/OCSP-проверки.",
                  foreground="#777", wraplength=800).pack(anchor="w", pady=(8, 0))

    def _payload(self):
        data = {k: v.get().strip() for k, v in self.vars.items()}
        if not data["device_code"] or not data["device_id"]:
            raise ValueError("Заполните device_code и device_id.")
        url = self.url_var.get().strip()
        if not url.startswith("https://"):
            raise ValueError("Адрес API должен начинаться с https://.")

        # Experimental mode: omit app_version completely from the POST body.
        if self.omit_app_version_var.get():
            data.pop("app_version", None)
        return url, data

    @staticmethod
    def _api_extra_headers(url, data):
        """The test API requires appversion as an HTTP header, separately from JSON app_version."""
        if url.rstrip("/") == TEST_API_URL:
            version = data.get("app_version") or data.get("appversion")
            if version:
                return [f"appversion: {version}"]
        return []


    def _on_api_url_selected(self, _event=None):
        if self.url_var.get().strip().rstrip("/") == TEST_API_URL:
            for key, value in TEST_DEFAULTS.items():
                self.vars[key].set(value)

    def _legacy_request_url(self):
        profile_name = self.legacy_profile_var.get()
        if profile_name not in LEGACY_PROFILES:
            raise ValueError("Выберите профиль старого устройства.")
        device_type, cpu_name, language, current_version = LEGACY_PROFILES[profile_name]
        endpoint = "pcOld" if self.legacy_endpoint_var.get().startswith("pcOld") else "pcNew"
        query = urlencode({
            "type": device_type, "cpuName": cpu_name, "lang": language,
            "appVersion": "3.4.1.9", "currentVersion": current_version,
        })
        return LEGACY_API_BASE + endpoint + "?" + query

    def _send_legacy_request(self):
        try:
            url = self._legacy_request_url()
        except ValueError as exc:
            messagebox.showwarning("Проверьте параметры", str(exc))
            return
        curl = shutil.which("curl")
        if not curl:
            messagebox.showerror("curl не найден", "Установите curl и повторите запуск.")
            return
        self.send_btn.configure(state="disabled")
        self.status_var.set("Запрос старого API…")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", "Ожидание ответа старого API…")
        self.root.update_idletasks()
        command = [
            curl, "--silent", "--show-error", "--location",
            "--connect-timeout", "15", "--max-time", "40",
            "--header", "Accept: application/json, text/plain, */*",
            "--write-out", "\n__HTTP_STATUS__:%{http_code}", url,
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=45)
            raw, status = result.stdout, "неизвестен"
            marker = "\n__HTTP_STATUS__:"
            if marker in raw:
                raw, status = raw.rsplit(marker, 1)
                status = status.strip()
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or raw.strip()
                                   or f"curl exit code {result.returncode}")
            try:
                parsed = json.loads(raw)
                pretty = json.dumps(parsed, ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                parsed = None
                pretty = raw.strip() or "(Пустой ответ; ответ не является JSON)"
            self.last_response = parsed
            self.last_response_source = "legacy"
            self.firmware_btn.configure(state="normal" if parsed is not None else "disabled")
            self.output.delete("1.0", "end")
            self.output.insert("1.0",
                "ОТПРАВЛЕННЫЙ ЗАПРОС\nМетод: GET\n"
                f"Профиль: {self.legacy_profile_var.get()}\n"
                f"URL: {url}\n\nОТВЕТ СЕРВЕРА\n{pretty}")
            self.status_var.set(f"HTTP {status} · Ответ старого API получен")
        except Exception as exc:
            self.output.delete("1.0", "end")
            self.output.insert("1.0", f"Ошибка запроса старого API:\n{exc}")
            self.status_var.set("Запрос не выполнен")
        finally:
            self.send_btn.configure(state="normal")

    @staticmethod
    def _collect_firmware_records(value, path=""):
        records = []
        if isinstance(value, dict):
            version = value.get("version") or value.get("firmwareVersion") or value.get("firmware_version")
            url = (value.get("url") or value.get("downloadUrl") or value.get("download_url")
                   or value.get("fileUrl") or value.get("file_url"))
            if version is not None or url:
                name = (value.get("name") or value.get("title") or value.get("type")
                        or value.get("chip") or path or "Прошивка")
                info = value.get("info") or value.get("description") or value.get("remark") or ""
                records.append({
                    "name": str(name), "version": str(version or "—"),
                    "url": str(url or ""), "info": str(info),
                })
            for key, child in value.items():
                if isinstance(child, (dict, list)):
                    records.extend(FirmwareChecker._collect_firmware_records(
                        child, f"{path} / {key}" if path else str(key)))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                records.extend(FirmwareChecker._collect_firmware_records(child, path or f"Запись {index + 1}"))
        unique, seen = [], set()
        for item in records:
            identity = (item["version"], item["url"], item["name"])
            if identity not in seen:
                seen.add(identity)
                unique.append(item)
        return unique

    def show_firmware_window(self):
        if not isinstance(self.last_response, (dict, list)):
            messagebox.showinfo("Прошивки", "Сначала получите JSON-ответ API.")
            return
        records = self._collect_firmware_records(self.last_response)
        window = tk.Toplevel(self.root)
        window.title("Найденные прошивки")
        window.geometry("760x480")
        window.minsize(560, 300)
        container = ttk.Frame(window, padding=12)
        container.pack(fill="both", expand=True)
        ttk.Label(container, text=f"Найдено записей: {len(records)}",
                  font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 8))
        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        rows = ttk.Frame(canvas)
        rows.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=rows, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        if not records:
            ttk.Label(rows, text="В ответе не удалось распознать записи с версией и ссылкой.\n"
                      "Проверьте полный JSON в основном окне.").pack(anchor="w", pady=12)
        for index, item in enumerate(records):
            row = ttk.Frame(rows, padding=(4, 7))
            row.pack(fill="x", expand=True)
            ttk.Label(row, text=item["name"], width=28).grid(row=0, column=0, sticky="w")
            ttk.Label(row, text=item["version"], width=16).grid(row=0, column=1, sticky="w")
            if item["url"]:
                ttk.Button(row, text="Скачать",
                           command=lambda u=item["url"], v=item["version"]: self._download_firmware(u, v)
                           ).grid(row=0, column=2, padx=8)
            else:
                ttk.Label(row, text="Ссылка отсутствует", foreground="#888").grid(row=0, column=2, padx=8)
            if item["info"]:
                ttk.Label(row, text=item["info"], wraplength=650,
                          foreground="#777").grid(row=1, column=0, columnspan=3, sticky="w", pady=(3, 0))
            ttk.Separator(rows, orient="horizontal").pack(fill="x")

    def _download_firmware(self, url, version):
        from tkinter import filedialog
        from urllib.parse import urlparse, unquote
        import os
        if not url.lower().startswith(("https://", "http://")):
            messagebox.showerror("Некорректная ссылка", "Ссылка на прошивку не является HTTP(S)-адресом.")
            return
        filename = unquote(os.path.basename(urlparse(url).path)) or f"firmware_{version}.bin"
        destination = filedialog.asksaveasfilename(
            parent=self.root, title="Сохранить прошивку", initialfile=filename)
        if not destination:
            return
        curl = shutil.which("curl")
        if not curl:
            messagebox.showerror("curl не найден", "Установите curl и повторите запуск.")
            return
        try:
            result = subprocess.run(
                [curl, "--fail", "--location", "--show-error", "--silent",
                 "--connect-timeout", "20", "--max-time", "600",
                 "--output", destination, url],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=610)
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or f"curl exit code {result.returncode}")
            messagebox.showinfo("Загрузка завершена", f"Прошивка {version} сохранена:\n{destination}")
        except Exception as exc:
            messagebox.showerror("Ошибка загрузки", str(exc))

    def send_request(self):
        self.last_response = None
        self.firmware_btn.configure(state="disabled")
        if self.mode_var.get().startswith("Старый API"):
            self._send_legacy_request()
            return
        try:
            url, data = self._payload()
        except ValueError as e:
            messagebox.showwarning("Проверьте параметры", str(e))
            return
        curl = shutil.which("curl")
        if not curl:
            messagebox.showerror("curl не найден", "Установите curl и повторите запуск.")
            return

        self.send_btn.configure(state="disabled")
        self.status_var.set("Отправка запроса…")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", "Ожидание ответа сервера…")
        self.root.update_idletasks()

        if self.format_var.get() == "JSON":
            body = json.dumps(data, ensure_ascii=False)
            content_type = "application/json"
        else:
            body = urlencode(data)
            content_type = "application/x-www-form-urlencoded"

        # curl verifies the certificate by default. No -k/--insecure is used.
        command = [
            curl, "--silent", "--show-error", "--location",
            "--connect-timeout", "15", "--max-time", "40",
            "--request", "POST",
            "--header", f"Content-Type: {content_type}",
            "--header", "Accept: application/json, text/plain, */*",
            *[arg for header in self._api_extra_headers(url, data)
              for arg in ("--header", header)],
            "--data-binary", body,
            "--write-out", "\n__HTTP_STATUS__:%{http_code}",
            url,
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=45)
            revocation_fallback = False

            # On Windows, Schannel may be unable to reach the certificate
            # revocation (CRL/OCSP) server. Retry only for that specific error.
            # --ssl-no-revoke skips revocation-status lookup, but still verifies
            # the certificate chain and hostname (unlike -k/--insecure).
            error_text = (result.stderr or "") + "\n" + (result.stdout or "")
            if result.returncode != 0 and (
                "CRYPT_E_REVOCATION_OFFLINE" in error_text
                or "0x80092013" in error_text.upper()
            ):
                retry_command = [curl, "--ssl-no-revoke", *command[1:]]
                result = subprocess.run(
                    retry_command, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=45
                )
                revocation_fallback = result.returncode == 0

            raw = result.stdout
            status = "неизвестен"
            marker = "\n__HTTP_STATUS__:"
            if marker in raw:
                raw, status = raw.rsplit(marker, 1)
                status = status.strip()
            if result.returncode != 0:
                detail = result.stderr.strip() or raw.strip() or f"curl exit code {result.returncode}"
                raise RuntimeError(detail)

            try:
                parsed = json.loads(raw)
                self.last_response = parsed
                self.last_response_source = "modern"
                self.firmware_btn.configure(state="normal" if isinstance(parsed, (dict, list)) else "disabled")
                pretty = json.dumps(parsed, ensure_ascii=False, indent=2)
                summary = self._firmware_summary(parsed)
                if summary:
                    pretty = summary + "\n\n" + pretty
            except json.JSONDecodeError:
                pretty = raw.strip() or "(Пустой ответ)"

            request_debug = (
                "ОТПРАВЛЕННЫЙ ЗАПРОС\n"
                f"URL: {url}\n"
                f"Content-Type: {content_type}\n"
                + ("Дополнительные заголовки:\n" + "\n".join(self._api_extra_headers(url, data)) + "\n"
                   if self._api_extra_headers(url, data) else "")
                + "Тело запроса:\n"
                + (json.dumps(data, ensure_ascii=False, indent=2)
                   if self.format_var.get() == "JSON" else body)
                + "\n\n" + "=" * 60 + "\n\n"
            )
            self.output.delete("1.0", "end")
            self.output.insert("1.0", request_debug + "ОТВЕТ СЕРВЕРА\\n" + pretty)
            if revocation_fallback:
                self.status_var.set(
                    f"HTTP {status} · Ответ получен (проверка отзыва сертификата недоступна)"
                )
            else:
                self.status_var.set(f"HTTP {status} · Ответ получен")
        except Exception as e:
            self.output.delete("1.0", "end")
            self.output.insert("1.0", f"Ошибка запроса:\n{e}")
            self.status_var.set("Запрос не выполнен")
        finally:
            self.send_btn.configure(state="normal")

    def auto_probe(self):
        """Перебор вариантов запроса только для тестового API."""
        url = self.url_var.get().strip()
        if url != TEST_API_URL:
            messagebox.showwarning("Автоперебор ограничен тестовым API",
                "Автоперебор разрешён только для точного адреса testapi.flydigi.com.")
            return
        try:
            _, original = self._payload()
            device_id = original["device_id"]
            if not device_id.isdigit():
                raise ValueError("device_id должен содержать только цифры.")
        except ValueError as e:
            messagebox.showwarning("Проверьте параметры", str(e))
            return
        app_key_options = ("app_version", "appversion") if "app_version" in original else ("без версии",)
        total = len(app_key_options) * 2 * 2 * 2 * 2
        if not messagebox.askyesno("Подтвердите автоперебор",
                f"Будет отправлено до {total} POST-запросов на тестовый API. Продолжить?"):
            return
        curl = shutil.which("curl")
        if not curl:
            messagebox.showerror("curl не найден", "Установите curl и повторите запуск.")
            return

        self.send_btn.configure(state="disabled")
        self.probe_btn.configure(state="disabled")
        self.output.delete("1.0", "end")
        reports, successes = [], []
        variants = itertools.product(
            app_key_options, ("number", "string"),
            ("original", "lower"), ("omit_dongle", "keep_dongle"),
            ("JSON", "Form URL Encoded"))
        try:
            for index, (app_key, id_type, code_case, dongle_mode, encoding) in enumerate(variants, 1):
                data = dict(original)
                app_value = data.pop("app_version", None)
                if app_key != "без версии":
                    data[app_key] = app_value
                data["device_id"] = int(device_id) if id_type == "number" else device_id
                if code_case == "lower":
                    data["device_code"] = data["device_code"].lower()
                if dongle_mode == "omit_dongle":
                    data.pop("dongle_chip", None)
                if encoding == "JSON":
                    body, content_type = json.dumps(data, ensure_ascii=False), "application/json"
                else:
                    body = urlencode({k: str(v) for k, v in data.items()})
                    content_type = "application/x-www-form-urlencoded"

                self.status_var.set(f"Автоперебор: вариант {index}/{total}…")
                self.output.delete("1.0", "end")
                self.output.insert("1.0", "\n".join(reports[-10:]) or "Отправка вариантов…")
                self.root.update_idletasks()
                command = [
                    curl, "--silent", "--show-error", "--location",
                    "--connect-timeout", "6", "--max-time", "12",
                    "--request", "POST", "--header", f"Content-Type: {content_type}",
                    "--header", "Accept: application/json, text/plain, */*",
                    *[arg for header in self._api_extra_headers(url, data)
                      for arg in ("--header", header)],
                    "--data-binary", body, "--write-out", "\n__HTTP_STATUS__:%{http_code}", url]
                result = subprocess.run(command, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=15)
                error_text = (result.stderr or "") + "\n" + (result.stdout or "")
                if result.returncode != 0 and (
                    "CRYPT_E_REVOCATION_OFFLINE" in error_text
                    or "0x80092013" in error_text.upper()
                ):
                    retry_command = [curl, "--ssl-no-revoke", *command[1:]]
                    result = subprocess.run(retry_command, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=15)
                raw, http_status = result.stdout, "?"
                marker = "\n__HTTP_STATUS__:"
                if marker in raw:
                    raw, http_status = raw.rsplit(marker, 1)
                    http_status = http_status.strip()
                try:
                    parsed = json.loads(raw)
                except (json.JSONDecodeError, TypeError):
                    parsed = None
                ok = (result.returncode == 0 and isinstance(parsed, dict)
                    and parsed.get("code") == 0 and isinstance(parsed.get("data"), dict))
                if isinstance(parsed, dict):
                    detail = str(parsed.get("message", ""))
                else:
                    detail = (result.stderr or raw).strip().replace("\n", " ")[:160]
                label = (f"#{index:02d} {encoding}; {app_key}; device_id={id_type}; "
                    f"device_code={code_case}; dongle={dongle_mode}")
                report = f"{'УСПЕХ' if ok else 'ошибка'} | HTTP {http_status} | {label}"
                if detail and not ok:
                    report += f" | {detail[:160]}"
                reports.append(report)
                if ok:
                    successes.append((label, parsed))
                self.output.delete("1.0", "end")
                self.output.insert("1.0", "\n".join(reports))
                self.output.see("end")
                self.root.update_idletasks()

            self.output.insert("end", "\n\n" + "=" * 65 + "\n")
            if successes:
                self.output.insert("end", f"УСПЕШНЫХ ВАРИАНТОВ: {len(successes)}\n")
                for label, parsed in successes:
                    self.output.insert("end", f"\n{label}\n")
                    self.output.insert("end", (self._firmware_summary(parsed)
                        or json.dumps(parsed, ensure_ascii=False, indent=2)) + "\n")
                self.status_var.set(f"Автоперебор завершён · успехов: {len(successes)}")
            else:
                self.output.insert("end", "Успешных вариантов не найдено. Все ответы перечислены выше.\n")
                self.status_var.set("Автоперебор завершён · успехов нет")
        except Exception as e:
            self.output.insert("end", f"\n\nОШИБКА АВТОПЕРЕБОРА: {e}\n")
            self.status_var.set("Автоперебор прерван")
        finally:
            self.send_btn.configure(state="normal")
            self.probe_btn.configure(state="normal")

    @staticmethod
    def _firmware_summary(data):
        if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
            return ""
        payload = data["data"]
        chips = payload.get("chip_list")
        if not isinstance(chips, dict):
            return ""
        lines = [
            f"Результат: {data.get('message', 'ответ получен')} "
            f"(code={data.get('code', '—')})",
            f"Устройство: {payload.get('device_code', '—')}",
            "",
            "НАЙДЕННЫЕ ПРОШИВКИ",
        ]
        for key in ("main_chip", "dongle_chip", "screen_chip", "si_chip", "rf_chip"):
            item = chips.get(key)
            if not isinstance(item, dict):
                continue
            lines.append(f"\n{key}: {item.get('version', '—')}")
            lines.append(f"  Ссылка: {item.get('url', '—')}")
            if item.get("min_app_version"):
                lines.append(f"  Минимальная версия приложения: {item['min_app_version']}")
            if item.get("info"):
                lines.append(f"  Примечание: {item['info']}")
        return "\n".join(lines)

    def clear_output(self):
        self.output.delete("1.0", "end")
        self.status_var.set("Готово к отправке")

    def copy_output(self):
        value = self.output.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.status_var.set("Ответ скопирован")

if __name__ == "__main__":
    root = tk.Tk()
    FirmwareChecker(root)
    root.mainloop()
