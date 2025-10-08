import os
import json
import base64
from PIL import Image
import pytesseract
import PyPDF2
from docx import Document
from pptx import Presentation
import requests
from io import BytesIO
import mimetypes

class FileProcessor:
    def __init__(self):
        self.supported_types = {
            'pdf': self.process_pdf,
            'docx': self.process_docx,
            'pptx': self.process_pptx,
            'txt': self.process_text,
            'jpg': self.process_image,
            'jpeg': self.process_image,
            'png': self.process_image,
            'gif': self.process_image,
            'bmp': self.process_image,
            'webp': self.process_image
        }
    
    def get_file_type(self, filename):
        """Determine file type from filename"""
        ext = filename.lower().split('.')[-1]
        return ext if ext in self.supported_types else 'unknown'
    
    def process_file(self, file_path, filename):
        """Process any supported file type"""
        file_type = self.get_file_type(filename)
        
        if file_type == 'unknown':
            return {
                'success': False,
                'error': f'Unsupported file type: {file_type}',
                'content': None
            }
        
        try:
            processor = self.supported_types[file_type]
            result = processor(file_path)
            result['file_type'] = file_type
            result['filename'] = filename
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing {file_type} file: {str(e)}',
                'content': None,
                'file_type': file_type,
                'filename': filename
            }
    
    def process_pdf(self, file_path):
        """Extract text from PDF files"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
                
                return {
                    'success': True,
                    'content': text.strip(),
                    'pages': len(pdf_reader.pages),
                    'metadata': {
                        'title': pdf_reader.metadata.get('/Title', '') if pdf_reader.metadata else '',
                        'author': pdf_reader.metadata.get('/Author', '') if pdf_reader.metadata else '',
                        'subject': pdf_reader.metadata.get('/Subject', '') if pdf_reader.metadata else ''
                    }
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error reading PDF: {str(e)}',
                'content': None
            }
    
    def process_docx(self, file_path):
        """Extract text from Word documents"""
        try:
            doc = Document(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extract tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            return {
                'success': True,
                'content': text.strip(),
                'paragraphs': len(doc.paragraphs),
                'tables': len(doc.tables)
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error reading DOCX: {str(e)}',
                'content': None
            }
    
    def process_pptx(self, file_path):
        """Extract text from PowerPoint presentations"""
        try:
            prs = Presentation(file_path)
            text = ""
            slide_count = 0
            
            for slide in prs.slides:
                slide_count += 1
                text += f"--- Slide {slide_count} ---\n"
                
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
            
            return {
                'success': True,
                'content': text.strip(),
                'slides': slide_count
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error reading PPTX: {str(e)}',
                'content': None
            }
    
    def process_text(self, file_path):
        """Process plain text files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            return {
                'success': True,
                'content': content,
                'lines': len(content.split('\n')),
                'words': len(content.split())
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error reading text file: {str(e)}',
                'content': None
            }
    
    def process_image(self, file_path):
        """Extract text from images using OCR"""
        try:
            # Open image
            image = Image.open(file_path)
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Extract text using OCR
            extracted_text = pytesseract.image_to_string(image)
            
            # Get image metadata
            width, height = image.size
            format_name = image.format
            
            return {
                'success': True,
                'content': extracted_text.strip(),
                'metadata': {
                    'width': width,
                    'height': height,
                    'format': format_name,
                    'mode': image.mode
                }
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing image: {str(e)}',
                'content': None
            }
    
    def get_video_thumbnail(self, video_url):
        """Get thumbnail for YouTube videos"""
        try:
            # Extract video ID from YouTube URL
            if 'youtube.com/watch?v=' in video_url:
                video_id = video_url.split('v=')[1].split('&')[0]
            elif 'youtu.be/' in video_url:
                video_id = video_url.split('youtu.be/')[1].split('?')[0]
            else:
                return None
            
            # YouTube thumbnail URL
            thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
            
            # Verify thumbnail exists
            response = requests.head(thumbnail_url)
            if response.status_code == 200:
                return thumbnail_url
            else:
                # Fallback to standard quality
                return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
        except Exception as e:
            print(f"Error getting video thumbnail: {e}")
            return None
    
    def analyze_content(self, content, file_type):
        """Analyze extracted content and provide insights"""
        if not content:
            return "No content could be extracted from this file."
        
        analysis = []
        
        # Basic statistics
        word_count = len(content.split())
        char_count = len(content)
        line_count = len(content.split('\n'))
        
        analysis.append(f"📊 **File Analysis:**")
        analysis.append(f"- Words: {word_count}")
        analysis.append(f"- Characters: {char_count}")
        analysis.append(f"- Lines: {line_count}")
        
        # Content type analysis
        if file_type in ['pdf', 'docx', 'txt']:
            analysis.append(f"\n📄 **Document Content:**")
            
            # Check for common document types
            content_lower = content.lower()
            
            if any(keyword in content_lower for keyword in ['abstract', 'introduction', 'conclusion', 'references']):
                analysis.append("- Appears to be an academic paper or research document")
            
            if any(keyword in content_lower for keyword in ['chapter', 'section', 'page']):
                analysis.append("- Structured document with chapters/sections")
            
            if any(keyword in content_lower for keyword in ['code', 'function', 'variable', 'class']):
                analysis.append("- Contains programming or technical content")
            
            if any(keyword in content_lower for keyword in ['formula', 'equation', 'theorem', 'proof']):
                analysis.append("- Mathematical or scientific content")
        
        elif file_type in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']:
            analysis.append(f"\n🖼️ **Image Analysis:**")
            analysis.append("- Text extracted using OCR (Optical Character Recognition)")
            
            if len(content) > 100:
                analysis.append("- Contains substantial text content")
            elif len(content) > 0:
                analysis.append("- Contains some text content")
            else:
                analysis.append("- No text detected in image")
        
        elif file_type == 'pptx':
            analysis.append(f"\n📊 **Presentation Analysis:**")
            analysis.append("- PowerPoint presentation content extracted")
            
            if 'slide' in content.lower():
                slide_count = content.lower().count('slide')
                analysis.append(f"- Contains {slide_count} slides")
        
        # Key topics/keywords
        words = content.lower().split()
        if len(words) > 10:
            # Simple keyword extraction (most common words)
            word_freq = {}
            for word in words:
                if len(word) > 3:  # Skip short words
                    word_freq[word] = word_freq.get(word, 0) + 1
            
            top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
            if top_words:
                analysis.append(f"\n🔑 **Key Topics:** {', '.join([word for word, freq in top_words])}")
        
        return '\n'.join(analysis)