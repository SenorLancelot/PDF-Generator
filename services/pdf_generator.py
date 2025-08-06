"""
PDF Generator Service - Core PDF generation logic using ReportLab and WeasyPrint
"""

import os
import io
import base64
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from PIL import Image as PILImage
import requests

from utils.logger import setup_logger
from utils.template_engine import TemplateEngine

logger = setup_logger(__name__)


class PDFGeneratorService:
    """Main PDF generation service"""
    
    def __init__(self):
        self.template_engine = TemplateEngine()
        self.templates_dir = Path(__file__).parent.parent / "templates"
        self.output_dir = Path(__file__).parent.parent / "output"
        self.temp_dir = Path(__file__).parent.parent / "temp"
        
        # Ensure directories exist
        self.templates_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # Initialize styles
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#2C3E50')
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=18,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#34495E')
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=12,
            spaceAfter=12,
            alignment=TA_LEFT,
            textColor=colors.HexColor('#2C3E50')
        ))
        
        self.styles.add(ParagraphStyle(
            name='HighlightBox',
            parent=self.styles['Normal'],
            fontSize=14,
            spaceAfter=15,
            spaceBefore=15,
            leftIndent=20,
            rightIndent=20,
            backColor=colors.HexColor('#ECF0F1'),
            borderColor=colors.HexColor('#BDC3C7'),
            borderWidth=1,
            borderPadding=10
        ))
    
    def get_available_templates(self) -> List[Dict[str, Any]]:
        """Get list of available PDF templates"""
        templates = []
        
        # Scan templates directory
        for template_file in self.templates_dir.glob("*.json"):
            try:
                template_config = self.template_engine.load_template_config(template_file)
                templates.append({
                    'id': template_config.get('id', template_file.stem),
                    'name': template_config.get('name', template_file.stem),
                    'description': template_config.get('description', ''),
                    'version': template_config.get('version', '1.0'),
                    'required_fields': template_config.get('required_fields', []),
                    'optional_fields': template_config.get('optional_fields', [])
                })
            except Exception as e:
                logger.error(f"Error loading template {template_file}: {str(e)}")
        
        # Add default templates if none found
        if not templates:
            templates = self._get_default_templates()
        
        return templates
    
    def _get_default_templates(self) -> List[Dict[str, Any]]:
        """Get default built-in templates"""
        return [
            {
                'id': 'psychology_report',
                'name': 'Psychology Assessment Report',
                'description': 'Standard psychology assessment report template',
                'version': '1.0',
                'required_fields': ['participant_name', 'assessment_date', 'results'],
                'optional_fields': ['assessor_name', 'recommendations', 'notes']
            },
            {
                'id': 'quiz_results',
                'name': 'Quiz Results Report',
                'description': 'General quiz results report template',
                'version': '1.0',
                'required_fields': ['participant_name', 'quiz_title', 'score', 'results'],
                'optional_fields': ['completion_date', 'feedback', 'recommendations']
            }
        ]
    
    def template_exists(self, template_id: str) -> bool:
        """Check if template exists"""
        templates = self.get_available_templates()
        return any(t['id'] == template_id for t in templates)
    
    def process_images(self, images: Dict[str, str]) -> Dict[str, str]:
        """Process and validate images (base64 or URLs)"""
        processed_images = {}
        
        for key, image_data in images.items():
            try:
                if image_data.startswith('http'):
                    # Handle URL
                    processed_images[key] = self._download_image(image_data, key)
                elif image_data.startswith('data:image'):
                    # Handle data URL
                    processed_images[key] = self._process_base64_image(image_data, key)
                else:
                    # Assume base64
                    processed_images[key] = self._process_base64_image(f"data:image/png;base64,{image_data}", key)
                    
            except Exception as e:
                logger.error(f"Error processing image {key}: {str(e)}")
                # Continue without this image
                
        return processed_images
    
    def _download_image(self, url: str, key: str) -> str:
        """Download image from URL and save locally"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save to temp directory
            file_path = self.temp_dir / f"{key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Error downloading image from {url}: {str(e)}")
            raise
    
    def _process_base64_image(self, data_url: str, key: str) -> str:
        """Process base64 image data"""
        try:
            # Extract base64 data
            header, data = data_url.split(',', 1)
            image_data = base64.b64decode(data)
            
            # Save to temp directory
            file_path = self.temp_dir / f"{key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            with open(file_path, 'wb') as f:
                f.write(image_data)
            
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Error processing base64 image {key}: {str(e)}")
            raise
    
    def generate_pdf(
        self,
        template_id: str,
        data: Dict[str, Any],
        images: Optional[Dict[str, str]] = None,
        job_id: str = None
    ) -> Dict[str, Any]:
        """Generate PDF based on template and data"""
        
        logger.info(f"Generating PDF with template {template_id} for job {job_id}")
        
        try:
            # Load template configuration
            template_config = self._get_template_config(template_id)
            
            # Create PDF buffer
            buffer = io.BytesIO()
            
            # Create PDF document
            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Build PDF content based on template
            story = self._build_pdf_content(template_config, data, images or {})
            
            # Generate PDF
            doc.build(story)
            
            # Get PDF content
            pdf_content = buffer.getvalue()
            buffer.close()
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{template_id}_{job_id or timestamp}.pdf"
            
            return {
                'content': pdf_content,
                'filename': filename,
                'size': len(pdf_content),
                'template_id': template_id,
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating PDF: {str(e)}")
            raise
    
    def _get_template_config(self, template_id: str) -> Dict[str, Any]:
        """Get template configuration"""
        # Try to load from file first
        template_file = self.templates_dir / f"{template_id}.json"
        if template_file.exists():
            return self.template_engine.load_template_config(template_file)
        
        # Fall back to built-in templates
        return self._get_builtin_template_config(template_id)
    
    def _get_builtin_template_config(self, template_id: str) -> Dict[str, Any]:
        """Get built-in template configuration"""
        if template_id == 'psychology_report':
            return {
                'id': 'psychology_report',
                'name': 'Psychology Assessment Report',
                'layout': {
                    'sections': [
                        {'type': 'header', 'content': 'title'},
                        {'type': 'participant_info', 'content': 'participant_details'},
                        {'type': 'assessment_results', 'content': 'results'},
                        {'type': 'recommendations', 'content': 'recommendations'},
                        {'type': 'footer', 'content': 'footer_info'}
                    ]
                }
            }
        elif template_id == 'quiz_results':
            return {
                'id': 'quiz_results',
                'name': 'Quiz Results Report',
                'layout': {
                    'sections': [
                        {'type': 'header', 'content': 'quiz_title'},
                        {'type': 'participant_info', 'content': 'participant_details'},
                        {'type': 'score_summary', 'content': 'score_info'},
                        {'type': 'detailed_results', 'content': 'results'},
                        {'type': 'feedback', 'content': 'feedback'}
                    ]
                }
            }
        else:
            raise ValueError(f"Unknown template: {template_id}")
    
    def _build_pdf_content(
        self,
        template_config: Dict[str, Any],
        data: Dict[str, Any],
        images: Dict[str, str]
    ) -> List[Any]:
        """Build PDF content based on template and data"""
        
        story = []
        layout = template_config.get('layout', {})
        sections = layout.get('sections', [])
        
        for section in sections:
            section_type = section.get('type')
            content_key = section.get('content')
            
            if section_type == 'header':
                story.extend(self._build_header_section(data, content_key))
            elif section_type == 'participant_info':
                story.extend(self._build_participant_section(data, content_key))
            elif section_type == 'assessment_results' or section_type == 'detailed_results':
                story.extend(self._build_results_section(data, content_key))
            elif section_type == 'score_summary':
                story.extend(self._build_score_section(data, content_key))
            elif section_type == 'recommendations' or section_type == 'feedback':
                story.extend(self._build_recommendations_section(data, content_key))
            elif section_type == 'footer':
                story.extend(self._build_footer_section(data, content_key))
            elif section_type == 'image':
                story.extend(self._build_image_section(images, content_key))
            
            # Add spacer between sections
            story.append(Spacer(1, 20))
        
        return story
    
    def _build_header_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build header section"""
        elements = []
        
        title = data.get('title') or data.get('quiz_title') or 'Assessment Report'
        elements.append(Paragraph(title, self.styles['CustomTitle']))
        
        if data.get('subtitle'):
            elements.append(Paragraph(data['subtitle'], self.styles['CustomSubtitle']))
        
        elements.append(Spacer(1, 20))
        return elements
    
    def _build_participant_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build participant information section"""
        elements = []
        
        elements.append(Paragraph("Participant Information", self.styles['Heading2']))
        
        participant_data = [
            ['Name:', data.get('participant_name', 'N/A')],
            ['Date:', data.get('assessment_date') or data.get('completion_date', 'N/A')],
        ]
        
        if data.get('assessor_name'):
            participant_data.append(['Assessor:', data['assessor_name']])
        
        table = Table(participant_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        elements.append(table)
        return elements
    
    def _build_results_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build results section"""
        elements = []
        
        elements.append(Paragraph("Results", self.styles['Heading2']))
        
        results = data.get('results', {})
        if isinstance(results, dict):
            for key, value in results.items():
                elements.append(Paragraph(f"<b>{key}:</b> {value}", self.styles['CustomBody']))
        elif isinstance(results, list):
            for item in results:
                if isinstance(item, dict):
                    for k, v in item.items():
                        elements.append(Paragraph(f"<b>{k}:</b> {v}", self.styles['CustomBody']))
                else:
                    elements.append(Paragraph(f"• {item}", self.styles['CustomBody']))
        else:
            elements.append(Paragraph(str(results), self.styles['CustomBody']))
        
        return elements
    
    def _build_score_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build score summary section"""
        elements = []
        
        elements.append(Paragraph("Score Summary", self.styles['Heading2']))
        
        score = data.get('score', 'N/A')
        total_score = data.get('total_score', '')
        
        score_text = f"Score: {score}"
        if total_score:
            score_text += f" / {total_score}"
        
        elements.append(Paragraph(score_text, self.styles['HighlightBox']))
        
        return elements
    
    def _build_recommendations_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build recommendations/feedback section"""
        elements = []
        
        title = "Recommendations" if 'recommendations' in data else "Feedback"
        elements.append(Paragraph(title, self.styles['Heading2']))
        
        content = data.get('recommendations') or data.get('feedback', '')
        if content:
            if isinstance(content, list):
                for item in content:
                    elements.append(Paragraph(f"• {item}", self.styles['CustomBody']))
            else:
                elements.append(Paragraph(str(content), self.styles['CustomBody']))
        
        return elements
    
    def _build_footer_section(self, data: Dict[str, Any], content_key: str) -> List[Any]:
        """Build footer section"""
        elements = []
        
        footer_text = data.get('footer_info', f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        elements.append(Paragraph(footer_text, self.styles['Normal']))
        
        return elements
    
    def _build_image_section(self, images: Dict[str, str], content_key: str) -> List[Any]:
        """Build image section"""
        elements = []
        
        if content_key in images:
            try:
                img = Image(images[content_key])
                img.drawHeight = 3*inch
                img.drawWidth = 4*inch
                elements.append(img)
            except Exception as e:
                logger.error(f"Error adding image {content_key}: {str(e)}")
                elements.append(Paragraph(f"[Image: {content_key} - Error loading]", self.styles['Normal']))
        
        return elements
