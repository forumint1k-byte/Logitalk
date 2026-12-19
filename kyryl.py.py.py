import base64
import io
import os
import threading
from socket import socket, AF_INET, SOCK_STREAM
from customtkinter import *
from tkinter import filedialog
from PIL import Image, ImageDraw

HOST = ("7.tcp.eu.ngrok.io")
PORT = 28498
MARGIN = 10
HEADER_HEIGHT = 45
SIDE_WIDTH = 180

def center_win(win, w, h):
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")

def make_circle_img(pil_img, size):
    img = pil_img.convert("RGBA").resize((size, size))
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    res = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    res.paste(img, (0, 0), mask)
    return CTkImage(light_image=res, dark_image=res, size=(size, size))

class RegWindow(CTkToplevel):
    def __init__(self, main_win):
        super().__init__(main_win)
        self.main_win = main_win
        center_win(self, 340, 230)
        self.title("LogiTalk")
        self.resizable(False, False)

        self.label1 = CTkLabel(self, text="LogiTalk", font=("Arial", 22, "bold"), text_color="#5865F2")
        self.label1.pack(pady=(20, 5))

        self.label2 = CTkLabel(self, text="Enter your name:", font=("Arial", 13))
        self.label2.pack(pady=5)

        self.entry = CTkEntry(self, width=210, height=35)
        self.entry.insert(0, self.main_win.username)
        self.entry.pack(pady=5)
        self.entry.bind("<Return>", self.on_enter)

        self.err_label = CTkLabel(self, text="", text_color="gray", font=("Arial", 10))
        self.err_label.pack()

        self.btn = CTkButton(self, text="Join Chat", width=160, height=35, fg_color="#5865F2", hover_color="#4752C4",
                             command=self.go_chat)
        self.btn.pack(pady=8)

        self.protocol("WM_DELETE_WINDOW", self.exit_all)

    def on_enter(self, event):
        self.go_chat()

    def go_chat(self):
        name = self.entry.get().strip()
        if name == "" or "@" in name:
            self.err_label.configure(text="Enter a name without @")
            return
        self.main_win.start_chat(name)
        self.destroy()

    def exit_all(self):
        self.main_win.destroy()

class SettingsWindow(CTkToplevel):
    def __init__(self, main_win):
        super().__init__(main_win)
        self.main_win = main_win
        center_win(self, 320, 310)
        self.title("Settings")
        self.resizable(False, False)
        self.main_win.withdraw()

        self.label1 = CTkLabel(self, text="Your name:", font=("Arial", 14, "bold"))
        self.label1.pack(pady=(15, 5))

        self.entry = CTkEntry(self, width=200, height=35)
        self.entry.insert(0, self.main_win.username)
        self.entry.pack(pady=5)

        self.av_btn = CTkButton(self, text="🖼 Change Avatar", fg_color=("#E5E7EB", "#2B2D31"),
                                text_color=("#111827", "#FFFFFF"), hover_color="#5865F2",
                                command=self.pick_avatar)
        self.av_btn.pack(pady=(10, 5))

        self.label2 = CTkLabel(self, text="Theme:", font=("Arial", 14, "bold"))
        self.label2.pack(pady=(8, 5))

        self.menu = CTkOptionMenu(self, values=["Dark", "Light"], fg_color="#5865F2", button_color="#4752C4",
                                  command=self.save_theme)
        self.menu.set(self.main_win.theme)
        self.menu.pack(pady=5)

        self.label3 = CTkLabel(self, text="Saved automatically", text_color="gray", font=("Arial", 10))
        self.label3.pack(pady=6)

        self.btn = CTkButton(self, text="Back to Chat", fg_color="#5865F2", hover_color="#4752C4",
                             command=self.back_chat)
        self.btn.pack(pady=5)

        self.protocol("WM_DELETE_WINDOW", self.back_chat)

    def pick_avatar(self):
        self.main_win.choose_avatar()

    def save_theme(self, val):
        self.main_win.change_theme(val)
        self.main_win.save_settings()

    def back_chat(self):
        name = self.entry.get().strip()
        if name != "" and "@" not in name and name != self.main_win.username:
            self.main_win.change_username(name)
        self.main_win.deiconify()
        self.destroy()

class MainWindow(CTk):
    def __init__(self):
        super().__init__()
        center_win(self, 860, 500)
        self.title("LogiTalk")

        self.username = "Artem"
        self.theme = "Dark"
        self.status = "Online"
        self.avatar_b64 = ""
        self.avatars = {}
        self.my_big_avatar = None

        self.load_settings()
        self.change_theme(self.theme)

        self.set_win = None
        self.sock = None
        self.users = {}

        self.frame = CTkFrame(self, height=HEADER_HEIGHT, corner_radius=0, fg_color=("#FFFFFF", "#23252A"))
        self.frame.pack_propagate(False)
        self.frame.place(x=0, y=0, relwidth=1)

        self.conn_label = CTkLabel(self.frame, text="🔴 Offline", font=("Arial", 12, "bold"), text_color="#EF4444")
        self.conn_label.place(x=15, rely=0.5, anchor="w")

        self.label = CTkLabel(self.frame, text="LogiTalk", font=("Arial", 18, "bold"), text_color="#5865F2")
        self.label.place(relx=0.5, rely=0.5, anchor="center")

        self.btn = CTkButton(self.frame, text="⚙", width=34, height=34, font=("Arial", 18), fg_color="#5865F2",
                             hover_color="#4752C4", command=self.open_settings)
        self.btn.place(relx=1.0, rely=0.5, x=-10, anchor="e")

        self.chat_field = CTkScrollableFrame(self, fg_color=("#E5E7EB", "#1E1F24"))
        self.chat_field.place(x=MARGIN, y=HEADER_HEIGHT + 5)

        self.side_frame = CTkFrame(self, width=SIDE_WIDTH, fg_color=("#FFFFFF", "#23252A"), corner_radius=12)
        self.side_frame.pack_propagate(False)

        self.avatar_frame = CTkFrame(self.side_frame, width=48, height=48, corner_radius=24, fg_color="#5865F2")
        self.avatar_frame.pack_propagate(False)
        self.avatar_frame.pack(pady=(15, 5))

        self.avatar_label = CTkLabel(self.avatar_frame, text="A", font=("Arial", 20, "bold"), text_color="white")
        self.avatar_label.place(relx=0.5, rely=0.5, anchor="center")

        self.name_label = CTkLabel(self.side_frame, text=self.username, font=("Arial", 14, "bold"))
        self.name_label.pack()

        self.status_menu = CTkOptionMenu(
            self.side_frame,
            values=["Online", "Do Not Disturb", "Away", "Invisible"],
            width=145,
            height=26,
            font=("Arial", 11, "bold"),
            fg_color="#22C55E",
            button_color="#16A34A",
            button_hover_color="#15803D",
            command=self.change_status
        )
        self.status_menu.set(self.status)
        self.status_menu.pack(pady=(4, 10))
        self.change_status(self.status)

        self.users_title = CTkLabel(self.side_frame, text="Participants:", font=("Arial", 12, "bold"),
                                    text_color="gray")
        self.users_title.pack(pady=(5, 2))

        self.clear_btn = CTkButton(self.side_frame, text="🧹 Clear Chat", height=42, fg_color=("#E5E7EB", "#2B2D31"),
                                   text_color=("#111827", "#FFFFFF"), hover_color="#EF4444", command=self.clear_chat)
        self.clear_btn.pack(side="bottom", fill="x", padx=10, pady=10)

        self.users_box = CTkScrollableFrame(self.side_frame, fg_color="transparent")
        self.users_box.pack(fill="both", expand=True, padx=5, pady=5)

        self.entry = CTkEntry(self, placeholder_text="Type a message...", height=40)
        self.entry.bind("<Return>", self.on_send_enter)

        self.send_btn = CTkButton(self, text="➜", width=50, height=40, fg_color="#5865F2", hover_color="#4752C4",
                                  command=self.send_message)
        self.open_img_btn = CTkButton(self, text="🖼", width=50, height=40, fg_color=("#FFFFFF", "#2B2D31"),
                                      text_color=("#111827", "#FFFFFF"), hover_color="#5865F2", command=self.open_image)

        self.last_w = 0
        self.last_h = 0
        self.bind("<Configure>", self.adaptive_ui)
        self.adaptive_ui()
        self.withdraw()
        self.reg_win = RegWindow(self)
    def on_send_enter(self, event):
        self.send_message()

    def choose_avatar(self):
        file_name = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.gif")])
        if not file_name:
            return
        try:
            pil_img = Image.open(file_name)
            small_pil = pil_img.convert("RGB").resize((64, 64))
            buf = io.BytesIO()
            small_pil.save(buf, format="PNG")
            self.avatar_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            self.apply_avatar_data(self.username, self.avatar_b64)
            self.save_settings()
            self.send_avatar()
        except Exception as e:
            self.add_message(f"Avatar error: {e}", "system")

    def apply_avatar_data(self, user, b64_str):
        if not b64_str:
            return
        try:
            raw = base64.b64decode(b64_str)
            pil_img = Image.open(io.BytesIO(raw))
            self.avatars[user] = make_circle_img(pil_img, 32)
            if user == self.username:
                self.my_big_avatar = make_circle_img(pil_img, 48)
                self.avatar_frame.configure(fg_color="transparent")
                self.avatar_label.configure(text="", image=self.my_big_avatar)
        except Exception:
            pass

    def send_avatar(self):
        if self.sock is not None and self.avatar_b64 != "":
            try:
                data = f"AVATAR@{self.username}@{self.avatar_b64}\n"
                self.sock.sendall(data.encode("utf-8"))
            except Exception:
                pass

    def change_status(self, val):
        if val == "Online":
            self.status = val
            self.status_menu.configure(fg_color="#22C55E", button_color="#16A34A", button_hover_color="#15803D")
            self.conn_label.configure(text="🟢 Online", text_color="#22C55E")
        elif val == "Do Not Disturb":
            self.status = val
            self.status_menu.configure(fg_color="#EF4444", button_color="#DC2626", button_hover_color="#B91C1C")
            self.conn_label.configure(text="⛔ Do Not Disturb", text_color="#EF4444")
        elif val == "Away":
            self.status = val
            self.status_menu.configure(fg_color="#EAB308", button_color="#CA8A04", button_hover_color="#A16207")
            self.conn_label.configure(text="🌙 Away", text_color="#EAB308")
        elif val == "Invisible":
            self.status = val
            self.status_menu.configure(fg_color="#6B7280", button_color="#4B5563", button_hover_color="#374151")
            self.conn_label.configure(text="👻 Invisible", text_color="#9CA3AF")
        else:
            self.status = "Online"
            self.status_menu.set("Online")
            self.status_menu.configure(fg_color="#22C55E", button_color="#16A34A", button_hover_color="#15803D")
            self.conn_label.configure(text="🟢 Online", text_color="#22C55E")
        self.save_settings()

    def start_chat(self, name):
        self.username = name
        self.save_settings()
        self.update_profile()
        self.add_user(self.username)
        self.deiconify()

        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect((HOST, PORT))
            self.conn_label.configure(text="🟢 Online", text_color="#22C55E")
            hello = f"TEXT@{self.username}@[SYSTEM] {self.username} has connected to chat!\n"
            self.sock.send(hello.encode("utf-8"))
            self.send_avatar()
            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Connection failed: {e}", "system")

    def change_username(self, new_name):
        old_name = self.username
        self.username = new_name
        if old_name in self.avatars:
            self.avatars[new_name] = self.avatars[old_name]
            del self.avatars[old_name]
        self.save_settings()
        self.update_profile()

        if old_name in self.users:
            lbl = self.users[old_name]
            del self.users[old_name]
            lbl.configure(text=f"● {new_name}")
            self.users[new_name] = lbl
        else:
            self.add_user(new_name)

        if self.sock is not None:
            try:
                msg = f"TEXT@{new_name}@[SYSTEM] {old_name} changed name to {new_name}\n"
                self.sock.sendall(msg.encode("utf-8"))
                self.send_avatar()
            except Exception:
                pass

    def update_profile(self):
        self.name_label.configure(text=self.username)
        if self.avatar_b64 != "":
            self.apply_avatar_data(self.username, self.avatar_b64)
        elif len(self.username) > 0:
            self.avatar_label.configure(text=self.username[0].upper())

    def add_user(self, name):
        if name not in self.users:
            lbl = CTkLabel(self.users_box, text=f"● {name}", font=("Arial", 12), anchor="w")
            lbl.pack(fill="x", padx=5, pady=2)
            self.users[name] = lbl

    def clear_chat(self):
        for w in self.chat_field.winfo_children():
            w.destroy()

    def load_settings(self):
        if os.path.exists("settings.txt"):
            f = open("settings.txt", "r", encoding="utf-8")
            lines = f.read().splitlines()
            f.close()
            if len(lines) >= 2:
                self.username = lines[0]
                if lines[1] == "Dark" or lines[1] == "Темна":
                    self.theme = "Dark"
                else:
                    self.theme = "Light"
            if len(lines) >= 3:
                self.status = lines[2]
            if len(lines) >= 4:
                self.avatar_b64 = lines[3]

    def save_settings(self):
        f = open("settings.txt", "w", encoding="utf-8")
        f.write(self.username + "\n" + self.theme + "\n" + self.status + "\n" + self.avatar_b64)
        f.close()

    def open_settings(self):
        if self.set_win is None or not self.set_win.winfo_exists():
            self.set_win = SettingsWindow(self)
        else:
            self.set_win.focus()

    def change_theme(self, val):
        self.theme = val
        if val == "Dark":
            set_appearance_mode("dark")
        else:
            set_appearance_mode("light")

    def adaptive_ui(self, event=None):
        w = self.winfo_width()
        h = self.winfo_height()
        if w == self.last_w and h == self.last_h:
            return
        self.last_w = w
        self.last_h = h

        chat_w = w - SIDE_WIDTH - MARGIN * 3 - 15
        chat_h = h - HEADER_HEIGHT - 40 - MARGIN * 3
        self.chat_field.configure(width=max(chat_w, 10), height=max(chat_h, 10))

        self.side_frame.place(x=w - SIDE_WIDTH - MARGIN, y=HEADER_HEIGHT + 5)
        self.side_frame.configure(height=max(h - HEADER_HEIGHT - MARGIN - 5, 10))

        by = h - 40 - MARGIN
        right_edge = w - SIDE_WIDTH - MARGIN * 2
        self.send_btn.place(x=right_edge - 50, y=by)
        self.open_img_btn.place(x=right_edge - 105, y=by)
        self.entry.place(x=MARGIN, y=by)
        self.entry.configure(width=max(right_edge - 115 - MARGIN, 50))

    def add_message(self, message, msg_type="other", img=None, author=""):
        wrap = self.winfo_width() - SIDE_WIDTH - 140

        if msg_type == "system":
            label = CTkLabel(self.chat_field, text=message, wraplength=wrap, text_color="gray", font=("Arial", 10))
            label.pack(pady=3, anchor="center")
            return

        if msg_type == "mine":
            frame = CTkFrame(self.chat_field, fg_color="#5865F2", corner_radius=12)
            frame.pack(pady=5, padx=8, anchor="e")

            if not img:
                label = CTkLabel(frame, text=message, wraplength=wrap, text_color="white", justify="left")
                label.pack(padx=10, pady=5)
            else:
                label = CTkLabel(frame, text=message, wraplength=wrap, text_color="white", image=img, compound="top",
                                 justify="left")
                label.pack(padx=10, pady=5)
            return

        row = CTkFrame(self.chat_field, fg_color="transparent")
        row.pack(pady=5, padx=8, anchor="w")

        av = CTkFrame(row, width=32, height=32, corner_radius=16, fg_color="#5865F2")
        av.pack_propagate(False)
        av.pack(side="left", padx=(0, 8), anchor="s")

        if author in self.avatars:
            av.configure(fg_color="transparent")
            av_lbl = CTkLabel(av, text="", image=self.avatars[author])
            av_lbl.place(relx=0.5, rely=0.5, anchor="center")
        else:
            letter = "?"
            if len(author) > 0:
                letter = author[0].upper()
            av_lbl = CTkLabel(av, text=letter, font=("Arial", 13, "bold"), text_color="white")
            av_lbl.place(relx=0.5, rely=0.5, anchor="center")

        frame = CTkFrame(row, fg_color=("#FFFFFF", "#2B2D31"), corner_radius=12)
        frame.pack(side="left")

        if author != "":
            name_lbl = CTkLabel(frame, text=author, font=("Arial", 11, "bold"), text_color="#818CF8", anchor="w")
            name_lbl.pack(padx=10, pady=(4, 0), anchor="w")
            top_pad = 1
        else:
            top_pad = 5

        if not img:
            label = CTkLabel(frame, text=message, wraplength=wrap, text_color=("#111827", "#FFFFFF"), justify="left")
            label.pack(padx=10, pady=(top_pad, 5), anchor="w")
        else:
            label = CTkLabel(frame, text=message, wraplength=wrap, text_color=("#111827", "#FFFFFF"), image=img,
                             compound="top", justify="left")
            label.pack(padx=10, pady=(top_pad, 5), anchor="w")

    def send_message(self):
        message = self.entry.get().strip()
        if message != "":
            data = f"TEXT@{self.username}@{message}\n"
            try:
                self.sock.sendall(data.encode("utf-8"))
                self.add_message(message, "mine")
                self.entry.delete(0, "end")
            except Exception:
                self.add_message("Message not sent: no connection", "system")

    def recv_message(self):
        buffer = b""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    text = line.decode('utf-8', errors='replace').strip()
                    self.after(0, self.handle_line, text)
            except OSError:
                break
        self.sock.close()
        self.after(0, self.conn_label.configure, {"text": "🔴 Offline", "text_color": "#EF4444"})
        self.after(0, self.add_message, "Lost connection to server", "system")

    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 3)
        msg_type = parts[0]

        if msg_type == "TEXT":
            parts = line.split("@", 2)
            if len(parts) >= 3:
                author = parts[1]
                message = parts[2]
                self.add_user(author)
                if message.startswith("[SYSTEM]"):
                    self.add_message(f"{author}: {message}", "system")
                    if "has connected to chat" in message and author != self.username:
                        self.send_avatar()
                else:
                    self.add_message(message, "other", author=author)
        elif msg_type == "IMAGE":
            if len(parts) >= 4:
                author = parts[1]
                filename = parts[2]
                b64_img = parts[3]
                self.add_user(author)
                try:
                    img_data = base64.b64decode(b64_img)
                    pil_img = Image.open(io.BytesIO(img_data))
                    pil_img.thumbnail((300, 300))
                    ctk_img = CTkImage(pil_img, size=pil_img.size)
                    self.add_message(f"Sent a photo: {filename}", "other", ctk_img, author=author)
                except Exception as e:
                    self.add_message(f"Image error: {e}", "system")
        elif msg_type == "AVATAR":
            parts = line.split("@", 2)
            if len(parts) >= 3:
                author = parts[1]
                b64_av = parts[2]
                self.add_user(author)
                self.apply_avatar_data(author, b64_av)
        else:
            self.add_message(line, "system")


    def open_image(self):
        file_name = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.gif")])
        if not file_name:
            return
        try:
            if os.path.getsize(file_name) > 1000000:
                self.add_message("File too large (max 1 MB)", "system")
                return
            pil_img = Image.open(file_name)
            f = open(file_name, "rb")
            raw = f.read()
            f.close()
            b64_data = base64.b64encode(raw).decode()
            short_name = os.path.basename(file_name)
            data = f"IMAGE@{self.username}@{short_name}@{b64_data}\n"
            self.sock.sendall(data.encode("utf-8"))
            pil_img.thumbnail((300, 300))
            self.add_message('', "mine", CTkImage(light_image=pil_img, size=pil_img.size))
        except Exception as e:
            self.add_message(f"Failed to send photo: {e}", "system")

win = MainWindow()
win.mainloop()
