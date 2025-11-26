#!/usr/bin/env python3
"""Personal GMass - GUI Email Sender"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import queue
import re
from pathlib import Path

from src.email_sender import EmailSender
from src.config import config
from src.list_manager import ListManager

class EmailGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Personal GMass - Email Sender")
        self.root.geometry("800x700")
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Initialize components
        self.email_sender = None
        self.list_manager = ListManager()
        self.sending_queue = queue.Queue()
        self.is_sending = False
        
        # Setup GUI
        self.setup_gui()
        self.load_config()
        
        # Start queue monitor
        self.monitor_queue()
    
    def setup_gui(self):
        # Create notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Email tab
        self.create_email_tab(notebook)
        
        # Settings tab
        self.create_settings_tab(notebook)
        
        # Results tab
        self.create_results_tab(notebook)
    
    def create_email_tab(self, parent):
        """Main email composition tab"""
        email_frame = ttk.Frame(parent)
        parent.add(email_frame, text="📧 Send Emails")
        
        # Email list section
        list_frame = ttk.LabelFrame(email_frame, text="📋 Email Recipients")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 5))
        
        # Email list buttons
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(button_frame, text="📁 Load from File", 
                  command=self.load_email_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="🗑️ Clear", 
                  command=self.clear_emails).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="✅ Validate", 
                  command=self.validate_emails).pack(side=tk.LEFT)
        
        # Email count label
        self.email_count_label = ttk.Label(button_frame, text="0 emails")
        self.email_count_label.pack(side=tk.RIGHT)
        
        # Email list text area
        self.email_list_text = scrolledtext.ScrolledText(
            list_frame, height=8, wrap=tk.WORD,
            font=('Consolas', 10)
        )
        self.email_list_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        self.email_list_text.bind('<KeyRelease>', self.update_email_count)
        
        # Add placeholder text
        placeholder = "Paste email addresses here (one per line):\n\nexample1@email.com\nexample2@email.com\ncontact@company.com"
        self.email_list_text.insert(tk.END, placeholder)
        self.email_list_text.bind('<FocusIn>', self.clear_placeholder)
        
        # Subject section
        subject_frame = ttk.LabelFrame(email_frame, text="📝 Subject")
        subject_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.subject_var = tk.StringVar()
        subject_entry = ttk.Entry(subject_frame, textvariable=self.subject_var, font=('Arial', 11))
        subject_entry.pack(fill=tk.X, padx=5, pady=5)
        
        # Message section
        message_frame = ttk.LabelFrame(email_frame, text="✉️ Message")
        message_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.message_text = scrolledtext.ScrolledText(
            message_frame, height=10, wrap=tk.WORD,
            font=('Arial', 11)
        )
        self.message_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Send section
        send_frame = ttk.Frame(email_frame)
        send_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Delay setting
        ttk.Label(send_frame, text="Delay (seconds):").pack(side=tk.LEFT)
        self.delay_var = tk.StringVar(value="2")
        delay_spin = ttk.Spinbox(send_frame, from_=1, to=60, width=5, 
                                textvariable=self.delay_var)
        delay_spin.pack(side=tk.LEFT, padx=(5, 20))
        
        # HTML checkbox
        self.html_var = tk.BooleanVar()
        ttk.Checkbutton(send_frame, text="Send as HTML", 
                       variable=self.html_var).pack(side=tk.LEFT, padx=(0, 20))
        
        # Send button
        self.send_button = ttk.Button(
            send_frame, text="🚀 Send Emails", 
            command=self.send_emails,
            style='Accent.TButton'
        )
        self.send_button.pack(side=tk.RIGHT)
        
        # Progress bar
        self.progress_var = tk.StringVar(value="Ready to send")
        self.progress_label = ttk.Label(send_frame, textvariable=self.progress_var)
        self.progress_label.pack(side=tk.RIGHT, padx=(0, 10))
        
        self.progress_bar = ttk.Progressbar(email_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X, padx=10, pady=(0, 10))
    
    def create_settings_tab(self, parent):
        """Settings configuration tab"""
        settings_frame = ttk.Frame(parent)
        parent.add(settings_frame, text="⚙️ Settings")
        
        # SMTP Settings
        smtp_frame = ttk.LabelFrame(settings_frame, text="📡 SMTP Configuration")
        smtp_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Server
        ttk.Label(smtp_frame, text="SMTP Server:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.smtp_server_var = tk.StringVar()
        ttk.Entry(smtp_frame, textvariable=self.smtp_server_var, width=30).grid(row=0, column=1, padx=5, pady=5)
        
        # Port
        ttk.Label(smtp_frame, text="Port:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.smtp_port_var = tk.StringVar()
        ttk.Entry(smtp_frame, textvariable=self.smtp_port_var, width=30).grid(row=1, column=1, padx=5, pady=5)
        
        # Email
        ttk.Label(smtp_frame, text="Email Address:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.email_address_var = tk.StringVar()
        ttk.Entry(smtp_frame, textvariable=self.email_address_var, width=30).grid(row=2, column=1, padx=5, pady=5)
        
        # Password
        ttk.Label(smtp_frame, text="App Password:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.email_password_var = tk.StringVar()
        password_entry = ttk.Entry(smtp_frame, textvariable=self.email_password_var, width=30, show="*")
        password_entry.grid(row=3, column=1, padx=5, pady=5)
        
        # Sender Name
        ttk.Label(smtp_frame, text="Sender Name:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=5)
        self.sender_name_var = tk.StringVar()
        ttk.Entry(smtp_frame, textvariable=self.sender_name_var, width=30).grid(row=4, column=1, padx=5, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(smtp_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=10)
        
        ttk.Button(button_frame, text="💾 Save Settings", 
                  command=self.save_settings).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="🧪 Test Connection", 
                  command=self.test_connection).pack(side=tk.LEFT)
        
        # Instructions
        instructions_frame = ttk.LabelFrame(settings_frame, text="ℹ️ Setup Instructions")
        instructions_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        instructions = """
1. Create a .env file in the project directory
2. For Gmail:
   - SMTP Server: smtp.gmail.com
   - Port: 587
   - Enable 2FA and create an App Password
3. For Zoho:
   - SMTP Server: smtp.zoho.com (or smtp.zoho.eu)
   - Port: 587
   - Use your regular password or App Password
4. Test the connection before sending emails
        """
        
        instructions_text = tk.Text(instructions_frame, height=10, wrap=tk.WORD, 
                                   font=('Arial', 10), state=tk.DISABLED)
        instructions_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        instructions_text.config(state=tk.NORMAL)
        instructions_text.insert(tk.END, instructions)
        instructions_text.config(state=tk.DISABLED)
    
    def create_results_tab(self, parent):
        """Results and history tab"""
        results_frame = ttk.Frame(parent)
        parent.add(results_frame, text="📊 Results")
        
        # Results text area
        self.results_text = scrolledtext.ScrolledText(
            results_frame, wrap=tk.WORD, font=('Consolas', 10)
        )
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Clear button
        ttk.Button(results_frame, text="🗑️ Clear Results", 
                  command=self.clear_results).pack(pady=(0, 10))
    
    def load_config(self):
        """Load configuration from environment"""
        try:
            self.smtp_server_var.set(config.SMTP_SERVER)
            self.smtp_port_var.set(str(config.SMTP_PORT))
            self.email_address_var.set(config.EMAIL_ADDRESS or "")
            self.email_password_var.set(config.EMAIL_PASSWORD or "")
            self.sender_name_var.set(config.SENDER_NAME)
        except Exception as e:
            self.log_result(f"Warning: Could not load config: {e}")
    
    def clear_placeholder(self, event):
        """Clear placeholder text when user clicks"""
        current_text = self.email_list_text.get(1.0, tk.END).strip()
        if "Paste email addresses here" in current_text:
            self.email_list_text.delete(1.0, tk.END)
    
    def update_email_count(self, event=None):
        """Update email count label"""
        emails = self.get_email_list()
        count = len(emails)
        self.email_count_label.config(text=f"{count} emails")
    
    def get_email_list(self):
        """Extract email list from text area"""
        text = self.email_list_text.get(1.0, tk.END)
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Filter out comments and placeholder text
        emails = []
        for line in lines:
            if not line.startswith('#') and '@' in line and 'Paste email addresses' not in line:
                emails.append(line)
        
        return self.list_manager.validate_emails(emails)
    
    def load_email_file(self):
        """Load emails from a file"""
        file_path = filedialog.askopenfilename(
            title="Select Email List File",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            emails = self.list_manager.load_from_file(file_path)
            if emails:
                self.email_list_text.delete(1.0, tk.END)
                self.email_list_text.insert(tk.END, '\n'.join(emails))
                self.update_email_count()
                self.log_result(f"Loaded {len(emails)} emails from {Path(file_path).name}")
            else:
                messagebox.showerror("Error", "No valid emails found in the file.")
    
    def clear_emails(self):
        """Clear email list"""
        self.email_list_text.delete(1.0, tk.END)
        self.update_email_count()
    
    def validate_emails(self):
        """Validate email addresses"""
        emails = self.get_email_list()
        if emails:
            messagebox.showinfo("Validation Result", f"Found {len(emails)} valid email addresses.")
        else:
            messagebox.showwarning("Validation Result", "No valid email addresses found.")
    
    def save_settings(self):
        """Save settings to .env file"""
        env_content = f"""# Personal GMass Configuration
SMTP_SERVER={self.smtp_server_var.get()}
SMTP_PORT={self.smtp_port_var.get()}
EMAIL_ADDRESS={self.email_address_var.get()}
EMAIL_PASSWORD={self.email_password_var.get()}
SENDER_NAME={self.sender_name_var.get()}
DEFAULT_DELAY=2
MAX_RETRIES=3"""
        
        try:
            with open('.env', 'w') as f:
                f.write(env_content)
            messagebox.showinfo("Success", "Settings saved successfully!\n\nPlease restart the application for changes to take effect.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def test_connection(self):
        """Test SMTP connection"""
        try:
            # Update config temporarily
            config.SMTP_SERVER = self.smtp_server_var.get()
            config.SMTP_PORT = int(self.smtp_port_var.get())
            config.EMAIL_ADDRESS = self.email_address_var.get()
            config.EMAIL_PASSWORD = self.email_password_var.get()
            config.SENDER_NAME = self.sender_name_var.get()
            
            # Test connection
            sender = EmailSender()
            if sender.send_test_email():
                messagebox.showinfo("Success", "Test email sent successfully!\nCheck your inbox.")
                self.log_result("✅ Test email sent successfully")
            else:
                messagebox.showerror("Error", "Failed to send test email.\nCheck your settings and try again.")
                self.log_result("❌ Test email failed")
        except Exception as e:
            messagebox.showerror("Error", f"Connection failed: {e}")
            self.log_result(f"❌ Connection failed: {e}")
    
    def send_emails(self):
        """Send emails to all recipients"""
        if self.is_sending:
            messagebox.showwarning("Warning", "Email sending is already in progress.")
            return
        
        # Validate inputs
        emails = self.get_email_list()
        subject = self.subject_var.get().strip()
        message = self.message_text.get(1.0, tk.END).strip()
        
        if not emails:
            messagebox.showerror("Error", "Please add at least one valid email address.")
            return
        
        if not subject:
            messagebox.showerror("Error", "Please enter a subject.")
            return
        
        if not message:
            messagebox.showerror("Error", "Please enter a message.")
            return
        
        # Confirm sending
        if not messagebox.askyesno(
            "Confirm Send", 
            f"Send email to {len(emails)} recipients?\n\nSubject: {subject}\n\nThis action cannot be undone."
        ):
            return
        
        # Start sending in background thread
        self.is_sending = True
        self.send_button.config(state=tk.DISABLED, text="Sending...")
        self.progress_bar.config(maximum=len(emails), value=0)
        
        threading.Thread(
            target=self._send_emails_thread,
            args=(emails, subject, message),
            daemon=True
        ).start()
    
    def _send_emails_thread(self, emails, subject, message):
        """Send emails in background thread"""
        try:
            # Update config
            config.SMTP_SERVER = self.smtp_server_var.get()
            config.SMTP_PORT = int(self.smtp_port_var.get())
            config.EMAIL_ADDRESS = self.email_address_var.get()
            config.EMAIL_PASSWORD = self.email_password_var.get()
            config.SENDER_NAME = self.sender_name_var.get()
            
            sender = EmailSender()
            delay = int(self.delay_var.get())
            is_html = self.html_var.get()
            
            results = {
                'total': len(emails),
                'sent': 0,
                'failed': 0,
                'failed_emails': []
            }
            
            for i, email in enumerate(emails):
                # Update progress
                self.sending_queue.put(('progress', f"Sending to {email} ({i+1}/{len(emails)})", i))
                
                # Send email
                success = sender.send_single_email(
                    to_email=email,
                    subject=subject,
                    body=message,
                    is_html=is_html
                )
                
                if success:
                    results['sent'] += 1
                    self.sending_queue.put(('log', f"✅ Sent to {email}", None))
                else:
                    results['failed'] += 1
                    results['failed_emails'].append(email)
                    self.sending_queue.put(('log', f"❌ Failed to send to {email}", None))
                
                # Delay between emails (except for the last one)
                if i < len(emails) - 1 and delay > 0:
                    import time
                    time.sleep(delay)
            
            # Send completion message
            self.sending_queue.put(('complete', results, None))
            
        except Exception as e:
            self.sending_queue.put(('error', str(e), None))
    
    def monitor_queue(self):
        """Monitor the sending queue for updates"""
        try:
            while True:
                try:
                    msg_type, data, progress = self.sending_queue.get_nowait()
                    
                    if msg_type == 'progress':
                        self.progress_var.set(data)
                        self.progress_bar.config(value=progress)
                    
                    elif msg_type == 'log':
                        self.log_result(data)
                    
                    elif msg_type == 'complete':
                        self._handle_send_complete(data)
                    
                    elif msg_type == 'error':
                        self._handle_send_error(data)
                    
                except queue.Empty:
                    break
        except:
            pass
        
        # Schedule next check
        self.root.after(100, self.monitor_queue)
    
    def _handle_send_complete(self, results):
        """Handle completion of email sending"""
        self.is_sending = False
        self.send_button.config(state=tk.NORMAL, text="🚀 Send Emails")
        self.progress_var.set("Sending complete")
        self.progress_bar.config(value=results['total'])
        
        # Show results
        message = f"""Sending completed!

Total emails: {results['total']}
Sent successfully: {results['sent']}
Failed: {results['failed']}"""
        
        if results['failed_emails']:
            message += f"\n\nFailed emails:\n" + "\n".join(results['failed_emails'])
        
        messagebox.showinfo("Sending Complete", message)
        self.log_result(f"\n📊 SENDING SUMMARY:")
        self.log_result(f"Total: {results['total']}, Sent: {results['sent']}, Failed: {results['failed']}")
    
    def _handle_send_error(self, error_msg):
        """Handle sending error"""
        self.is_sending = False
        self.send_button.config(state=tk.NORMAL, text="🚀 Send Emails")
        self.progress_var.set("Error occurred")
        
        messagebox.showerror("Sending Error", f"An error occurred while sending emails:\n\n{error_msg}")
        self.log_result(f"❌ ERROR: {error_msg}")
    
    def log_result(self, message):
        """Log a result message"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        self.results_text.insert(tk.END, log_message)
        self.results_text.see(tk.END)
    
    def clear_results(self):
        """Clear results text"""
        self.results_text.delete(1.0, tk.END)

def main():
    """Main function to run the GUI"""
    root = tk.Tk()
    app = EmailGUI(root)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
