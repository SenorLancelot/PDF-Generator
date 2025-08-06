"""
Template engine for PDF generation
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template

from utils.logger import setup_logger

logger = setup_logger(__name__)


class TemplateEngine:
    """Template engine for processing PDF templates"""
    
    def __init__(self):
        self.templates_dir = Path(__file__).parent.parent / "templates"
        self.templates_dir.mkdir(exist_ok=True)
        
        # Initialize Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=False  # We're generating PDF content, not HTML
        )
    
    def load_template_config(self, template_path: Path) -> Dict[str, Any]:
        """Load template configuration from JSON file"""
        
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            logger.debug(f"Loaded template config: {template_path}")
            return config
            
        except Exception as e:
            logger.error(f"Error loading template config {template_path}: {str(e)}")
            raise
    
    def render_template_content(self, template_content: str, data: Dict[str, Any]) -> str:
        """Render template content with data using Jinja2"""
        
        try:
            template = Template(template_content)
            rendered = template.render(**data)
            return rendered
            
        except Exception as e:
            logger.error(f"Error rendering template: {str(e)}")
            raise
    
    def process_conditional_sections(self, sections: list, data: Dict[str, Any]) -> list:
        """Process sections with conditional logic"""
        
        processed_sections = []
        
        for section in sections:
            # Check if section has conditions
            conditions = section.get('conditions', [])
            
            if self._evaluate_conditions(conditions, data):
                processed_sections.append(section)
        
        return processed_sections
    
    def _evaluate_conditions(self, conditions: list, data: Dict[str, Any]) -> bool:
        """Evaluate section conditions"""
        
        if not conditions:
            return True  # No conditions means always include
        
        for condition in conditions:
            condition_type = condition.get('type')
            field = condition.get('field')
            value = condition.get('value')
            
            if condition_type == 'exists':
                if field not in data:
                    return False
            elif condition_type == 'equals':
                if data.get(field) != value:
                    return False
            elif condition_type == 'not_empty':
                if not data.get(field):
                    return False
        
        return True
