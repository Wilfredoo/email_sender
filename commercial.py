#!/usr/bin/env python3
"""Mass Email Sender"""

import os
import smtplib
import csv
import io
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, TextAreaField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, Length
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Encryption key for email credentials
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY', Fernet.generate_key())
cipher_suite = Fernet(ENCRYPTION_KEY)

# Database Model - Just users, no campaigns tracking
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    
    # Encrypted email credentials
    smtp_server = db.Column(db.Text)
    smtp_port = db.Column(db.Integer)
    email_address = db.Column(db.Text)
    email_password = db.Column(db.Text)
    sender_name = db.Column(db.String(100))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Simple Forms
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])

# Helper functions
def encrypt_data(data):
    if data:
        return cipher_suite.encrypt(data.encode()).decode()
    return None

def decrypt_data(encrypted_data):
    if encrypted_data:
        return cipher_suite.decrypt(encrypted_data.encode()).decode()
    return None

def get_user_email_config(user):
    if not all([user.smtp_server, user.email_address, user.email_password]):
        return None
    
    return {
        'smtp_server': decrypt_data(user.smtp_server),
        'smtp_port': user.smtp_port,
        'email_address': decrypt_data(user.email_address),
        'email_password': decrypt_data(user.email_password),
        'sender_name': user.sender_name or 'Email Sender'
    }

class SimpleEmailSender:
    def __init__(self, config):
        self.config = config
    
    def replace_variables(self, text, variables):
        """Replace template variables like {team}, {email} in text"""
        for key, value in variables.items():
            text = text.replace(f"{{{key}}}", value)
        return text
    
    def send_email(self, to_email, subject, message, variables=None):
        try:
            print(f"🔄 Sending to: {to_email}")
            
            # Replace variables in subject and message if provided
            if variables:
                subject = self.replace_variables(subject, variables)
                message = self.replace_variables(message, variables)
            
            msg = MIMEMultipart()
            msg['From'] = f"{self.config['sender_name']} <{self.config['email_address']}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(message, 'plain'))
            
            with smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port']) as server:
                server.starttls()
                server.login(self.config['email_address'], self.config['email_password'])
                server.send_message(msg)
            
            print(f"✅ Sent to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Failed to send to {to_email}: {e}")
            return False

# Routes - Keep it simple!
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('send_emails'))
    return redirect(url_for('auth'))

@app.route('/auth', methods=['GET', 'POST'])
def auth():
    """Single page for both login and register"""
    login_form = LoginForm()
    register_form = RegisterForm()
    
    # Handle login
    if 'login' in request.form and login_form.validate():
        user = User.query.filter_by(email=login_form.email.data).first()
        if user and check_password_hash(user.password_hash, login_form.password.data):
            login_user(user)
            return redirect(url_for('send_emails'))
        flash('Invalid email or password')
    
    # Handle register
    if 'register' in request.form and register_form.validate():
        if User.query.filter_by(email=register_form.email.data).first():
            flash('Email already registered')
        elif User.query.filter_by(username=register_form.username.data).first():
            flash('Username already taken')
        else:
            user = User(
                username=register_form.username.data,
                email=register_form.email.data,
                password_hash=generate_password_hash(register_form.password.data)
            )
            db.session.add(user)
            db.session.commit()
            login_user(user)
            return redirect(url_for('setup_email'))
    
    return render_template('auth.html', login_form=login_form, register_form=register_form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth'))

@app.route('/setup-email', methods=['GET', 'POST'])
@login_required
def setup_email():
    """Simple email setup"""
    if request.method == 'POST':
        data = request.form
        current_user.smtp_server = encrypt_data(data.get('smtp_server', 'smtp.gmail.com'))
        current_user.smtp_port = int(data.get('smtp_port', 587))
        current_user.email_address = encrypt_data(data['email_address'])
        current_user.email_password = encrypt_data(data['email_password'])
        current_user.sender_name = data.get('sender_name', current_user.username)
        
        db.session.commit()
        flash('Email settings saved!')
        return redirect(url_for('send_emails'))
    
    return render_template('setup_email.html')

@app.route('/send-emails')
@login_required
def send_emails():
    """Main email sender page - just like the simple version"""
    # Check if user has email config
    email_config = get_user_email_config(current_user)
    if not email_config:
        return redirect(url_for('setup_email'))
    
    return render_template('send_emails.html')

@app.route('/send', methods=['POST'])
@login_required
def send():
    try:
        # Check email config
        email_config = get_user_email_config(current_user)
        if not email_config:
            return jsonify({'success': False, 'error': 'Please setup your email first'})
        
        print("\n🚀 SEND REQUEST RECEIVED")
        data = request.json
        
        subject = data['subject']
        message = data['message']
        
        # Handle different input formats
        if 'csv_data' in data and data['csv_data']:
            # CSV data with variables
            recipients = data['csv_data']
            print(f"📧 User: {current_user.username}")
            print(f"📋 Number of recipients: {len(recipients)}")
            
            sender = SimpleEmailSender(email_config)
            sent = 0
            failed = []
            
            for i, recipient in enumerate(recipients, 1):
                email = recipient.get('email', '').strip()
                if not email:
                    continue
                    
                print(f"\n📧 [{i}/{len(recipients)}] Processing: {email}")
                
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
            # Simple email list (backward compatibility)
            emails = data['emails']
            print(f"📧 User: {current_user.username}")
            print(f"📋 Number of emails: {len(emails)}")
            
            sender = SimpleEmailSender(email_config)
            sent = 0
            failed = []
            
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
    with app.app_context():
        db.create_all()
        print("🚀 Simple Email Sender with Authentication starting...")
        print("👤 Multi-user support enabled")
        print("🌐 Open your browser: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)