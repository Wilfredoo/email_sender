#!/usr/bin/env python3
"""Simple Email Sender - Just the basics"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, jsonify
import time
import threading
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Simple email sender class
class SimpleEmailSender:
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.email_address = os.getenv('EMAIL_ADDRESS')
        self.email_password = os.getenv('EMAIL_PASSWORD')
        self.sender_name = os.getenv('SENDER_NAME', 'Email Sender')
        
        if not self.email_address or not self.email_password:
            print("❌ ERROR: Please edit the .env file with your email credentials!")
            print("   EMAIL_ADDRESS and EMAIL_PASSWORD are required")
            exit(1)
    
    def send_email(self, to_email, subject, message):
        try:
            print(f"🔄 Attempting to send to: {to_email}")
            print(f"📧 SMTP Server: {self.smtp_server}:{self.smtp_port}")
            print(f"👤 From: {self.email_address}")
            
            msg = MIMEMultipart()
            msg['From'] = f"{self.sender_name} <{self.email_address}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(message, 'plain'))
            
            print(f"📨 Connecting to SMTP server...")
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                print(f"🔐 Starting TLS...")
                server.starttls()
                print(f"🔑 Logging in...")
                server.login(self.email_address, self.email_password)
                print(f"📤 Sending message...")
                server.send_message(msg)
            print(f"✅ Successfully sent to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Failed to send to {to_email}: {e}")
            return False

# Global variables
sender = SimpleEmailSender()
sending_status = {"is_sending": False, "progress": ""}

@app.route('/')
def home():
    return '''
<!DOCTYPE html>
<html>
<head>
    <title>Simple Email Sender</title>
    <style>
        body { 
            font-family: Arial, sans-serif; 
            max-width: 600px; 
            margin: 50px auto; 
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 { color: #333; text-align: center; }
        label { display: block; margin-top: 20px; margin-bottom: 5px; font-weight: bold; }
        textarea, input { 
            width: 100%; 
            padding: 10px; 
            border: 1px solid #ddd; 
            border-radius: 5px; 
            font-size: 14px;
        }
        button { 
            background: #4CAF50; 
            color: white; 
            padding: 15px 30px; 
            border: none; 
            border-radius: 5px; 
            font-size: 16px; 
            cursor: pointer; 
            margin-top: 20px;
            width: 100%;
        }
        button:hover { background: #45a049; }
        button:disabled { background: #cccccc; cursor: not-allowed; }
        #status { 
            margin-top: 20px; 
            padding: 10px; 
            border-radius: 5px; 
            display: none; 
        }
        .success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .info { background: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📧 Simple Email Sender</h1>
        
        <form id="emailForm" onsubmit="sendEmails(event)">
            <label for="emails">Email Addresses (one per line):</label>
            <textarea id="emails" rows="8" placeholder="john@example.com
jane@example.com
contact@company.com" required></textarea>
            
            <label for="subject">Subject:</label>
            <input type="text" id="subject" placeholder="Your email subject" required>
            
            <label for="message">Message:</label>
            <textarea id="message" rows="10" placeholder="Write your email message here..." required></textarea>
            
            <button type="submit" id="sendBtn">🚀 Send Emails</button>
        </form>
        
        <div id="status"></div>
    </div>

    <script>
        function sendEmails(event) {
            event.preventDefault();
            
            console.log('🚀 Send button clicked');
            
            const emails = document.getElementById('emails').value.trim();
            const subject = document.getElementById('subject').value.trim();
            const message = document.getElementById('message').value.trim();
            
            console.log('📝 Form data:', { emails, subject, message });
            
            if (!emails || !subject || !message) {
                console.log('❌ Missing fields');
                showStatus('Please fill in all fields', 'error');
                return;
            }
            
            const emailList = emails.split('\\n').filter(email => email.trim().includes('@'));
            console.log('📧 Email list:', emailList);
            
            if (emailList.length === 0) {
                console.log('❌ No valid emails found');
                showStatus('No valid email addresses found', 'error');
                return;
            }
            
            // Disable button
            const sendBtn = document.getElementById('sendBtn');
            sendBtn.disabled = true;
            sendBtn.textContent = 'Sending...';
            
            showStatus(`Starting to send to ${emailList.length} recipients...`, 'info');
            
            console.log('📤 Sending request to server...');
            
            // Send request
            fetch('/send', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    emails: emailList,
                    subject: subject,
                    message: message
                })
            })
            .then(response => {
                console.log('📥 Response received:', response);
                return response.json();
            })
            .then(data => {
                console.log('📊 Response data:', data);
                if (data.success) {
                    showStatus(data.message, 'success');
                } else {
                    showStatus('Error: ' + data.error, 'error');
                }
            })
            .catch(error => {
                console.error('💥 Network error:', error);
                showStatus('Error: ' + error, 'error');
            })
            .finally(() => {
                console.log('🏁 Request completed');
                sendBtn.disabled = false;
                sendBtn.textContent = '🚀 Send Emails';
            });
        }
        
        function showStatus(message, type) {
            const status = document.getElementById('status');
            status.textContent = message;
            status.className = type;
            status.style.display = 'block';
            
            if (type === 'success') {
                setTimeout(() => status.style.display = 'none', 5000);
            }
        }
    </script>
</body>
</html>
    '''

@app.route('/send', methods=['POST'])
def send():
    try:
        print("\n🚀 SEND REQUEST RECEIVED")
        data = request.json
        print(f"📥 Request data: {data}")
        
        emails = data['emails']
        subject = data['subject']
        message = data['message']
        
        print(f"📋 Number of emails: {len(emails)}")
        print(f"📝 Subject: {subject}")
        print(f"✉️ Message length: {len(message)} chars")
        
        # Send emails immediately (no background thread)
        sent = 0
        failed = []
        
        for i, email in enumerate(emails, 1):
            email = email.strip()
            print(f"\n📧 [{i}/{len(emails)}] Processing: {email}")
            
            if sender.send_email(email, subject, message):
                sent += 1
                print(f"✅ [{i}/{len(emails)}] Sent successfully to {email}")
                time.sleep(1)  # 1 second delay
            else:
                failed.append(email)
                print(f"❌ [{i}/{len(emails)}] Failed to send to {email}")
        
        result_msg = f"Sent {sent}/{len(emails)} emails successfully"
        if failed:
            result_msg += f". Failed: {', '.join(failed)}"
        
        print(f"\n🎉 FINAL RESULT: {result_msg}")
        
        return jsonify({
            'success': True,
            'message': result_msg
        })
        
    except Exception as e:
        error_msg = f"Server error: {str(e)}"
        print(f"💥 ERROR: {error_msg}")
        return jsonify({
            'success': False,
            'error': error_msg
        })

if __name__ == '__main__':
    print("🚀 Simple Email Sender starting...")
    print("📧 IMPORTANT: Edit the .env file with your email credentials first!")
    print("   - Set EMAIL_ADDRESS and EMAIL_PASSWORD")
    print("📧 Then open: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)