#!/usr/bin/env python3
"""Simple Email Sender"""

import os
import smtplib
import csv
import io
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

app = Flask(__name__)

class SimpleEmailSender:
    def __init__(self, config):
        self.config = config
    
    def replace_variables(self, text, variables):
        """Replace template variables like {team}, {email} in text - case insensitive"""
        for key, value in variables.items():
            # Try both original case and lowercase
            text = text.replace(f"{{{key}}}", value)
            text = text.replace(f"{{{key.lower()}}}", value)
        return text
    
    def send_email(self, to_email, subject, message, variables=None):
        try:
            print(f"🔄 Sending to: {to_email}")
            
            # Replace variables in subject and message if provided
            if variables:
                subject = self.replace_variables(subject, variables)
                message = self.replace_variables(message, variables)
            
            msg = MIMEMultipart('alternative')
            
            # Set headers to improve deliverability
            msg['From'] = f"{self.config['sender_name']} <{self.config['email_address']}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            msg['Reply-To'] = self.config['email_address']
            
            # Add headers to reduce spam likelihood
            msg['X-Mailer'] = 'Professional Email Client 1.0'
            msg['X-Priority'] = '3'
            msg['Message-ID'] = f"<{int(time.time() * 1000)}@{self.config['email_address'].split('@')[1]}>"
            
            # Create both plain text and HTML versions
            text_part = MIMEText(message, 'plain', 'utf-8')
            html_message = message.replace('\n', '<br>\n')
            html_part = MIMEText(f'<html><body style="font-family: Arial, sans-serif; line-height: 1.6;">{html_message}</body></html>', 'html', 'utf-8')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            with smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port']) as server:
                server.starttls()
                server.login(self.config['email_address'], self.config['email_password'])
                server.send_message(msg)
            
            print(f"✅ Sent to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Failed to send to {to_email}: {e}")
            return False

# Global email config
email_config = {
    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    'smtp_port': int(os.getenv('SMTP_PORT', '587')),
    'email_address': os.getenv('EMAIL_ADDRESS'),
    'email_password': os.getenv('EMAIL_PASSWORD'),
    'sender_name': os.getenv('SENDER_NAME', 'Email Sender')
}

@app.route('/')
def index():
    # Check if email config is set
    if not email_config['email_address'] or not email_config['email_password']:
        return render_template('setup.html')
    return render_template('sender.html')

@app.route('/setup', methods=['POST'])
def setup():
    data = request.form
    email_config.update({
        'smtp_server': data.get('smtp_server', 'smtp.gmail.com'),
        'smtp_port': int(data.get('smtp_port', 587)),
        'email_address': data['email_address'],
        'email_password': data['email_password'],
        'sender_name': data.get('sender_name', 'Email Sender')
    })
    
    # Save to .env file for persistence
    env_content = f"""SMTP_SERVER={email_config['smtp_server']}
SMTP_PORT={email_config['smtp_port']}
EMAIL_ADDRESS={email_config['email_address']}
EMAIL_PASSWORD={email_config['email_password']}
SENDER_NAME={email_config['sender_name']}"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    return jsonify({'success': True, 'message': 'Email settings saved!'})

@app.route('/send', methods=['POST'])
def send():
    try:
        if not email_config['email_address'] or not email_config['email_password']:
            return jsonify({'success': False, 'error': 'Please setup your email first'})
        
        print("\n🚀 SEND REQUEST RECEIVED")
        data = request.json
        
        subject = data['subject']
        message = data['message']
        
        sender = SimpleEmailSender(email_config)
        sent = 0
        failed = []
        
        # Handle different input formats
        if 'csv_data' in data and data['csv_data']:
            # CSV data with variables
            recipients = data['csv_data']
            print(f"📋 Number of recipients: {len(recipients)}")
            
            # Send test email first (first recipient) - only if NOT continuing
            if recipients and not data.get('test_continue'):
                first_recipient = recipients[0]
                test_email = first_recipient.get('email', '').strip()
                
                if test_email:
                    print(f"\n🧪 SENDING TEST EMAIL to: {test_email}")
                    
                    # Create variables for template replacement
                    test_variables = {
                        'email': test_email,
                        **first_recipient  # Include all CSV columns as variables
                    }
                    
                    if sender.send_email(test_email, subject, message, test_variables):
                        sent += 1
                        print(f"✅ Test email sent successfully!")
                        
                        # Ask user to continue with remaining emails
                        remaining_count = len(recipients) - 1
                        if remaining_count > 0:
                            return jsonify({
                                'success': True, 
                                'test_sent': True,
                                'remaining': remaining_count,
                                'message': f'Test email sent to {test_email}. Ready to send {remaining_count} more emails?'
                            })
                    else:
                        failed.append(test_email)
                        return jsonify({'success': False, 'error': f'Test email failed to send to {test_email}'})
            
            # Send batch emails (when test_continue is True, start from index 1)
            if data.get('test_continue'):
                print(f"\n📤 CONTINUING WITH BATCH - Starting from recipient 2")
                start_index = 1  # Skip the first recipient (already sent as test)
            else:
                print(f"\n📤 SENDING ALL EMAILS")
                start_index = 0  # Send to all recipients
            
            for i, recipient in enumerate(recipients[start_index:]):
                actual_index = start_index + i
                email = recipient.get('email', '').strip()
                if not email:
                    continue
                    
                print(f"\n📧 [{actual_index + 1}/{len(recipients)}] Processing: {email}")
                
                # Create variables for template replacement
                variables = {
                    'email': email,
                    **recipient  # Include all CSV columns as variables
                }
                
                if sender.send_email(email, subject, message, variables):
                    sent += 1
                    time.sleep(1)
                else:
                    failed.append(email)
        
        else:
            # Simple email list
            emails = data['emails']
            print(f"📋 Number of emails: {len(emails)}")
            
            for i, email in enumerate(emails, 1):
                email = email.strip()
                print(f"\n📧 [{i}/{len(emails)}] Processing: {email}")
                
                if sender.send_email(email, subject, message):
                    sent += 1
                    time.sleep(1)
                else:
                    failed.append(email)
        
        result_msg = f"Sent {sent} emails successfully"
        if failed:
            result_msg += f". Failed: {len(failed)}"
        
        return jsonify({'success': True, 'message': result_msg})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("🚀 Simple Email Sender with Personalization starting...")
    print("📧 No registration needed - just setup and send!")
    print("🌐 Open your browser: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)