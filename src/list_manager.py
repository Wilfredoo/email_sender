"""Email list management for Personal GMass"""

import csv
import re
from pathlib import Path
from typing import List, Optional, Set
from rich.console import Console

console = Console()

class ListManager:
    """Manage email lists"""
    
    def __init__(self):
        self.email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    
    def load_from_file(self, file_path: str) -> List[str]:
        """Load emails from a text or CSV file"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            console.print(f"❌ File not found: {file_path}", style="red")
            return []
        
        emails = []
        
        try:
            if file_path.suffix.lower() == '.csv':
                emails = self._load_from_csv(file_path)
            else:
                emails = self._load_from_text(file_path)
            
            # Validate and clean emails
            valid_emails = self.validate_emails(emails)
            
            console.print(f"✅ Loaded {len(valid_emails)} valid emails from {file_path.name}", style="green")
            
            if len(emails) > len(valid_emails):
                console.print(f"⚠️  Skipped {len(emails) - len(valid_emails)} invalid emails", style="yellow")
            
            return valid_emails
            
        except Exception as e:
            console.print(f"❌ Error loading file {file_path}: {str(e)}", style="red")
            return []
    
    def _load_from_text(self, file_path: Path) -> List[str]:
        """Load emails from a text file (one email per line)"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    
    def _load_from_csv(self, file_path: Path) -> List[str]:
        """Load emails from a CSV file"""
        emails = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            # Try to detect if first row is header
            sample = f.read(1024)
            f.seek(0)
            
            sniffer = csv.Sniffer()
            has_header = sniffer.has_header(sample)
            
            reader = csv.reader(f)
            
            if has_header:
                next(reader)  # Skip header
            
            for row in reader:
                # Look for email-like strings in each column
                for cell in row:
                    if self.is_valid_email(cell.strip()):
                        emails.append(cell.strip())
                        break  # Take first valid email from the row
        
        return emails
    
    def validate_emails(self, emails: List[str]) -> List[str]:
        """Validate and deduplicate email list"""
        valid_emails = []
        seen_emails: Set[str] = set()
        
        for email in emails:
            email = email.strip().lower()
            
            if self.is_valid_email(email) and email not in seen_emails:
                valid_emails.append(email)
                seen_emails.add(email)
        
        return valid_emails
    
    def is_valid_email(self, email: str) -> bool:
        """Check if an email address is valid"""
        return bool(self.email_pattern.match(email))
    
    def save_to_file(self, emails: List[str], file_path: str) -> bool:
        """Save email list to a file"""
        try:
            file_path = Path(file_path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                for email in emails:
                    f.write(f"{email}\n")
            
            console.print(f"✅ Saved {len(emails)} emails to {file_path}", style="green")
            return True
            
        except Exception as e:
            console.print(f"❌ Error saving emails: {str(e)}", style="red")
            return False
    
    def merge_lists(self, *email_lists: List[str]) -> List[str]:
        """Merge multiple email lists and remove duplicates"""
        all_emails = []
        for email_list in email_lists:
            all_emails.extend(email_list)
        
        return self.validate_emails(all_emails)
    
    def filter_emails(self, emails: List[str], exclude_list: List[str]) -> List[str]:
        """Filter out emails that are in the exclude list"""
        exclude_set = {email.lower() for email in exclude_list}
        return [email for email in emails if email.lower() not in exclude_set]
