import base64
import io
import threading
from socket import socket, AF_INET, SOCK_STREAM

from customtkinter import *
from tkinter import filedialog
from PIL import Image

HOST = 'localhost'
PORT = 8080
MARGIN = 10


class MainWindow(CTk):
    def __init__(self):
        super().__init__()
        self.geometry("400x300")
        self.title("Chat")
        self.username = "Artem"
        
        self.label = None
        self.frame = CTkFrame(self, width=0, height=self.winfo_height())
        self.configure(fg_color=self.frame.cget("fg_color"))
        self.frame.pack_propagate(False)
        self.frame.place(x=0, y=0)
        
        self.is_show_menu = False
        self.frame_width = 0
        self.menu_show_speed = 15
        
        self.label = CTkLabel(self.frame, text="YOUR NAME")
        self.label.pack(pady=30)
        
        self.entry = CTkEntry(self.frame)
        self.entry.pack()
        
        self.save_btn = CTkButton(self.frame, text="Зберегти", command=self.save_name)
        self.save_btn.pack()
        
        self.label_theme = CTkOptionMenu(self.frame, values=["Темна", "Світла"], command=self.change_theme)
        self.label_theme.pack(side="bottom", pady=20)
        
        self.btn = CTkButton(self, text="➜", command=self.toggle_show_menu, width=30)
        self.btn.place(x=0, y=0)
        
        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.place(x=0, y=0)
        
        self.message_input = CTkEntry(self, placeholder_text="Enter your message:", height=40)
        self.message_input.place(x=0, y=250)
        
        self.send_btn = CTkButton(self, text="➜", width=50, height=40)
        self.send_btn.place(x=0, y=0)
        
        self.open_img_btn = CTkButton(self, text="🖼️", width=50, height=40, command=self.open_image)
        self.open_img_btn.place(x=0, y=0)
        
        self.adaptive_ui()
        
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect((HOST, PORT))
            hello = f"TEXT@{self.username}@[SYSTEM] {self.username} has connected to chat!\n"
            self.sock.send(hello.encode("utf-8"))
            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Unable to connect to the server: {e}")
    
    def toggle_show_menu(self):
        self.btn.configure(state='disabled')
        if self.is_show_menu:
            self.is_show_menu = False
            self.menu_show_speed *= -1
            self.btn.configure(text='▶️')
            self.label.destroy()
            self.entry.destroy()
            self.save_btn.destroy()
            self.show_menu()
        else:
            self.is_show_menu = True
            self.menu_show_speed *= -1
            self.btn.configure(text='◀️')
            self.show_menu()
    
    def show_menu(self):
        self.frame_width += self.menu_show_speed
        self.frame.configure(width=self.frame_width)
        if self.frame_width > 200 and self.is_show_menu:
            self.after(10, self.show_menu)
        elif self.frame_width > 30 and not self.is_show_menu:
            self.after(10, self.show_menu)
        else:
            self.btn.configure(state="normal")
    
    def add_message(self, message, img=None):
        message_frame = CTkFrame(self.chat_field, fg_color="grey")
        message_frame.pack(pady=5, anchor="w")
        wrap_length_size = self.winfo_width() - self.frame.winfo_width() - 40
        
        if not img:
            CTkLabel(message_frame, text=message, wraplength=wrap_length_size,
                     text_color="white", justify="left").pack(padx=10, pady=5)
        else:
            CTkLabel(message_frame, text=message, wraplength=wrap_length_size,
                     text_color="white", image=img, compound="top",
                     justify="left").pack(padx=10, pady=5)
    
    def save_name(self):
        new_name = self.entry.get().strip()
        if new_name and "@" not in new_name:
            self.username = new_name
            self.add_message(f"Your new nick: {self.username}")

    
    def change_theme(self, value):
        if value == "Темна":
            set_appearance_mode("dark")
        else:
            set_appearance_mode("light")
    
    def adaptive_ui(self):
        self.frame.configure(height=self.winfo_height())
        
        self.chat_field.place(x=self.frame.winfo_width())
        chat_width = self.winfo_width() - self.frame.winfo_width() - 20
        self.chat_field.configure(width=max(chat_width, 10), height=self.winfo_height() - 40 - MARGIN * 2)
        
        self.send_btn.place(x=self.winfo_width() - 50 - MARGIN, y=self.winfo_height() - 40 - MARGIN)
        
        self.message_input.place(x=self.frame.winfo_width() - MARGIN, y=self.send_btn.winfo_y())
        self.message_input.configure(width=self.winfo_width() - self.frame.winfo_width() - 110)
        
        self.open_img_btn.place(x=self.winfo_width() - 105 - MARGIN, y=self.send_btn.winfo_y())
        
        self.after(50, self.adaptive_ui)


win = MainWindow()
win.mainloop()
