"""Template processing for Personal GMass"""

import re
from pathlib import Path
from typing import Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template
from rich.console import Console

from .config import config

console = Console()

class TemplateEngine:
    """Handle email template processing"""
    
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(config.TEMPLATES_DIR),
            autoescape=False  # We want to allow HTML
        )
    
    def render_template(self, 
                       template_content: str, 
                       variables: Optional[Dict[str, Any]] = None) -> str:
        """Render a template string with variables"""
        if variables is None:
            variables = {}
        
        # Add default variables
        default_vars = {
            'sender_name': config.SENDER_NAME,
            'sender_email': config.EMAIL_ADDRESS
        }
        variables = {**default_vars, **variables}
        
        try:
            template = Template(template_content)
            return template.render(**variables)
        except Exception as e:
            console.print(f"❌ Template rendering error: {str(e)}", style="red")
            return template_content
    
    def render_template_file(self, 
                            template_file: str, 
                            variables: Optional[Dict[str, Any]] = None) -> str:
        """Render a template file with variables"""
        try:
            template = self.env.get_template(template_file)
            
            if variables is None:
                variables = {}
            
            # Add default variables
            default_vars = {
                'sender_name': config.SENDER_NAME,
                'sender_email': config.EMAIL_ADDRESS
            }
            variables = {**default_vars, **variables}
            
            return template.render(**variables)
            
        except Exception as e:
            console.print(f"❌ Error rendering template file {template_file}: {str(e)}", style="red")
            return ""
    
    def load_template_file(self, file_path: str) -> str:
        """Load template content from a file"""
        try:
            file_path = Path(file_path)
            
            # If it's just a filename, look in templates directory
            if not file_path.is_absolute() and file_path.parent == Path('.'):
                file_path = config.TEMPLATES_DIR / file_path
            
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
                
        except Exception as e:
            console.print(f"❌ Error loading template file {file_path}: {str(e)}", style="red")
            return ""
    
    def save_template(self, content: str, filename: str) -> bool:
        """Save template content to a file"""
        try:
            file_path = config.TEMPLATES_DIR / filename
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            console.print(f"✅ Template saved to {filename}", style="green")
            return True
            
        except Exception as e:
            console.print(f"❌ Error saving template: {str(e)}", style="red")
            return False
    
    def list_templates(self) -> list:
        """List available template files"""
        template_files = []
        
        for file_path in config.TEMPLATES_DIR.glob('*'):
            if file_path.is_file() and not file_path.name.startswith('.'):
                template_files.append(file_path.name)
        
        return sorted(template_files)
    
    def extract_variables(self, template_content: str) -> list:
        """Extract variable names from template content"""
        # Find Jinja2 variable patterns {{ variable_name }}
        pattern = r'{{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*}}'
        variables = re.findall(pattern, template_content)
        
        # Remove duplicates and default variables
        default_vars = {'sender_name', 'sender_email'}
        unique_vars = list(set(variables) - default_vars)
        
        return sorted(unique_vars)
