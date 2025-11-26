#!/usr/bin/env python3
"""Personal GMass - Web UI Email Sender"""

import os
import threading
import time
from pathlib import Path
from datetime import datetime

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename

from src.email_sender import EmailSender
from src.config import config
from src.list_manager import ListManager

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

# Global variables for progress tracking
sending_progress = {
    'is_sending': False,
    'current_email': '',
    'sent_count': 0,
    'total_count': 0,
    'failed_emails': [],
    'log_messages': []
}

@app.route('/')
def index():
    """Main page for sending emails"""
    return render_template('index.html')

@app.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html', config=config)

@app.route('/send_email', methods=['POST'])
def send_email():
    """Handle email sending"""
    try:
        # Get form data
        email_list_text = request.form.get('email_list', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        delay = int(request.form.get('delay', 2))
        is_html = 'html' in request.form
        
        # Validate inputs
        if not email_list_text:
            return jsonify({'success': False, 'error': 'Please enter email addresses'})
        
        if not subject:
            return jsonify({'success': False, 'error': 'Please enter a subject'})
        
        if not message:
            return jsonify({'success': False, 'error': 'Please enter a message'})
        
        # Parse email list
        list_manager = ListManager()
        lines = [line.strip() for line in email_list_text.split('\\n') if line.strip()]
        emails = [line for line in lines if not line.startswith('#') and '@' in line]
        valid_emails = list_manager.validate_emails(emails)
        
        if not valid_emails:
            return jsonify({'success': False, 'error': 'No valid email addresses found'})
        
        # Start sending in background thread
        if not sending_progress['is_sending']:
            thread = threading.Thread(
                target=send_emails_background,
                args=(valid_emails, subject, message, delay, is_html),
                daemon=True
            )
            thread.start()
            
            return jsonify({
                'success': True, 
                'message': f'Started sending to {len(valid_emails)} recipients'
            })
        else:
            return jsonify({'success': False, 'error': 'Email sending already in progress'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/progress')
def get_progress():
    """Get sending progress"""
    return jsonify(sending_progress)

@app.route('/test_email', methods=['POST'])
def test_email():
    """Send test email"""
    try:
        email_sender = EmailSender()
        success = email_sender.send_test_email()
        
        if success:
            return jsonify({'success': True, 'message': 'Test email sent successfully!'})
        else:
            return jsonify({'success': False, 'error': 'Failed to send test email'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/save_settings', methods=['POST'])
def save_settings():
    """Save settings"""
    try:
        smtp_server = request.form.get('smtp_server', '')
        smtp_port = request.form.get('smtp_port', '')
        email_address = request.form.get('email_address', '')
        email_password = request.form.get('email_password', '')
        sender_name = request.form.get('sender_name', '')
        
        env_content = f'''# Personal GMass Configuration
SMTP_SERVER={smtp_server}
SMTP_PORT={smtp_port}
EMAIL_ADDRESS={email_address}
EMAIL_PASSWORD={email_password}
SENDER_NAME={sender_name}
DEFAULT_DELAY=2
MAX_RETRIES=3'''
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        flash('Settings saved successfully! Please restart the application.', 'success')
        return redirect(url_for('settings'))
        
    except Exception as e:
        flash(f'Error saving settings: {e}', 'error')
        return redirect(url_for('settings'))

@app.route('/upload_emails', methods=['POST'])
def upload_emails():
    """Upload email list file"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file selected'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        # Save file temporarily
        filename = secure_filename(file.filename)
        temp_path = Path('temp_uploads') / filename
        temp_path.parent.mkdir(exist_ok=True)
        file.save(temp_path)
        
        # Load emails
        list_manager = ListManager()
        emails = list_manager.load_from_file(str(temp_path))
        
        # Clean up temp file
        temp_path.unlink()
        
        if emails:
            return jsonify({
                'success': True, 
                'emails': '\\n'.join(emails),
                'count': len(emails)
            })
        else:
            return jsonify({'success': False, 'error': 'No valid emails found in file'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

def send_emails_background(emails, subject, message, delay, is_html):
    """Send emails in background thread"""
    global sending_progress
    
    try:
        # Initialize progress
        sending_progress.update({
            'is_sending': True,
            'current_email': '',
            'sent_count': 0,
            'total_count': len(emails),
            'failed_emails': [],
            'log_messages': []
        })
        
        email_sender = EmailSender()
        
        for i, email in enumerate(emails):
            sending_progress['current_email'] = email
            
            # Send email
            success = email_sender.send_single_email(
                to_email=email,
                subject=subject,
                body=message,
                is_html=is_html
            )
            
            if success:
                sending_progress['sent_count'] += 1
                sending_progress['log_messages'].append(f"✅ Sent to {email}")
            else:
                sending_progress['failed_emails'].append(email)
                sending_progress['log_messages'].append(f"❌ Failed to send to {email}")
            
            # Delay between emails (except for the last one)
            if i < len(emails) - 1 and delay > 0:
                time.sleep(delay)
        
        # Mark as complete
        sending_progress['is_sending'] = False
        sending_progress['current_email'] = 'Complete'
        
    except Exception as e:
        sending_progress['is_sending'] = False
        sending_progress['current_email'] = f'Error: {e}'
        sending_progress['log_messages'].append(f"❌ ERROR: {e}")

if __name__ == '__main__':
    # Create templates directory
    templates_dir = Path('web_templates')
    templates_dir.mkdir(exist_ok=True)
    
    # Set Flask template folder
    app.template_folder = str(templates_dir)
    
    print("🚀 Personal GMass Web UI starting...")
    print("📧 Open your browser and go to: http://localhost:5000")
    print("⏹️  Press Ctrl+C to stop")
    
    app.run(debug=True, host='0.0.0.0', port=5000)