import customtkinter as ctk
from tkinter import messagebox
from PIL import Image
import os
import sqlite3
import random
import threading 
import smtplib
import time  
import re
from email.utils import formataddr
from email.message import EmailMessage
from tkcalendar import Calendar 
from email_config import load_smtp_credentials
from password_security import hash_password, verify_password
from database import initialize_database

class AMAStudentCounselingSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("ACLC Student Counseling System")
        self.root.geometry("1100x700")

        self.conn = initialize_database()
        self.cursor = self.conn.cursor()

        #EMAIL CONFIGURATION
        self.system_email, self.app_password = load_smtp_credentials()
        self.generated_code = None 
        self.code_generated_time = 0 # Store timestamp of generation

        #COLORS & PATHS
        self.colors = {
            "primary": "#003559",
            "accent": "#1A4A7A",
            "text_main": "#FFFFFF", 
            "text_sub": "#D1D5DB",  
            "form_bg": "#FFFFFF",
            "entry_bg": "#FFFFFF",
            "entry_border": "#ABB2B9"
        }

        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.guidance_logo_path = os.path.join(self.base_path, "images.png")
        self.aclc_logo_path = os.path.join(self.base_path, "download.jpg")
        self.campus_path = os.path.join(self.base_path, "ACLCCampus.jpg")

        self.show_pass = False
        self.current_user = None

        self.show_login_screen()

    # --- LOGIC METHODS ---

    def send_system_email(self, receiver, subject, body):
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = formataddr(("ACLC Counseling System", self.system_email))
        msg['To'] = receiver
        
        # Set plain text as fallback and add HTML alternative
        msg.set_content("Please use an HTML-compatible email client.")
        msg.add_alternative(body, subtype='html')
        
        try:
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(self.system_email, self.app_password)
                smtp.send_message(msg)
            return True
        except Exception as e:
            print(f"Email Error: {e}")
            return False

    def trigger_verification(self):
        email = self.reg_email_ent.get().strip()
        name = self.name_ent.get().strip() or "Student"

        if not self.is_valid_school_email(email):
            self.notif_label.configure(text="Use your school email account", text_color="red")
            return

        if "@" in email:
            self.generated_code = str(random.randint(100000, 999999))
            self.code_generated_time = time.time() # Record current time
            
            # --- FANCY HTML TEMPLATE ---
            fancy_html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; background-color: #f4f7f9; padding: 20px;">
                <div style="max-width: 500px; margin: auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 10px rgba(0,0,0,0.1); border: 1px solid #e1e8ed;">
                    <div style="background-color: #003559; padding: 20px; text-align: center;">
                        <h2 style="color: white; margin: 0;">ACCOUNT VERIFICATION</h2>
                    </div>
                    <div style="padding: 30px; color: #333;">
                        <p>Hello <strong>{name}</strong>,</p>
                        <p>Thank you for signing up with <strong>ACLC Student Counseling System</strong>!</p>
                        <div style="margin: 20px 0; text-align: center; background-color: #f0f4f8; border: 1px dashed #003559; padding: 15px; border-radius: 8px;">
                            <span style="font-size: 14px; color: #555; display: block; margin-bottom: 5px;">Your Email Verification Code:</span>
                            <span style="font-size: 32px; font-weight: bold; color: #003559; letter-spacing: 10px;">{self.generated_code}</span>
                        </div>
                        <p style="font-size: 12px; color: #d9534f; text-align: center;">This code will expire in 5 minutes.</p>
                        <p style="margin-top: 20px; font-size: 14px; border-top: 1px solid #eee; padding-top: 15px;">
                            <strong>ACLC Counseling System Assistant</strong>
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            subject = "Account Verification Code"
            
            # Send in background thread
            threading.Thread(target=lambda: self.send_system_email(email, subject, fancy_html), daemon=True).start()
            
            # --- THE POPUP CHANGE ---
            # 1. We don't update self.notif_label anymore so the green text doesn't show.
            # 2. We trigger a clean information popup instead.
            self.notif_label.configure(text="")
            messagebox.showinfo("Verification Sent", f"Success! A 6-digit code has been sent to:\n{email}\n\nPlease check your inbox.")
            
        else:
            messagebox.showerror("Error", "Please enter a valid email")

    def handle_signup(self): 
        name = self.name_ent.get().strip()
        id_num = self.id_ent.get().strip()
        email = self.reg_email_ent.get().strip()
        password = self.reg_pass_ent.get()
        entered_code = self.verify_ent.get().strip()

        if not (name and id_num and email and password and entered_code):
            messagebox.showerror("Error", "Please fill all fields")
            return

        if not self.is_valid_school_email(email):
            self.notif_label.configure(text="Use your school email account", text_color="red")
            return

        # --- EXPIRATION CHECK ---
        if time.time() - self.code_generated_time > 300: # 300 seconds = 5 minutes
            messagebox.showerror("Code Expired", "The code has expired (5-minute limit). Please click 'Send Code' again.")
            return

        if entered_code == self.generated_code:
            try:
                self.cursor.execute('INSERT INTO users (name, id_number, email, password, account_type) VALUES (?, ?, ?, ?, ?)',
                                    (name, id_num, email, hash_password(password), "Student"))
                self.conn.commit()
                messagebox.showinfo("Success", "Student Account Created")
                self.show_login_screen()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Email already exists")
        else:
            messagebox.showerror("Error", "Invalid verification code!")

    def is_valid_school_email(self, email):
        return bool(re.fullmatch(r"[A-Za-z0-9._%+-]+@aclcbukidnon\.com", email))

    def validate_school_email(self, event=None):
        email = self.reg_email_ent.get().strip()

        if not email:
            self.notif_label.configure(text="")
        elif self.is_valid_school_email(email):
            self.notif_label.configure(text="")
        else:
            self.notif_label.configure(text="Use your school email account", text_color="red")

    def clear_email_warning(self, event=None):
        if hasattr(self, "notif_label"):
            self.notif_label.configure(text="")

    def process_dashboard_submission(self):
        date_val = self.selected_date_label.cget("text")
        yr_sec_val = self.yr_sec_label.cget("text")
        time_val = self.selected_time_label.cget("text")
        age_text = self.age_ent.get().strip()
        gender_val = self.gender_combo.get()
        course_val = self.course_combo.get()
        reason_val = self.reason_combo.get()

        if ("Click" in date_val or "Click" in yr_sec_val or "Click" in time_val or gender_val == "Select gender" or not age_text or not reason_val):
            messagebox.showerror("Incomplete Form", "Please fill in all fields before submitting.")
            return
        if not age_text.isdigit() or int(age_text) <= 0:
            messagebox.showerror("Invalid Age", "Please enter a valid age.")
            return
        age_val = int(age_text)

        user_id = self.current_user[0]
        name = self.current_user[1]
        email = self.current_user[3]

        try:
            year_match = re.search(r"[1-4]", yr_sec_val or "")
            parsed_year_level = year_match.group(0) if year_match else "N/A"
            query = '''INSERT INTO bookings (user_id, name, age, gender, course, year_level, section, date, time, place, reason, status) 
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'''
            self.cursor.execute(
                query,
                (
                    user_id,
                    name,
                    age_val,
                    gender_val,
                    course_val,
                    parsed_year_level,
                    yr_sec_val,
                    date_val,
                    time_val,
                    "Office",
                    reason_val,
                    "Pending"
                )
            )
            self.conn.commit()
            
            # --- FANCY SUBMISSION EMAIL ---
            def send_email_async():
                sub_html = f"""
                <html>
                <body style="font-family: Arial, sans-serif; color: #333;">
                    <div style="border: 1px solid #003559; border-radius: 10px; overflow: hidden; max-width: 500px;">
                        <div style="background: #003559; color: white; padding: 15px; text-align: center;">
                            <h3>Appointment Received</h3>
                        </div>
                        <div style="padding: 20px;">
                            <p>Hi <strong>{name}</strong>,</p>
                            <p>Your request for <strong>{date_val}</strong> at <strong>{time_val}</strong> is now <b>Pending Review</b>.</p>
                            <p>Reason: {reason_val}</p>
                            <hr>
                            <p style="font-size: 12px; color: #777;">ACLC Counseling System Assistant</p>
                        </div>
                    </div>
                </body>
                </html>
                """
                self.send_system_email(email, "Appointment Pending Review", sub_html)

            threading.Thread(target=send_email_async, daemon=True).start()
            messagebox.showinfo("Success", "Booking submitted! You will receive an email confirmation shortly.")
            self.show_dashboard() 
            
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not save booking: {e}")

    def fetch_student_bookings(self):
        self.cursor.execute(
            '''SELECT id, date, time, course, section, reason, status
               FROM bookings
               WHERE user_id = ?
               ORDER BY id DESC''',
            (self.current_user[0],)
        )
        return self.cursor.fetchall()

    def cancel_booking(self, booking_id, status):
        if status == "Cancelled":
            messagebox.showinfo("Booking Already Cancelled", "This appointment has already been cancelled.")
            return

        confirm = messagebox.askyesno(
            "Cancel Booking",
            "Are you sure you want to cancel this appointment?"
        )
        if not confirm:
            return

        try:
            self.cursor.execute(
                "UPDATE bookings SET status = ? WHERE id = ? AND user_id = ?",
                ("Cancelled", booking_id, self.current_user[0])
            )
            self.conn.commit()
            messagebox.showinfo("Booking Cancelled", "Your appointment has been cancelled.")
            self.show_booking_history()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not cancel booking: {e}")

    # --- UI METHODS (SAME AS YOUR ORIGINAL CODE) ---

    def clear_screen(self):
        for w in self.root.winfo_children():
            w.destroy()

    def create_base_layout(self):
        self.root.configure(bg=self.colors["primary"])
        self.card = ctk.CTkFrame(self.root, width=950, height=850, fg_color=self.colors["form_bg"], corner_radius=20)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        left_panel = ctk.CTkFrame(self.card, width=400, height=850, fg_color=self.colors["primary"], corner_radius=18)
        left_panel.place(x=0, y=0)
        logo_paths = [self.guidance_logo_path, self.aclc_logo_path]
        logo_imgs = []
        for path in logo_paths:
            if os.path.exists(path):
                logo_imgs.append(ctk.CTkImage(light_image=Image.open(path).convert('RGBA'), size=(120,120)))
        if len(logo_imgs) == 2:
            logos_frame = ctk.CTkFrame(left_panel, fg_color="transparent", width=320, height=130)
            logos_frame.place(relx=0.5, rely=0.28, anchor="center")
            for i, img in enumerate(logo_imgs):
                f = ctk.CTkFrame(logos_frame, fg_color="white", corner_radius=15, width=120, height=120)
                f.place(relx=0.27 if i==0 else 0.73, rely=0.5, anchor="center")
                ctk.CTkLabel(f, image=img, text="").place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(left_panel, text="ACLC College-Bukidnon Campus\nHagkol, Valencia City, 8709 Bukidnon", font=("Helvetica", 12), text_color=self.colors["text_main"]).place(relx=0.5, rely=0.4, anchor="center")
        ctk.CTkLabel(left_panel, text="ACLC\nSTUDENT\nCOUNSELING\nAPPOINTMENT\nSYSTEM", font=("Helvetica", 32, "bold"), text_color=self.colors["text_main"], justify="right").place(relx=0.5, rely=0.58, anchor="center")
        ctk.CTkLabel(left_panel, text='"Your mental health matters.\nACLC Bukidnon got your back.\nBook your counseling appointment today!"', font=("Helvetica", 16, "italic"), text_color=self.colors["text_sub"], justify="center").place(relx=0.5, rely=0.78, anchor="center")
        return ctk.CTkFrame(self.card, fg_color="transparent", width=550, height=850)

    def create_field(self, container, label, placeholder, y):
        ctk.CTkLabel(container, text=label, font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=y)
        entry = ctk.CTkEntry(container, placeholder_text=placeholder, width=420, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", text_color="#1C1C1C", corner_radius=8)
        entry.place(x=60, y=y+25)
        return entry

    def show_login_screen(self):
        self.current_user = None
        self.clear_screen()
        form_container = self.create_base_layout()
        form_container.place(x=400, y=0)
        if os.path.exists(self.campus_path):
            self.campus_img = ctk.CTkImage(light_image=Image.open(self.campus_path).convert('RGB'), size=(450, 230))
            ctk.CTkLabel(form_container, image=self.campus_img, text="").place(relx=0.5, y=130, anchor="center")
        ctk.CTkLabel(form_container, text="Welcome Student!", font=("Helvetica", 32, "bold"), text_color=self.colors["primary"]).place(relx=0.5, y=260, anchor="center")
        self.email_ent = self.create_field(form_container, "Email", "Enter your Email", 320)
        ctk.CTkLabel(form_container, text="Password", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=410)
        self.pass_ent = ctk.CTkEntry(form_container, placeholder_text="********", show="*", width=420, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", text_color="#1C1C1C", corner_radius=8)
        self.pass_ent.place(x=60, y=435)
        eye_btn = ctk.CTkButton(form_container, text="👁", width=40, height=40, fg_color="transparent", text_color="grey", hover_color="#EDF7F6", command=lambda: self.toggle_password(self.pass_ent, eye_btn))
        eye_btn.place(x=435, y=437)
        ctk.CTkButton(form_container, text="Login", width=350, height=50, font=("Helvetica", 16, "bold"), fg_color=self.colors["accent"], hover_color="#13385C", corner_radius=8, command=self.handle_login).place(relx=0.5, y=540, anchor="center")
        ctk.CTkButton(form_container, text="Don't have an account? Create Account", fg_color="transparent", hover_color="#FFFFFF", text_color="#6B7280", font=("Helvetica", 12, "underline"), command=self.show_signup_screen).place(relx=0.5, y=580, anchor="center")

    def show_signup_screen(self):
        self.clear_screen()
        form_container = self.create_base_layout()
        form_container.place(x=400, y=0)
        ctk.CTkLabel(form_container, text="Sign Up", font=("Helvetica", 28, "bold"), text_color=self.colors["primary"]).place(relx=0.5, y=180, anchor="center")
        self.name_ent = self.create_field(form_container, "Full Name", "Your Name", 230)
        self.id_ent = self.create_field(form_container, "Student ID Number", "02-00-0000", 310)
        ctk.CTkLabel(form_container, text="Email", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=390)
        self.reg_email_ent = ctk.CTkEntry(form_container, placeholder_text="Enter your Email", width=420, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", text_color="#1C1C1C", corner_radius=8)
        self.reg_email_ent.place(x=60, y=415)
        self.reg_email_ent.bind("<KeyPress>", self.clear_email_warning)
        send_btn = ctk.CTkButton(form_container, text="Send Code", width=80, height=30, fg_color=self.colors["accent"], font=("Helvetica", 11, "bold"), command=self.trigger_verification)
        send_btn.place(x=395, y=422)
        self.verify_ent = self.create_field(form_container, "Verification Code", "Enter 6-digit code", 470)
        ctk.CTkLabel(form_container, text="Password", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=550)
        self.reg_pass_ent = ctk.CTkEntry(form_container, placeholder_text="********", show="*", width=420, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", text_color="#1C1C1C", corner_radius=8)
        self.reg_pass_ent.place(x=60, y=575)
        reg_eye_btn = ctk.CTkButton(form_container, text="👁", width=40, height=40, fg_color="transparent", text_color="grey", hover_color="#EDF7F6", command=lambda: self.toggle_password(self.reg_pass_ent, reg_eye_btn))
        reg_eye_btn.place(x=435, y=577)
        self.notif_label = ctk.CTkLabel(form_container, text="", font=("Helvetica", 12), text_color="red")
        self.notif_label.place(relx=0.5, y=468, anchor="center")
        ctk.CTkButton(form_container, text="Create Account", width=350, height=50, font=("Helvetica", 16, "bold"), fg_color=self.colors["accent"], corner_radius=8, command=self.handle_signup).place(relx=0.5, y=670, anchor="center")
        ctk.CTkButton(form_container, text="Already have an account? Login", fg_color="transparent", hover_color="#FFFFFF", text_color="#6B7280", font=("Helvetica", 12, "underline"), command=self.show_login_screen).place(relx=0.5, y=710, anchor="center")

    def show_dashboard(self):
        self.clear_screen()
        form_container = self.create_base_layout()
        form_container.place(x=400, y=0)
        ctk.CTkLabel(form_container, text="Counseling Form", font=("Helvetica", 32, "bold"), text_color=self.colors["primary"]).place(relx=0.5, y=120, anchor="center")
        self.dash_name = self.create_field(form_container, "Full Name", "Name", 150)
        self.dash_name.insert(0, self.current_user[1])
        self.dash_name.configure(state="disabled", text_color="#000000") 
        ctk.CTkLabel(form_container, text="Age", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=235)
        self.age_ent = ctk.CTkEntry(
            form_container,
            placeholder_text="Enter age",
            width=200,
            height=45,
            fg_color="#FFFFFF",
            border_color="#ABB2B9",
            text_color="#000000",
            corner_radius=8
        )
        self.age_ent.place(x=60, y=260)
        ctk.CTkLabel(form_container, text="Gender", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=280, y=235)
        self.gender_combo = ctk.CTkComboBox(
            form_container,
            values=["Male", "Female", "Prefer not to say"],
            width=200,
            height=45,
            state="readonly",
            fg_color="#FFFFFF",
            border_color="#ABB2B9",
            text_color="#000000",
            button_color="#13385C",
            button_hover_color="#F2F2F2",
            dropdown_text_color="#FFFFFF"
        )
        self.gender_combo.place(x=280, y=260)
        self.gender_combo.set("Select gender")
        ctk.CTkLabel(form_container, text="Course", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=325)
        self.course_combo = ctk.CTkComboBox(form_container, values=["BSIT", "BSBA"], width=200, height=45, state="readonly", fg_color="#FFFFFF", border_color="#ABB2B9", text_color="#000000", button_color="#13385C", button_hover_color="#F2F2F2", dropdown_text_color="#FFFFFF")
        self.course_combo.place(x=60, y=350)
        self.course_combo.set("BSIT")
        ctk.CTkLabel(form_container, text="Year & Section", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=280, y=325)
        ys_display_frame = ctk.CTkFrame(form_container, width=200, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", border_width=2, corner_radius=8)
        ys_display_frame.place(x=280, y=350)
        self.yr_sec_label = ctk.CTkLabel(ys_display_frame, text="Click 📋 to pick", text_color="#000000", font=("Helvetica", 12))
        self.yr_sec_label.place(relx=0.4, rely=0.5, anchor="center")
        self.ys_btn = ctk.CTkButton(ys_display_frame, text="📋", width=30, height=30, fg_color="transparent", text_color="#000000", hover_color="#F2F2F2", command=self.open_yr_sec_popup)
        self.ys_btn.place(relx=0.9, rely=0.5, anchor="center")
        ctk.CTkLabel(form_container, text="Select Date", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=415)
        date_display_frame = ctk.CTkFrame(form_container, width=200, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", border_width=2, corner_radius=8)
        date_display_frame.place(x=60, y=440)
        self.selected_date_label = ctk.CTkLabel(date_display_frame, text="Click 📅 to pick", text_color="#000000", font=("Helvetica", 12))
        self.selected_date_label.place(relx=0.4, rely=0.5, anchor="center")
        self.cal_btn = ctk.CTkButton(date_display_frame, text="📅", width=30, height=30, fg_color="transparent", text_color="#000000", hover_color="#F2F2F2", command=self.open_calendar_popup)
        self.cal_btn.place(relx=0.9, rely=0.5, anchor="center")
        ctk.CTkLabel(form_container, text="Select Time", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=280, y=415)
        time_display_frame = ctk.CTkFrame(form_container, width=200, height=45, fg_color="#FFFFFF", border_color="#ABB2B9", border_width=2, corner_radius=8)
        time_display_frame.place(x=280, y=440)
        self.selected_time_label = ctk.CTkLabel(time_display_frame, text="Click ⏰ to pick", text_color="#000000", font=("Helvetica", 12))
        self.selected_time_label.place(relx=0.4, rely=0.5, anchor="center")
        self.time_btn = ctk.CTkButton(time_display_frame, text="⏰", width=30, height=30, fg_color="transparent", text_color="#000000", hover_color="#F2F2F2", command=self.open_time_popup)
        self.time_btn.place(relx=0.9, rely=0.5, anchor="center")
        ctk.CTkLabel(form_container, text="Reason for Appointment", font=("Helvetica", 13, "bold"), text_color=self.colors["primary"]).place(x=60, y=505)
        reasons = ["Academic Concerns", "Personal Issues", "Financial Stress", "Career Guidance", "Mental Health Support", "Other"]
        self.reason_combo = ctk.CTkComboBox(form_container, values=reasons, width=420, height=45, state="readonly", fg_color="#FFF7ED", border_color="#F59E0B", text_color="#7C2D12", button_color="#F59E0B", button_hover_color="#D97706", dropdown_fg_color="#1F2937", dropdown_hover_color="#374151", dropdown_text_color="#F9FAFB")
        self.reason_combo.place(x=60, y=530)
        self.reason_combo.set("Academic Concerns")
        ctk.CTkButton(form_container, text="Submit Appointment Request", width=350, height=50, font=("Helvetica", 18, "bold"), fg_color=self.colors["accent"], hover_color="#13385C", corner_radius=8, command=self.process_dashboard_submission).place(relx=0.5, y=615, anchor="center")
        ctk.CTkButton(form_container, text="View Booking History", width=350, height=45, font=("Helvetica", 15, "bold"), fg_color="#0E7490", hover_color="#155E75", corner_radius=8, command=self.show_booking_history).place(relx=0.5, y=675, anchor="center")
        ctk.CTkButton(form_container, text="Logout", width=350, height=40, fg_color="#8B0000", hover_color="#FF4C4C", text_color="#FFFFFF", font=("Helvetica", 12, "bold"), command=self.show_login_screen).place(relx=0.5, y=735, anchor="center")

    def show_booking_history(self):
        self.clear_screen()
        form_container = self.create_base_layout()
        form_container.place(x=400, y=0)

        ctk.CTkLabel(
            form_container,
            text="Booking History",
            font=("Helvetica", 30, "bold"),
            text_color=self.colors["primary"]
        ).place(relx=0.5, y=80, anchor="center")

        ctk.CTkLabel(
            form_container,
            text=f"Appointments for {self.current_user[1]}",
            font=("Helvetica", 14),
            text_color="#4B5563"
        ).place(relx=0.5, y=115, anchor="center")

        history_frame = ctk.CTkScrollableFrame(
            form_container,
            width=450,
            height=480,
            fg_color="#F8FAFC",
            corner_radius=12
        )
        history_frame.place(relx=0.5, y=380, anchor="center")

        bookings = self.fetch_student_bookings()

        if not bookings:
            ctk.CTkLabel(
                history_frame,
                text="No appointment history found.",
                font=("Helvetica", 16, "bold"),
                text_color="#6B7280"
            ).pack(pady=30)
        else:
            for booking_id, date_val, time_val, course_val, section_val, reason_val, status_val in bookings:
                card = ctk.CTkFrame(
                    history_frame,
                    fg_color="#FFFFFF",
                    border_width=1,
                    border_color="#D1D5DB",
                    corner_radius=12
                )
                card.pack(fill="x", padx=10, pady=8)

                ctk.CTkLabel(
                    card,
                    text=f"Date: {date_val}    Time: {time_val}",
                    font=("Helvetica", 15, "bold"),
                    text_color=self.colors["primary"]
                ).pack(anchor="w", padx=15, pady=(12, 6))

                ctk.CTkLabel(
                    card,
                    text=f"Course: {course_val}    Section: {section_val}",
                    font=("Helvetica", 13),
                    text_color="#1F2937"
                ).pack(anchor="w", padx=15, pady=2)

                ctk.CTkLabel(
                    card,
                    text=f"Reason: {reason_val}",
                    font=("Helvetica", 13),
                    text_color="#1F2937",
                    wraplength=380,
                    justify="left"
                ).pack(anchor="w", padx=15, pady=2)

                status_color = "#B91C1C" if status_val == "Cancelled" else "#065F46" if status_val == "Approved" else "#B45309" if status_val == "Pending" else "#1F2937"
                ctk.CTkLabel(
                    card,
                    text=f"Status: {status_val}",
                    font=("Helvetica", 13, "bold"),
                    text_color=status_color
                ).pack(anchor="w", padx=15, pady=(2, 10))

                cancel_button = ctk.CTkButton(
                    card,
                    text="Cancel Booking",
                    width=160,
                    height=36,
                    fg_color="#B91C1C",
                    hover_color="#991B1B",
                    text_color="#FFFFFF",
                    state="disabled" if status_val == "Cancelled" else "normal",
                    command=lambda b_id=booking_id, b_status=status_val: self.cancel_booking(b_id, b_status)
                )
                cancel_button.pack(anchor="e", padx=15, pady=(0, 14))

        ctk.CTkButton(
            form_container,
            text="Back to Counseling Form",
            width=350,
            height=42,
            font=("Helvetica", 14, "bold"),
            fg_color=self.colors["accent"],
            hover_color="#13385C",
            command=self.show_dashboard
        ).place(relx=0.5, y=690, anchor="center")

    def open_calendar_popup(self):
        self.cal_window = ctk.CTkToplevel(self.root)
        self.cal_window.title("Select Date")
        self.cal_window.geometry("400x480") 
        self.cal_window.configure(fg_color="white")
        self.cal_window.attributes("-topmost", True)
        self.cal_window.grab_set()
        ctk.CTkLabel(self.cal_window, text="Pick an Appointment Date", font=("Helvetica", 18, "bold"), text_color="#003559").pack(pady=15)
        self.popup_cal = Calendar(self.cal_window, selectmode='day', firstweekday='sunday', showweeknumbers=False, font=("Helvetica", 12), headersfont=("Helvetica", 16, "bold"), background="white", foreground="#1C1C1C", headersbackground="#F0F0F0", headersforeground="#003559", selectbackground=self.colors["accent"], selectforeground="white", bordercolor="#ABB2B9")
        self.popup_cal.pack(pady=5, padx=20, fill="both", expand=True)
        ctk.CTkButton(self.cal_window, text="Confirm Date", width=220, height=45, font=("Helvetica", 14, "bold"), fg_color=self.colors["accent"], text_color="white", command=self.set_date_from_popup).pack(pady=25)

    def set_date_from_popup(self):
        selected_date = self.popup_cal.get_date()
        self.selected_date_label.configure(text=selected_date, text_color="#1C1C1C")
        self.cal_window.destroy()

    def open_yr_sec_popup(self):
        self.ys_window = ctk.CTkToplevel(self.root)
        self.ys_window.title("Select Year & Section")
        self.ys_window.geometry("380x450")
        self.ys_window.configure(fg_color="white")
        self.ys_window.attributes("-topmost", True)
        self.ys_window.grab_set()
        ctk.CTkLabel(self.ys_window, text="Choose Year & Section", font=("Helvetica", 16, "bold"), text_color="#003559").pack(pady=(15, 5))
        data = {
            "Weekdays": ["1A", "1B", "1C", "1D", "2A", "2B", "2C", "2D", "3A", "3B", "3C", "3D", "4A", "4B", "4C", "4D"],
            "Weekends": ["1WA", "1WB", "1WC", "1WD", "2WA", "2WB", "2WC", "2WD", "3WA", "3WB", "3WC", "3WD", "4WA", "4WB", "4WC", "4WD"],
            "Night Class": ["1NA", "1NB", "1NC", "1ND", "2NA", "2NB", "2NC", "2ND", "3NA", "3NB", "3NC", "3ND", "4NA", "4NB", "4NC", "4ND"]
        }
        tabview = ctk.CTkTabview(self.ys_window, width=340, height=340, fg_color="#F2F4F4", segmented_button_fg_color="#EBEDEF", segmented_button_selected_color=self.colors["accent"], text_color="#1C1C1C")
        tabview.pack(pady=10, padx=10)
        for category, sections in data.items():
            tabview.add(category)
            scroll_frame = ctk.CTkScrollableFrame(tabview.tab(category), fg_color="transparent", width=300, height=250)
            scroll_frame.pack(fill="both", expand=True)
            for i, sec in enumerate(sections):
                btn = ctk.CTkButton(scroll_frame, text=sec, width=120, height=35, font=("Helvetica", 11), fg_color="white", text_color="#1C1C1C", border_width=1, border_color="#ABB2B9", hover_color="#D5D8DC", command=lambda s=sec: self.set_yr_sec_from_popup(s))
                btn.grid(row=i // 2, column=i % 2, padx=5, pady=4, sticky="ew")

    def set_yr_sec_from_popup(self, value):
        self.yr_sec_label.configure(text=value, text_color="#1C1C1C")
        self.ys_window.destroy()

    def open_time_popup(self):
        self.time_window = ctk.CTkToplevel(self.root)
        self.time_window.title("Select Time")
        self.time_window.geometry("380x450")
        self.time_window.configure(fg_color="white")
        self.time_window.attributes("-topmost", True)
        self.time_window.grab_set()
        ctk.CTkLabel(self.time_window, text="Choose Appointment Time", font=("Helvetica", 16, "bold"), text_color="#003559").pack(pady=(15, 5))

        data = {
            "Weekdays & Weekends": [
                "08:00 AM", "09:00 AM", "10:00 AM", "11:00 AM",
                "01:00 PM", "02:00 PM", "03:00 PM", "04:00 PM"
            ],
            "Night Class": [
                "05:30 PM", "06:00 PM", "06:30 PM",
                "07:00 PM", "07:30 PM", "08:00 PM"
            ]
        }

        tabview = ctk.CTkTabview(
            self.time_window,
            width=340,
            height=340,
            fg_color="#F2F4F4",
            segmented_button_fg_color="#EBEDEF",
            segmented_button_selected_color=self.colors["accent"],
            text_color="#1C1C1C"
        )
        tabview.pack(pady=10, padx=10)

        for category, times in data.items():
            tabview.add(category)
            scroll_frame = ctk.CTkScrollableFrame(tabview.tab(category), fg_color="transparent", width=300, height=250)
            scroll_frame.pack(fill="both", expand=True)
            for i, time_slot in enumerate(times):
                btn = ctk.CTkButton(
                    scroll_frame,
                    text=time_slot,
                    width=120,
                    height=35,
                    font=("Helvetica", 11),
                    fg_color="white",
                    text_color="#1C1C1C",
                    border_width=1,
                    border_color="#ABB2B9",
                    hover_color="#D5D8DC",
                    command=lambda t=time_slot: self.set_time_from_popup(t)
                )
                btn.grid(row=i // 2, column=i % 2, padx=5, pady=4, sticky="ew")

    def set_time_from_popup(self, value):
        self.selected_time_label.configure(text=value, text_color="#1C1C1C")
        self.time_window.destroy()

    def handle_login(self): 
        email = self.email_ent.get()
        password = self.pass_ent.get()
        self.cursor.execute('SELECT * FROM users WHERE email=?', (email,))
        user = self.cursor.fetchone()
        if user and verify_password(password, user[4]):
            self.current_user = user
            self.show_dashboard() 
        else:
            messagebox.showerror("Error", "Invalid credentials")

    def toggle_password(self, entry, btn):
        is_hidden = entry.cget("show") == "*"
        entry.configure(show="" if is_hidden else "*")
        btn.configure(text="🙈" if is_hidden else "👁")

if __name__ == "__main__":
    app = ctk.CTk()
    AMAStudentCounselingSystem(app)
    app.mainloop()
