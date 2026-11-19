import customtkinter as ctk
from tkinter import messagebox
import os
import re 
import random 
import smtplib 
import time  
import threading  
from email.utils import formataddr
from email.message import EmailMessage 
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from email_config import load_smtp_credentials
from password_security import hash_password, verify_password
from database import initialize_database

class AdminApp:
    def __init__(self, db_conn=None):
        self.conn = initialize_database(db_conn)
        self.cursor = self.conn.cursor()
        
        self.system_email, self.app_password = load_smtp_credentials()
        self.generated_code = None 
        self.code_generated_time = 0  # To track OTP age
        self.base_path = os.path.dirname(os.path.abspath(__file__))

        self.root = ctk.CTk()
        ctk.set_appearance_mode("Dark") 
        self.root.title("Admin Portal - ACLC Student Counseling System")
        self.root.state('zoomed')
        self.root.minsize(1100, 700)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.show_pass_login = False
        self.show_pass_signup = False

        self.colors = {
            "primary": "#003559",      
            "button_main": "#20477D",  
            "button_hover": "#163257",
            "text_main": "#FFFFFF",
            "text_sub": "#D1D5DB",
            "form_bg": "#FFFFFF",
            "entry_border": "#D1D5DB",
            "entry_bg": "#F9F9F9",
            "entry_text": "#003559",   
            "placeholder": "#6B7280",
            "link_hover": "#20477D",
            "surface": "#F3F7FB",
            "surface_alt": "#E7EEF7",
            "card_border": "#D4E0EE",
            "heading_dark": "#0F172A",
            "body_dark": "#475569",
            "danger": "#C2415A",
            "danger_hover": "#9F2D44",
            "success": "#0F9D58",
            "warning": "#F59E0B"
        }

        self.graph_colors = ["#2563EB", "#EC4899", "#F59E0B", "#10B981", "#8B5CF6", "#64748B"]
        self.show_admin_login()

    # --- HELPERS ---
    def on_hover(self, _event, widget):
        widget.configure(text_color=self.colors["link_hover"])

    def off_hover(self, _event, widget):
        widget.configure(text_color="gray")

    def get_status_color(self, status):
        status_key = (status or "").strip().lower()
        return {
            "pending": "#F59E0B",
            "approved": "#16A34A",
            "declined": "#BE185D",
            "cancelled": "#DC3545"
        }.get(status_key, "black")

    def extract_year_number(self, year_level, section):
        source = f"{year_level or ''} {section or ''}".lower()
        match = re.search(r"[1-4]", source)
        return match.group(0) if match else None

    def on_closing(self):
        self.root.destroy()
        os._exit(0)

    def validate_inputs(self, email):
        email_pattern = r"^[a-zA-Z0-9_.+-]+@aclcbukidnon\.com$"
        if not re.match(email_pattern, email):
            return "Use your institutional email"
        return None

    def clear_screen(self):
        for w in self.root.winfo_children():
            w.destroy()

    def create_base_layout(self):
        self.root.configure(fg_color="#1a1a1a") 
        
        self.card = ctk.CTkFrame(self.root, width=1000, height=850,
                                fg_color=self.colors["form_bg"], corner_radius=20,
                                border_width=1, border_color=self.colors["entry_border"])
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        left_panel = ctk.CTkFrame(self.card, width=400, height=850,
                                  fg_color=self.colors["primary"], corner_radius=18)
        left_panel.place(x=0, y=0)

        logo_size = (120, 120)
        logo_imgs = []
        logo_paths = [
            os.path.join(self.base_path, "images.png"),
            os.path.join(self.base_path, "download.jpg")
        ]
        
        for path in logo_paths:
            if os.path.exists(path):
                img = ctk.CTkImage(light_image=Image.open(path).convert('RGBA'), size=logo_size)
                logo_imgs.append(img)
       
        if len(logo_imgs) == 2:
            logos_frame = ctk.CTkFrame(left_panel, fg_color="transparent", width=320, height=130)
            logos_frame.place(relx=0.5, rely=0.25, anchor="center")
            for i, img in enumerate(logo_imgs):
                f = ctk.CTkFrame(logos_frame, fg_color="white", corner_radius=15, width=120, height=120)
                f.place(relx=0.27 if i==0 else 0.73, rely=0.5, anchor="center")
                ctk.CTkLabel(f, image=img, text="").place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(left_panel, text="ACLC College - Bukidnon Campus\nHagkol, Valencia City, 8709 Bukidnon", 
                     font=("Helvetica", 13), text_color=self.colors["text_main"]).place(relx=0.5, rely=0.4, anchor="center")

        ctk.CTkLabel(left_panel, text="ADMIN\nSTUDENT\nCOUNSELING\nAPPOINTMENT\nSYSTEM", 
                     font=("Helvetica", 32, "bold"), 
                     text_color=self.colors["text_main"], justify="right").place(relx=0.5, rely=0.58, anchor="center")
        
        ctk.CTkLabel(left_panel, text='"In the middle of difficulty\n lies opportunity."', 
                     font=("Helvetica", 16, "italic"), text_color=self.colors["text_sub"], justify="center").place(relx=0.5, rely=0.77, anchor="center")
        
        return ctk.CTkFrame(self.card, fg_color="transparent", width=600, height=850)

    # --- AUTHENTICATION ---
    def show_admin_login(self):
        self.clear_screen()
        form = self.create_base_layout()
        form.place(x=400, y=0) 
        
        ctk.CTkLabel(form, text="Welcome Admin!", font=("Helvetica", 32, "bold"), text_color=self.colors["primary"]).place(relx=0.5, y=230, anchor="center")
        
        self.login_email = self.create_field(form, "Email", "Enter your Email", 280)
        ctk.CTkLabel(form, text="Password", font=("Helvetica", 12, "bold"), text_color=self.colors["primary"]).place(x=90, y=360)
        self.login_pass = ctk.CTkEntry(form, placeholder_text="********", show="*", width=420, height=45, fg_color=self.colors["entry_bg"],text_color="#000000")
        self.login_pass.place(x=90, y=385)
        
        self.login_eye = ctk.CTkButton(form, text="👁", width=35, height=38, fg_color=self.colors["entry_bg"], text_color="gray", command=lambda: self.toggle_password(self.login_pass, self.login_eye, "login"))
        self.login_eye.place(x=472, y=389)

        self.error_label = ctk.CTkLabel(form, text="", font=("Helvetica", 12, "bold"), text_color="#DC3545")
        self.error_label.place(relx=0.5, y=450, anchor="center")
        
        ctk.CTkButton(form, text="Login", width=300, height=50, fg_color=self.colors["button_main"], command=self.handle_login).place(relx=0.5, y=490, anchor="center")
        
        signup_link = ctk.CTkButton(form, text="Don't have an account? Sign Up", fg_color="transparent", text_color="gray", hover=False, command=self.show_admin_signup)
        signup_link.place(relx=0.5, y=550, anchor="center")
        signup_link.bind("<Enter>", lambda e: self.on_hover(e, signup_link))
        signup_link.bind("<Leave>", lambda e: self.off_hover(e, signup_link))

    def create_field(self, container, label, placeholder, y):
        ctk.CTkLabel(container, text=label, font=("Helvetica", 12, "bold"), text_color=self.colors["primary"]).place(x=90, y=y)
        entry = ctk.CTkEntry(container, placeholder_text=placeholder, width=420, height=45, 
                             fg_color=self.colors["entry_bg"], text_color=self.colors["entry_text"])
        entry.place(x=90, y=y+25)
        return entry

    def toggle_password(self, entry, button, mode):
        state = self.show_pass_login if mode == "login" else self.show_pass_signup
        if mode == "login": self.show_pass_login = not self.show_pass_login
        else: self.show_pass_signup = not self.show_pass_signup
        entry.configure(show="" if not state else "*")
        button.configure(text="🙈" if not state else "👁")

    def handle_login(self):
        e, p = self.login_email.get().strip(), self.login_pass.get()
        self.cursor.execute('SELECT * FROM users WHERE email=? AND account_type="Admin"', (e,))
        admin = self.cursor.fetchone()
        if admin and verify_password(p, admin[4]):
            self.current_admin = admin
            self.show_admin_dashboard()
        else: self.error_label.configure(text="Invalid Email or Password")

    def fetch_dashboard_metrics(self):
        metrics = {}
        metrics["total_bookings"] = self.cursor.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
        metrics["pending"] = self.cursor.execute(
            "SELECT COUNT(*) FROM bookings WHERE LOWER(COALESCE(status, 'Pending')) = 'pending'"
        ).fetchone()[0]
        metrics["approved"] = self.cursor.execute(
            "SELECT COUNT(*) FROM bookings WHERE LOWER(COALESCE(status, '')) = 'approved'"
        ).fetchone()[0]
        metrics["declined"] = self.cursor.execute(
            "SELECT COUNT(*) FROM bookings WHERE LOWER(COALESCE(status, '')) = 'declined'"
        ).fetchone()[0]
        metrics["cancelled"] = self.cursor.execute(
            "SELECT COUNT(*) FROM bookings WHERE LOWER(COALESCE(status, '')) = 'cancelled'"
        ).fetchone()[0]
        metrics["recent_bookings"] = self.cursor.execute(
            """SELECT name, reason, date, time, status
               FROM bookings
               ORDER BY id DESC
               LIMIT 5"""
        ).fetchall()
        return metrics

    def create_stat_card(self, parent, relx, title, value, accent, subtitle):
        card = ctk.CTkFrame(
            parent,
            width=165,
            height=125,
            fg_color="white",
            corner_radius=18,
            border_width=1,
            border_color=self.colors["card_border"]
        )
        card.place(relx=relx, y=18, anchor="n")
        ctk.CTkFrame(card, width=46, height=8, fg_color=accent, corner_radius=20).place(x=18, y=16)
        ctk.CTkLabel(card, text=title, font=("Helvetica", 13, "bold"), text_color=self.colors["body_dark"]).place(x=18, y=38)
        ctk.CTkLabel(card, text=str(value), font=("Helvetica", 34, "bold"), text_color=self.colors["heading_dark"]).place(x=18, y=58)
        ctk.CTkLabel(card, text=subtitle, font=("Helvetica", 11), text_color="#64748B").place(x=18, y=98)

    def create_action_card(self, parent, x, y, title, description, button_text, button_color, hover_color, command):
        card = ctk.CTkFrame(
            parent,
            width=250,
            height=148,
            fg_color="white",
            corner_radius=20,
            border_width=1,
            border_color=self.colors["card_border"]
        )
        card.place(x=x, y=y)
        ctk.CTkLabel(card, text=title, font=("Helvetica", 20, "bold"), text_color=self.colors["heading_dark"]).place(x=20, y=22)
        ctk.CTkLabel(
            card,
            text=description,
            font=("Helvetica", 12),
            text_color=self.colors["body_dark"],
            justify="left",
            wraplength=205
        ).place(x=20, y=58)
        ctk.CTkButton(
            card,
            text=button_text,
            width=205,
            height=42,
            corner_radius=14,
            fg_color=button_color,
            hover_color=hover_color,
            font=("Helvetica", 13, "bold"),
            command=command
        ).place(x=20, y=96)

    def show_admin_signup(self):
        self.clear_screen()
        form = self.create_base_layout()
        form.place(x=400, y=0)
        ctk.CTkLabel(form, text="Admin Sign Up", font=("Helvetica", 32, "bold"), text_color=self.colors["primary"]).place(relx=0.5, y=170, anchor="center")
        
        self.reg_name = self.create_field(form, "Full Name", "Admin Name", 190)
        self.reg_email = self.create_field(form, "Email", "Enter your Email", 270)
        self.email_error_label = ctk.CTkLabel(form, text="", font=("Helvetica", 12, "bold"), text_color="#DC3545", width=420, justify="center")
        self.email_error_label.place(relx=0.5, y=360, anchor="center")
        
        ctk.CTkButton(form, text="Send Code", width=80, height=30, fg_color=self.colors["button_main"], command=self.request_verification).place(x=425, y=303)
        self.reg_code = self.create_field(form, "Verification Code", "6-digit code", 370)
        
        ctk.CTkLabel(form, text="Password", font=("Helvetica", 12, "bold"), text_color=self.colors["primary"]).place(x=90, y=450)
        self.reg_pass = ctk.CTkEntry(form, placeholder_text="********", show="*", width=420, height=45, fg_color=self.colors["entry_bg"])
        self.reg_pass.place(x=90, y=475)
        self.signup_eye = ctk.CTkButton(
            form,
            text="👁",
            width=35,
            height=38,
            fg_color=self.colors["entry_bg"],
            text_color="gray",
            command=lambda: self.toggle_password(self.reg_pass, self.signup_eye, "signup")
        )
        self.signup_eye.place(x=472, y=479)

        self.error_label_reg = ctk.CTkLabel(form, text="", font=("Helvetica", 12, "bold"), text_color="#DC3545")
        self.error_label_reg.place(relx=0.5, y=540, anchor="center")

        ctk.CTkButton(form, text="Sign up", width=300, height=50, fg_color=self.colors["button_main"], command=self.handle_signup).place(relx=0.5, y=590, anchor="center")
        
        back_link = ctk.CTkButton(form, text="Already have an account? Login", fg_color="transparent", text_color="gray", hover=False, command=self.show_admin_login)
        back_link.place(relx=0.5, y=650, anchor="center")
        back_link.bind("<Enter>", lambda e: self.on_hover(e, back_link))
        back_link.bind("<Leave>", lambda e: self.off_hover(e, back_link))

    def request_verification(self):
        email = self.reg_email.get().strip()
        msg = self.validate_inputs(email)
        if msg: 
            self.email_error_label.configure(text=msg)
            return
        self.email_error_label.configure(text="")
        
        self.generated_code = str(random.randint(100000, 999999))
        self.code_generated_time = time.time() # Start 5-min timer
        
        # Use threading so the UI doesn't hang
        threading.Thread(target=self.send_system_email, args=(email, "Admin Verification Code", self.generated_code, True)).start()
        messagebox.showinfo("Sent", f"A verification code has been sent to {email}")

    def handle_signup(self):
        n, e, p, code = self.reg_name.get().strip(), self.reg_email.get().strip(), self.reg_pass.get(), self.reg_code.get().strip()

        msg = self.validate_inputs(e)
        if msg:
            self.email_error_label.configure(text=msg)
            return
        self.email_error_label.configure(text="")
        
        # Check for expiration (300 seconds = 5 minutes)
        if time.time() - self.code_generated_time > 300:
            self.error_label_reg.configure(text="âŒ Code expired. Please request a new one.")
            return

        if not self.generated_code or code != self.generated_code:
            self.error_label_reg.configure(text="âŒ Invalid code")
            return

        try:
            self.cursor.execute('INSERT INTO users (name, id_number, email, password, account_type) VALUES (?, ?, ?, ?, "Admin")', (n, "ADMIN-X", e, hash_password(p)))
            self.conn.commit()
            messagebox.showinfo("Success", "Admin Account Created!") 
            self.show_admin_login()
        except: 
            self.error_label_reg.configure(text="âŒ Email already exists")

    # --- EMAIL SYSTEM ---
    def send_system_email(self, receiver, subject, content, is_otp=False):
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = formataddr(("ACLC Counseling System", self.system_email))
        msg['To'] = receiver

        if is_otp:
            # HTML Template for OTP
            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
                    <div style="max-width: 500px; margin: auto; background: white; border-radius: 10px; overflow: hidden; border: 1px solid #ddd;">
                        <div style="background-color: #003559; color: white; padding: 20px; text-align: center;">
                            <h2>Admin Security</h2>
                        </div>
                        <div style="padding: 30px; text-align: center;">
                            <p style="color: #555;">Use the code below to verify your admin account. This code expires in 5 minutes.</p>
                            <h1 style="letter-spacing: 10px; color: #003559; background: #f0f7ff; padding: 10px; border: 2px dashed #003559;">{content}</h1>
                        </div>
                    </div>
                </body>
            </html>
            """
        else:
            body = content

        msg.set_content(content) # Fallback for old apps
        msg.add_alternative(body, subtype='html')

        try:
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(self.system_email, self.app_password)
                smtp.send_message(msg)
            return True
        except: 
            return False

    def send_booking_status_email(self, booking_id, new_status):
        if new_status not in ["Approved", "Declined"]:
            return

        self.cursor.execute(
            '''SELECT bookings.name, users.email, bookings.date, bookings.time, bookings.reason
               FROM bookings
               JOIN users ON bookings.user_id = users.id
               WHERE bookings.id = ?''',
            (booking_id,)
        )
        booking = self.cursor.fetchone()
        if not booking:
            return

        student_name, student_email, booking_date, booking_time, booking_reason = booking

        status_color = "#065F46" if new_status == "Approved" else "#B91C1C"
        subject = f"Appointment {new_status}"
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f4f7f9; padding: 20px;">
                <div style="max-width: 520px; margin: auto; background: white; border-radius: 12px; overflow: hidden; border: 1px solid #e5e7eb;">
                    <div style="background-color: #003559; color: white; padding: 20px; text-align: center;">
                        <h2 style="margin: 0;">ACLC Counseling System</h2>
                    </div>
                    <div style="padding: 28px; color: #374151;">
                        <p>Hello <strong>{student_name}</strong>,</p>
                        <p>Your counseling appointment request has been updated.</p>
                        <div style="margin: 20px 0; padding: 16px; background: #f9fafb; border-radius: 10px; border: 1px solid #e5e7eb;">
                            <p style="margin: 0 0 10px 0;"><strong>Status:</strong> <span style="color: {status_color};">{new_status}</span></p>
                            <p style="margin: 0 0 10px 0;"><strong>Date:</strong> {booking_date}</p>
                            <p style="margin: 0 0 10px 0;"><strong>Time:</strong> {booking_time}</p>
                            <p style="margin: 0;"><strong>Reason:</strong> {booking_reason}</p>
                        </div>
                        <p style="font-size: 13px; color: #6b7280;">If you have questions, please visit the Guidance Counseling Office.</p>
                    </div>
                </div>
            </body>
        </html>
        """

        threading.Thread(
            target=self.send_system_email,
            args=(student_email, subject, body, False),
            daemon=True
        ).start()

    # --- DASHBOARD & TOOLS ---
    def show_admin_dashboard(self):
        self.clear_screen()
        form = self.create_base_layout()
        form.place(x=400, y=0)
        metrics = self.fetch_dashboard_metrics()
        admin_name = "Administrator"
        if hasattr(self, "current_admin") and self.current_admin:
            admin_name = self.current_admin[1] or "Administrator"

        hero = ctk.CTkFrame(form, width=540, height=178, fg_color=self.colors["primary"], corner_radius=24)
        hero.place(relx=0.5, y=44, anchor="n")
        ctk.CTkLabel(hero, text="ADMIN DASHBOARD", font=("Helvetica", 14, "bold"), text_color="#BFDBFE").place(x=24, y=24)
        ctk.CTkLabel(hero, text=f"Welcome back!\n{admin_name}", font=("Georgia", 24, "bold"), text_color="white").place(x=30, y=50)
        ctk.CTkLabel(
            hero,
            text="Manage student appointments, check pending requests, and monitor guidance trends from one clean workspace.",
            font=("Helvetica", 12),
            text_color="#DCE8F5",
            justify="left",
            wraplength=325
        ).place(x=24, y=112)

        spotlight = ctk.CTkFrame(hero, width=160, height=130, fg_color="#0E4F79", corner_radius=18)
        spotlight.place(x=356, y=24)
        ctk.CTkLabel(spotlight, text="Pending Queue", font=("Helvetica", 12, "bold"), text_color="#D7EAFE").place(relx=0.5, y=24, anchor="center")
        ctk.CTkLabel(spotlight, text=str(metrics["pending"]), font=("Helvetica", 40, "bold"), text_color="white").place(relx=0.5, y=62, anchor="center")
        ctk.CTkLabel(spotlight, text="Needs review", font=("Helvetica", 12), text_color="#D7EAFE").place(relx=0.5, y=100, anchor="center")

        stats_panel = ctk.CTkFrame(form, width=540, height=162, fg_color=self.colors["surface"], corner_radius=22, border_width=1, border_color=self.colors["card_border"])
        stats_panel.place(relx=0.5, y=240, anchor="n")
        self.create_stat_card(stats_panel, 0.17, "Total Bookings", metrics["total_bookings"], self.colors["primary"], "All appointment requests")
        self.create_stat_card(stats_panel, 0.50, "Approved", metrics["approved"], self.colors["success"], "Students to proceed")
        self.create_stat_card(stats_panel, 0.83, "Declined", metrics["declined"], self.colors["danger"], "Requests not accepted")

        recent_panel = ctk.CTkFrame(form, width=540, height=156, fg_color=self.colors["surface_alt"], corner_radius=22, border_width=1, border_color=self.colors["card_border"])
        recent_panel.place(relx=0.5, y=420, anchor="n")
        ctk.CTkLabel(recent_panel, text="Recent Appointment Activity", font=("Helvetica", 20, "bold"), text_color=self.colors["heading_dark"]).place(x=20, y=18)
        ctk.CTkLabel(recent_panel, text="Latest submissions entering the counseling system", font=("Helvetica", 12), text_color="#64748B").place(x=20, y=48)

        if metrics["recent_bookings"]:
            # Display only the last 3 items to save vertical space
            for index, (name, reason, date_value, time_value, status) in enumerate(metrics["recent_bookings"][:3]):
                # Increased multiplier to 22 so text doesn't overlap
                row_y = 78 + (index * 22) 
                status_text = status or "Pending"
                
                ctk.CTkLabel(
                    recent_panel,
                    text=f"{name} | {reason} | {date_value}",
                    font=("Helvetica", 10),
                    text_color=self.colors["heading_dark"]
                ).place(x=20, y=row_y)
                
                ctk.CTkLabel(
                    recent_panel,
                    text=status_text,
                    font=("Helvetica", 10, "bold"),
                    text_color=self.get_status_color(status_text)
                ).place(x=450, y=row_y)
        else:
            ctk.CTkLabel(
                recent_panel,
                text="No booking activity found.",
                font=("Helvetica", 11),
                text_color=self.colors["body_dark"]
            ).place(relx=0.5, rely=0.6, anchor="center")

        self.create_action_card(
            form,
            48,
            594,
            "Booking Manager",
            "Open the full appointment table.",
            "Open Bookings",
            self.colors["button_main"],
            self.colors["button_hover"],
            self.show_year_selection
        )
        self.create_action_card(
            form,
            310,
            594,
            "Analytics View",
            "System analysis chart.",
            "Open Analytics",
            "#0F9D58",
            "#0C7B45",
            self.system_analysis
        )
        logout_strip = ctk.CTkFrame(form, width=510, height=52, fg_color="#FFF1F2", corner_radius=18, border_width=1, border_color="#F3C7CE")
        logout_strip.place(relx=0.5, y=750, anchor="n")

        # Button stretched to width=480 to fill the frame
        ctk.CTkButton(
            logout_strip,
            text="LOG OUT",
            width=480, 
            height=34,
            corner_radius=14,
            fg_color=self.colors["danger"],
            hover_color=self.colors["danger_hover"],
            font=("Helvetica", 12, "bold"),
            command=self.show_admin_login
        ).place(relx=0.5, rely=0.5, anchor="center")

    def show_year_selection(self):
        self.clear_screen()
        wrapper = ctk.CTkFrame(self.root, fg_color="#EAF2FB")
        wrapper.pack(fill="both", expand=True)

        card = ctk.CTkFrame(wrapper, fg_color="#FFFFFF", corner_radius=18, border_width=1, border_color="#D7E3F3")
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.52, relheight=0.9)

        header = ctk.CTkFrame(card, fg_color="#0B3A66", corner_radius=14, height=110)
        header.place(relx=0.5, y=84, anchor="center", relwidth=0.92)
        ctk.CTkLabel(
            header,
            text="Open Bookings",
            font=("Helvetica", 34, "bold"),
            text_color="#FFFFFF"
        ).place(relx=0.5, rely=0.38, anchor="center")
        ctk.CTkLabel(
            header,
            text="Choose a year level to view and manage appointments",
            font=("Helvetica", 13),
            text_color="#CFE2F8"
        ).place(relx=0.5, rely=0.72, anchor="center")

        buttons = [("1st year", "1"), ("2nd year", "2"), ("3rd year", "3"), ("4th year", "4")]
        for idx, (label, year_key) in enumerate(buttons):
            ctk.CTkButton(
                card,
                text=label,
                width=430,
                height=78,
                corner_radius=14,
                fg_color="#F8FBFF",
                hover_color="#DDEBFA",
                border_width=2,
                border_color="#2A4E78",
                text_color="#0F2E52",
                font=("Helvetica", 36, "bold"),
                command=lambda y=year_key: self.view_bookings(y)
            ).place(relx=0.5, y=210 + (idx * 125), anchor="center")

        ctk.CTkButton(
            card,
            text="Back to Admin Dashboard",
            width=320,
            height=46,
            corner_radius=12,
            fg_color=self.colors["button_main"],
            hover_color=self.colors["button_hover"],
            text_color="#FFFFFF",
            font=("Helvetica", 13, "bold"),
            command=self.show_admin_dashboard
        ).place(relx=0.5, rely=0.93, anchor="center")

    def view_bookings(self, selected_year=None):
        self.clear_screen()
        self.selected_year_filter = selected_year
        try:
            bookings = self.cursor.execute("SELECT id, name, age, gender, course, year_level, section, date, time, reason, status FROM bookings").fetchall()
        except:
            bookings = []

        if selected_year in {"1", "2", "3", "4"}:
            bookings = [
                row for row in bookings
                if self.extract_year_number(row[5], row[6]) == selected_year
            ]
        
        main_view = ctk.CTkFrame(self.root, fg_color="#EAF2FB", corner_radius=0)
        main_view.pack(fill="both", expand=True)
        
        card = ctk.CTkFrame(main_view, fg_color="#FFFFFF", corner_radius=18, border_width=1, border_color="#D7E3F3")
        card.pack(fill="both", expand=True, padx=18, pady=18)
        
        header = ctk.CTkFrame(card, height=92, fg_color="#0B3A66", corner_radius=14)
        header.pack(fill="x", padx=14, pady=(14, 10))
        ctk.CTkLabel(header, text="Open Bookings", font=("Helvetica", 27, "bold"), text_color="#FFFFFF").place(relx=0.03, rely=0.38, anchor="w")
        year_text = f"{selected_year}st Year" if selected_year == "1" else f"{selected_year}nd Year" if selected_year == "2" else f"{selected_year}rd Year" if selected_year == "3" else f"{selected_year}th Year" if selected_year == "4" else "All Year Levels"
        ctk.CTkLabel(header, text=f"Viewing: {year_text}", font=("Helvetica", 12), text_color="#CFE2F8").place(relx=0.03, rely=0.73, anchor="w")
        ctk.CTkLabel(
            header,
            text=f"Total Bookings: {len(bookings)}",
            font=("Helvetica", 13, "bold"),
            text_color="#FFFFFF",
            fg_color="#1D568B",
            corner_radius=8,
            width=170,
            height=32
        ).place(relx=0.97, rely=0.5, anchor="e")
        
        table_wrap = ctk.CTkFrame(card, fg_color="#F8FBFF", corner_radius=12, border_width=1, border_color="#D9E7F8")
        table_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        table_scroll = ctk.CTkScrollableFrame(table_wrap, fg_color="#F8FBFF")
        table_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        cols = ["ID", "Student Name", "Age", "Gender", "Course", "Section", "Date/Time", "Reason", "Status"]
        for i, h in enumerate(cols):
            table_scroll.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(
                table_scroll,
                text=h,
                font=("Helvetica", 12, "bold"),
                text_color="#0F2E52",
                fg_color="#DCEBFA",
                corner_radius=8
            ).grid(row=0, column=i, pady=8, padx=4, sticky="nsew")
        
        for idx, (b_id, name, age, gender, course, yr, sec, b_date, b_time, reason, status) in enumerate(bookings):
            row = idx + 1
            data = [f"#{b_id}", name, age if age is not None else "N/A", gender or "N/A", course or "N/A", sec or "N/A", f"{b_date}\n{b_time}", reason]
            for col, text in enumerate(data):
                row_color = "#FFFFFF" if idx % 2 == 0 else "#F2F8FF"
                ctk.CTkLabel(
                    table_scroll,
                    text=text,
                    wraplength=180,
                    text_color="#1E293B",
                    fg_color=row_color,
                    corner_radius=8
                ).grid(row=row, column=col, pady=5, padx=4, sticky="nsew")
            
            if (status or "").strip().lower() == "cancelled":
                ctk.CTkLabel(
                    table_scroll,
                    text="Cancelled",
                    text_color="#FFFFFF",
                    fg_color="#DC3545",
                    corner_radius=10,
                    font=("Helvetica", 11, "bold"),
                    width=110,
                    height=30
                ).grid(row=row, column=8, pady=5, padx=4, sticky="nsew")
            else:
                stat_var = ctk.StringVar(value=(status or "Pending"))
                ctk.CTkOptionMenu(table_scroll, values=["Pending", "Approved", "Declined"], 
                                 variable=stat_var, width=130, fg_color="#FFFFFF", button_color="#E2EDFA",
                                 button_hover_color="#CDE0F8", text_color=self.get_status_color(status),
                                 dropdown_fg_color="#FFFFFF", dropdown_text_color="#1E293B",
                                 dropdown_hover_color="#EAF3FF",
                                 command=lambda v, i=b_id: self.update_status(i, v)).grid(row=row, column=8)
        
        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.pack(pady=(6, 16))
        ctk.CTkButton(
            footer,
            text="Back to Year Selection",
            fg_color="#0F9D58",
            hover_color="#0C7B45",
            corner_radius=10,
            width=200,
            height=38,
            font=("Helvetica", 12, "bold"),
            command=self.show_year_selection
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            footer,
            text="Back to Admin Dashboard",
            fg_color=self.colors["button_main"],
            hover_color=self.colors["button_hover"],
            corner_radius=10,
            width=220,
            height=38,
            font=("Helvetica", 12, "bold"),
            command=self.show_admin_dashboard
        ).pack(side="left", padx=8)

    def update_status(self, b_id, new_val):
        self.cursor.execute('UPDATE bookings SET status=? WHERE id=?', (new_val, b_id))
        self.conn.commit()
        self.send_booking_status_email(b_id, new_val)
        messagebox.showinfo("Success", f"Booking #{b_id} updated to {new_val}")
        self.view_bookings(getattr(self, "selected_year_filter", None))

    def system_analysis(self, selected_year=None):
        self.clear_screen()
        analysis_view = ctk.CTkFrame(self.root, fg_color="#EEF4FB")
        analysis_view.pack(fill="both", expand=True)
        card = ctk.CTkFrame(analysis_view, fg_color="#FFFFFF", corner_radius=18, border_width=1, border_color="#D7E2F0")
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.selected_analysis_year = selected_year
        self.cursor.execute("SELECT reason, year_level, section FROM bookings")
        all_rows = self.cursor.fetchall()
        categories = {
            "Academic Concerns": 0,
            "Personal Issues": 0,
            "Financial Stress": 0,
            "Career Guidance": 0,
            "Mental Health Support": 0,
            "Other": 0
        }

        filtered_rows = []
        for reason_value, year_level, section in all_rows:
            if selected_year in {"1", "2", "3", "4"} and self.extract_year_number(year_level, section) != selected_year:
                continue
            filtered_rows.append((reason_value,))

        for reason_value, in filtered_rows:
            reason_text = (reason_value or "").strip()
            if reason_text in categories:
                categories[reason_text] += 1
            else:
                categories["Other"] += 1

        ctk.CTkLabel(card, text="STATISTIC OVERVIEW", font=("Helvetica", 32, "bold"), text_color="#0F172A").place(relx=0.5, y=48, anchor="center")
        scope_text = "Appointment reasons arranged in a clean donut chart"
        if selected_year in {"1", "2", "3", "4"}:
            suffix = "st" if selected_year == "1" else "nd" if selected_year == "2" else "rd" if selected_year == "3" else "th"
            scope_text = f"{selected_year}{suffix} Year Appointment Reasons (Anonymized)"
        ctk.CTkLabel(card, text=scope_text, font=("Helvetica", 13), text_color="#64748B").place(relx=0.5, y=88, anchor="center")

        if len(filtered_rows) > 0:
            fig = plt.Figure(figsize=(10.6, 6.2), facecolor="white")
            ax = fig.add_subplot(111)
            vals = [value for value in categories.values() if value > 0]
            labs = [label for label, value in categories.items() if value > 0]
            if vals:
                pie_colors = (self.graph_colors * ((len(vals) // len(self.graph_colors)) + 1))[:len(vals)]
                total = sum(vals)

                def autopct_fmt(pct):
                    count = int(round(pct * total / 100.0))
                    return f"{pct:.1f}%\n({count})"

                wedges, _, autotexts = ax.pie(
                    vals,
                    labels=None,
                    autopct=autopct_fmt,
                    startangle=90,
                    counterclock=False,
                    pctdistance=0.66,
                    colors=pie_colors,
                    wedgeprops={'width': 0.58, 'edgecolor': 'white', 'linewidth': 2},
                    textprops={'color': 'black', 'fontsize': 12}
                )
                for autotext in autotexts:
                    autotext.set_color("black")
                    autotext.set_fontweight("bold")
                    autotext.set_fontsize(11)
                ax.text(0, 0, "Appointment\nReasons", ha="center", va="center", fontsize=14, fontweight="bold", color="black")
                ax.set_aspect('equal')
                legend_labels = [f"{label} ({value})" for label, value in categories.items() if value > 0]
                legend = ax.legend(
                    wedges,
                    legend_labels,
                    title="Counseling Concerns",
                    loc="center left",
                    bbox_to_anchor=(1.22, 0.58),
                    frameon=False,
                    fontsize=12,
                    title_fontsize=13,
                    labelspacing=1.25,
                    handletextpad=1.0,
                    handlelength=1.6,
                    borderaxespad=0.2
                )
                for text in legend.get_texts():
                    text.set_color("black")
                legend.get_title().set_color("black")
                fig.subplots_adjust(left=0.04, right=0.66, top=0.96, bottom=0.02)
            canvas = FigureCanvasTkAgg(fig, master=card)
            canvas.get_tk_widget().place(relx=0.40, rely=0.50, anchor="center")
            canvas.draw()
        else:
             ctk.CTkLabel(card, text="No data available.", font=("Helvetica", 16), text_color="gray").place(relx=0.5, rely=0.5, anchor="center")

        # Year-specific analytics buttons (single-window filter mode)
        year_panel = ctk.CTkFrame(card, width=300, height=560, fg_color="transparent")
        year_panel.place(relx=0.84, rely=0.52, anchor="center")
        year_buttons = [("General", None), ("1st year", "1"), ("2nd year", "2"), ("3rd year", "3"), ("4th year", "4")]
        for idx, (label, year_key) in enumerate(year_buttons):
            is_active = (self.selected_analysis_year == year_key)
            active_color = "#0F9D58" if year_key is None else "#1D4E89"
            ctk.CTkButton(
                year_panel,
                text=label,
                width=280,
                height=56,
                corner_radius=12,
                fg_color=active_color if is_active else "#F8FBFF",
                hover_color="#0F9D58",
                border_width=1,
                border_color="#2A4E78" if is_active else "#C9DAEF",
                text_color="#FFFFFF" if is_active else "#0F2E52",
                font=("Helvetica", 20, "bold"),
                command=lambda y=year_key: self.system_analysis(y)
            ).place(relx=0.5, y=45 + (idx * 92), anchor="center")
        
        ctk.CTkButton(card, text="Back to Dashboard", width=250, height=45, fg_color=self.colors["button_main"], command=self.show_admin_dashboard).place(relx=0.5, rely=0.92, anchor="center")

if __name__ == "__main__":
    AdminApp().root.mainloop()
