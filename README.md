# Personal GMass - Email Mass Sender

A powerful Python-based email mass sender inspired by GMass, designed to help you compose, manage, and send bulk emails efficiently.

## 🚀 Features

- **Email Composition**: Write rich text and HTML emails with template support
- **List Management**: Import and manage email lists from files or manual entry
- **Bulk Sending**: Send personalized emails to multiple recipients
- **Smart Delays**: Configurable delays between sends to avoid rate limiting
- **Templates**: Jinja2 template support for personalized emails
- **Tracking**: Monitor send status and failures
- **SMTP Support**: Works with any SMTP provider (Gmail, Zoho, etc.)

## 📋 Requirements

- Python 3.7+
- SMTP email account (Gmail, Zoho, etc.)
- App-specific password for your email provider

## 🛠️ Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd personal_gmass
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your email credentials
```

## 🔧 Configuration

Create a `.env` file with your email credentials:

```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_ADDRESS=your.email@gmail.com
EMAIL_PASSWORD=your_app_password
```

## 💻 Usage

### Basic Usage

```bash
# Send emails from a file
python gmass.py send --emails emails.txt --subject "Hello" --template basic.txt

# Interactive mode
python gmass.py interactive

# Test email
python gmass.py test
```

### Email List Format

Create a text file with one email per line:
```
john@example.com
jane@example.com
contact@company.com
```

### Templates

Use Jinja2 templates for personalized emails:
```html
Hello {{ name }},

This is a personalized email for you.

Best regards,
{{ sender_name }}
```

## 📁 Project Structure

```
personal_gmass/
├── gmass.py              # Main CLI application
├── src/
│   ├── __init__.py
│   ├── email_sender.py   # Core email sending logic
│   ├── list_manager.py   # Email list management
│   ├── template_engine.py # Template processing
│   └── config.py         # Configuration management
├── templates/            # Email templates
├── lists/               # Email lists storage
├── requirements.txt     # Dependencies
├── .env.example         # Environment template
└── README.md           # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## ⚠️ Disclaimer

Please use this tool responsibly and in compliance with:
- Email service provider terms of service
- Anti-spam laws and regulations
- GDPR and privacy regulations

Always obtain proper consent before sending marketing emails.# email_sender
