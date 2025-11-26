#!/usr/bin/env python3
"""Personal GMass - CLI Email Mass Sender"""

import sys
import logging
from pathlib import Path
from typing import Optional, List

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table

from src.email_sender import EmailSender
from src.list_manager import ListManager
from src.template_engine import TemplateEngine
from src.config import config

console = Console()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOGS_DIR / 'gmass.log'),
        logging.StreamHandler()
    ]
)

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Personal GMass - Email Mass Sender
    
    A powerful tool for composing and sending bulk emails.
    """
    console.print(Panel.fit(
        "[bold blue]Personal GMass[/bold blue]\n[dim]Email Mass Sender v1.0.0[/dim]",
        border_style="blue"
    ))

@cli.command()
@click.option('--emails', '-e', required=True, help='Path to email list file')
@click.option('--subject', '-s', required=True, help='Email subject')
@click.option('--template', '-t', help='Template file path')
@click.option('--body', '-b', help='Email body text')
@click.option('--delay', '-d', default=2, help='Delay between emails (seconds)')
@click.option('--html', is_flag=True, help='Send as HTML email')
def send(emails: str, subject: str, template: Optional[str], body: Optional[str], delay: int, html: bool):
    """Send bulk emails to a list of recipients"""
    
    # Initialize components
    email_sender = EmailSender()
    list_manager = ListManager()
    template_engine = TemplateEngine()
    
    # Load email list
    email_list = list_manager.load_from_file(emails)
    if not email_list:
        console.print("❌ No valid emails found", style="red")
        sys.exit(1)
    
    # Prepare email content
    if template:
        if not body:
            body = template_engine.load_template_file(template)
        # Render template if it contains variables
        body = template_engine.render_template(body)
    elif not body:
        console.print("❌ Either --template or --body is required", style="red")
        sys.exit(1)
    
    # Show preview
    console.print(Panel(
        f"[bold]Subject:[/bold] {subject}\n\n{body[:200]}{'...' if len(body) > 200 else ''}",
        title="Email Preview",
        border_style="cyan"
    ))
    
    # Confirm sending
    if not Confirm.ask(f"Send to {len(email_list)} recipients?"):
        console.print("Cancelled", style="yellow")
        return
    
    # Send emails
    results = email_sender.send_bulk_emails(
        email_list=email_list,
        subject=subject,
        body=body,
        delay=delay,
        is_html=html
    )
    
    # Show results
    _show_results(results)

@cli.command()
def test():
    """Send a test email to verify configuration"""
    email_sender = EmailSender()
    email_sender.send_test_email()

@cli.command()
def interactive():
    """Interactive mode for composing and sending emails"""
    console.print("[bold cyan]Interactive Email Composer[/bold cyan]\n")
    
    # Initialize components
    email_sender = EmailSender()
    list_manager = ListManager()
    template_engine = TemplateEngine()
    
    # Get email list
    email_file = Prompt.ask("Email list file path")
    email_list = list_manager.load_from_file(email_file)
    
    if not email_list:
        console.print("❌ No valid emails found", style="red")
        return
    
    # Get email details
    subject = Prompt.ask("Email subject")
    
    # Choose between template or manual entry
    templates = template_engine.list_templates()
    if templates:
        use_template = Confirm.ask("Use a template?")
        if use_template:
            # Show available templates
            table = Table("#", "Template", title="Available Templates")
            for i, template in enumerate(templates, 1):
                table.add_row(str(i), template)
            console.print(table)
            
            template_idx = int(Prompt.ask("Select template number")) - 1
            if 0 <= template_idx < len(templates):
                template_content = template_engine.load_template_file(templates[template_idx])
                body = template_engine.render_template(template_content)
            else:
                console.print("Invalid selection", style="red")
                return
        else:
            body = Prompt.ask("Email body")
    else:
        body = Prompt.ask("Email body")
    
    # Options
    delay = int(Prompt.ask("Delay between emails (seconds)", default="2"))
    is_html = Confirm.ask("Send as HTML?")
    
    # Preview and confirm
    console.print(Panel(
        f"[bold]To:[/bold] {len(email_list)} recipients\n"
        f"[bold]Subject:[/bold] {subject}\n\n"
        f"{body[:200]}{'...' if len(body) > 200 else ''}",
        title="Email Preview",
        border_style="cyan"
    ))
    
    if Confirm.ask("Send emails?"):
        results = email_sender.send_bulk_emails(
            email_list=email_list,
            subject=subject,
            body=body,
            delay=delay,
            is_html=is_html
        )
        _show_results(results)

@cli.command()
@click.argument('file_path')
def validate(file_path: str):
    """Validate an email list file"""
    list_manager = ListManager()
    emails = list_manager.load_from_file(file_path)
    
    if emails:
        console.print(f"✅ Found {len(emails)} valid emails", style="green")
        
        # Show first few emails as preview
        if len(emails) <= 10:
            for email in emails:
                console.print(f"  ✓ {email}")
        else:
            for email in emails[:5]:
                console.print(f"  ✓ {email}")
            console.print(f"  ... and {len(emails) - 5} more")
    else:
        console.print("❌ No valid emails found", style="red")

@cli.command()
def templates():
    """Manage email templates"""
    template_engine = TemplateEngine()
    templates = template_engine.list_templates()
    
    if not templates:
        console.print("No templates found", style="yellow")
        console.print(f"Create templates in: {config.TEMPLATES_DIR}")
        return
    
    table = Table("Template", "Variables", title="Available Templates")
    
    for template in templates:
        content = template_engine.load_template_file(template)
        variables = template_engine.extract_variables(content)
        variables_str = ", ".join(variables) if variables else "None"
        table.add_row(template, variables_str)
    
    console.print(table)

def _show_results(results):
    """Display email sending results"""
    console.print("\n[bold]Sending Results[/bold]")
    console.print(f"Total emails: {results['total']}")
    console.print(f"[green]Sent: {results['sent']}[/green]")
    console.print(f"[red]Failed: {results['failed']}[/red]")
    
    if results['failed_emails']:
        console.print("\n[red]Failed emails:[/red]")
        for email in results['failed_emails']:
            console.print(f"  ❌ {email}")

if __name__ == "__main__":
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        logging.exception("Unhandled exception")
