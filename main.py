"""Xiaomi account bootloader eligibility status viewer.

This Android app performs a single read-only status lookup when the user taps
Check status. It does not submit unlock applications or automate requests.
"""

import json
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

API_URL = "https://sgp-api.buy.mi.com/bbs/api/global/user/bl-switch/state"

BG = (0.055, 0.071, 0.10, 1)
CARD = (0.095, 0.12, 0.16, 1)
ACCENT = (0.30, 0.72, 0.98, 1)
TEXT = (0.92, 0.95, 0.98, 1)
MUTED = (0.62, 0.68, 0.76, 1)
GREEN = (0.30, 0.82, 0.57, 1)
RED = (0.98, 0.39, 0.39, 1)


class XiaomiStatusApp(App):
    def build(self):
        self.title = "Xiaomi Status"
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"

        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(86), spacing=dp(4))
        header.add_widget(Label(text="XIAOMI STATUS", color=TEXT, bold=True,
                                font_size="25sp", halign="left", size_hint_y=None, height=dp(42)))
        header.add_widget(Label(text="Account eligibility checker", color=MUTED,
                                font_size="14sp", halign="left", size_hint_y=None, height=dp(25)))
        root.add_widget(header)

        time_card = self.card_box(height=dp(86))
        time_card.add_widget(self.caption("BEIJING TIME (UTC+8)"))
        self.time_label = Label(text="--:--:--", color=TEXT, font_size="25sp", bold=True,
                                size_hint_y=None, height=dp(42), halign="left")
        time_card.add_widget(self.time_label)
        root.add_widget(time_card)
        Clock.schedule_interval(self.update_clock, 1)
        self.update_clock(0)

        token_card = self.card_box(height=dp(132))
        token_card.add_widget(self.caption("MI ACCOUNT SERVICE TOKEN"))
        self.token_input = TextInput(
            hint_text="Paste service token here", password=True, multiline=False,
            size_hint_y=None, height=dp(48), padding=[dp(12), dp(12)],
            background_color=(0.14, 0.17, 0.22, 1), foreground_color=TEXT,
            hint_text_color=MUTED, cursor_color=ACCENT
        )
        token_card.add_widget(self.token_input)
        self.show_button = Button(text="Show token", size_hint_y=None, height=dp(34),
                                  background_normal="", background_color=(0.17, 0.21, 0.28, 1),
                                  color=TEXT, font_size="12sp")
        self.show_button.bind(on_release=self.toggle_token)
        token_card.add_widget(self.show_button)
        root.add_widget(token_card)

        self.status_card = self.card_box(height=dp(148))
        self.status_card.add_widget(self.caption("ACCOUNT STATUS"))
        self.status_label = Label(text="Not checked yet", color=MUTED, font_size="18sp",
                                  bold=True, halign="left", valign="middle")
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.status_card.add_widget(self.status_label)
        self.detail_label = Label(text="Your token stays in memory and is not saved by this app.",
                                  color=MUTED, font_size="12sp", halign="left", valign="top")
        self.detail_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.status_card.add_widget(self.detail_label)
        root.add_widget(self.status_card)

        self.check_button = Button(text="CHECK STATUS", size_hint_y=None, height=dp(54),
                                   background_normal="", background_color=ACCENT,
                                   color=(0.03, 0.07, 0.11, 1), bold=True, font_size="16sp")
        self.check_button.bind(on_release=self.start_check)
        root.add_widget(self.check_button)

        footer = Label(text="Read-only status check • No unlock request is submitted",
                       color=MUTED, font_size="11sp", size_hint_y=None, height=dp(28))
        root.add_widget(Widget())
        root.add_widget(footer)
        return root

    def card_box(self, height):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8),
                        size_hint_y=None, height=height)
        # Kivy's simple background canvas keeps the UI self-contained.
        from kivy.graphics import Color, RoundedRectangle
        with box.canvas.before:
            Color(*CARD)
            box._bg = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(14)])
        box.bind(pos=lambda inst, val: setattr(inst._bg, "pos", val),
                 size=lambda inst, val: setattr(inst._bg, "size", val))
        return box

    def caption(self, text):
        return Label(text=text, color=MUTED, font_size="11sp", bold=True,
                     halign="left", size_hint_y=None, height=dp(20))

    def update_clock(self, _dt):
        now = datetime.now(ZoneInfo("Asia/Shanghai"))
        self.time_label.text = now.strftime("%Y-%m-%d   %H:%M:%S")

    def toggle_token(self, *_):
        self.token_input.password = not self.token_input.password
        self.show_button.text = "Hide token" if not self.token_input.password else "Show token"

    def start_check(self, *_):
        token = self.token_input.text.strip()
        if not token:
            self.set_result("TOKEN REQUIRED", "Paste your Xiaomi service token first.", RED)
            return
        self.check_button.disabled = True
        self.check_button.text = "CHECKING..."
        self.set_result("CHECKING", "Contacting Xiaomi account status service…", ACCENT)
        threading.Thread(target=self.check_status, args=(token,), daemon=True).start()

    def check_status(self, token):
        try:
            headers = {
                "Cookie": f"new_bbs_serviceToken={token};versionCode=500411;versionName=5.4.11;",
                "Accept": "application/json",
                "User-Agent": "XiaomiStatusViewer/1.0"
            }
            response = requests.get(API_URL, headers=headers, timeout=(8, 15))
            response.raise_for_status()
            payload = response.json()
            data = payload.get("data") or {}
            is_pass = data.get("is_pass")
            button_state = data.get("button_state")
            deadline = data.get("deadline_format") or "Not provided"
            if is_pass == 4 and button_state == 1:
                title = "ELIGIBLE TO APPLY"
                message = f"Xiaomi reports that an application can be submitted.\nDeadline: {deadline}"
                color = GREEN
            else:
                title = "NOT CURRENTLY ELIGIBLE"
                message = f"Status code: {is_pass}  •  Button state: {button_state}\nDeadline: {deadline}"
                color = RED
            Clock.schedule_once(lambda _dt: self.finish_check(title, message, color), 0)
        except requests.exceptions.Timeout:
            Clock.schedule_once(lambda _dt: self.finish_check("REQUEST TIMED OUT", "Please check your connection and try again.", RED), 0)
        except requests.exceptions.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "unknown"
            Clock.schedule_once(lambda _dt: self.finish_check("SERVICE ERROR", f"HTTP {code}. Verify the token and try again.", RED), 0)
        except (ValueError, json.JSONDecodeError):
            Clock.schedule_once(lambda _dt: self.finish_check("INVALID RESPONSE", "The service returned data the app could not read.", RED), 0)
        except Exception as exc:
            safe_message = str(exc)[:140]
            Clock.schedule_once(lambda _dt: self.finish_check("CONNECTION ERROR", safe_message, RED), 0)

    def set_result(self, title, message, color):
        self.status_label.text = title
        self.status_label.color = color
        self.detail_label.text = message

    def finish_check(self, title, message, color):
        self.set_result(title, message, color)
        self.check_button.disabled = False
        self.check_button.text = "CHECK STATUS"


if __name__ == "__main__":
    XiaomiStatusApp().run()
