"""Email sending functionality for Personal GMass"""

import smtplib
import time
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import List, Optional, Dict, Any
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import config

console = Console()
logger = logging.getLogger(__name__)

class EmailSender:
    """Core email sending functionality"""
    
    def __init__(self):
        self.smtp_server = config.SMTP_SERVER
        self.smtp_port = config.SMTP_PORT
        self.email_address = config.EMAIL_ADDRESS
        self.email_password = config.EMAIL_PASSWORD
        self.sender_name = config.SENDER_NAME
        
        # Validate configuration
        config.validate()
    
    def send_single_email(self, 
                         to_email: str, 
                         subject: str, 
                         body: str, 
                         is_html: bool = False,
                         attachments: Optional[List[str]] = None) -> bool:
        """Send a single email"""
        try:
            msg = MIMEMultipart()
            msg['From'] = f"{self.sender_name} <{self.email_address}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Attach body
            body_type = 'html' if is_html else 'plain'
            msg.attach(MIMEText(body, body_type))
            
            # Handle attachments
            if attachments:
                for file_path in attachments:
                    self._attach_file(msg, file_path)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_address, self.email_password)
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def send_bulk_emails(self, 
                        email_list: List[str], 
                        subject: str, 
                        body: str, 
                        delay: int = None,
                        is_html: bool = False,
                        attachments: Optional[List[str]] = None) -> Dict[str, Any]:
        """Send emails to multiple recipients"""
        if delay is None:
            delay = config.DEFAULT_DELAY
        
        results = {
            'total': len(email_list),
            'sent': 0,
            'failed': 0,
            'failed_emails': [],
            'sent_emails': []
        }
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Sending emails...", total=len(email_list))
            
            for i, email in enumerate(email_list, 1):
                progress.update(task, description=f"Sending to {email} ({i}/{len(email_list)})")
                
                success = self.send_single_email(
                    to_email=email,
                    subject=subject,
                    body=body,
                    is_html=is_html,
                    attachments=attachments
                )
                
                if success:
                    results['sent'] += 1
                    results['sent_emails'].append(email)
                    console.print(f"✅ Sent to {email}", style="green")
                else:
                    results['failed'] += 1
                    results['failed_emails'].append(email)
                    console.print(f"❌ Failed to send to {email}", style="red")
                
                progress.advance(task)
                
                # Delay between emails (except for the last one)
                if i < len(email_list) and delay > 0:
                    time.sleep(delay)
        
        return results
    
    def send_test_email(self) -> bool:
        """Send a test email to the sender's own address"""
        test_subject = "Personal GMass Test Email"
        test_body = f"""Hello {self.sender_name},

This is a test email from Personal GMass to verify your email configuration is working correctly.

If you receive this email, your setup is complete!

Best regards,
Personal GMass"""
        
        console.print(f"Sending test email to {self.email_address}...", style="cyan")
        
        success = self.send_single_email(
            to_email=self.email_address,
            subject=test_subject,
            body=test_body
        )
        
        if success:
            console.print("✅ Test email sent successfully!", style="green")
        else:
            console.print("❌ Test email failed!", style="red")
        
        return success
    
    def _attach_file(self, msg: MIMEMultipart, file_path: str) -> None:
        """Attach a file to the email message"""
        try:
            with open(file_path, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
            
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {Path(file_path).name}'
            )
            msg.attach(part)
            
        except Exception as e:
            logger.warning(f"Failed to attach file {file_path}: {str(e)}")
