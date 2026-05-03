import os
from docx import Document
from docx.shared import Inches
from .base_handler import BaseFileHandler


class WordFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._document = None

    def read(self) -> Document:
        self._document = Document(self.file_path)
        return self._document

    def write(self, document: Document, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        document.save(output_path)
        return output_path

    def _extract_text_from_paragraphs(self, paragraphs) -> list:
        texts = []
        for para in paragraphs:
            for run in para.runs:
                texts.append(run.text)
            if para.text:
                texts.append(para.text)
        return texts

    def _extract_text_from_table(self, table) -> list:
        texts = []
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        texts.append(run.text)
                    if para.text:
                        texts.append(para.text)
        return texts

    def get_content(self) -> str:
        if self._document is None:
            self.read()
        
        all_texts = []
        
        for para in self._document.paragraphs:
            all_texts.append(para.text)
        
        for table in self._document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        all_texts.append(para.text)
        
        for section in self._document.sections:
            header = section.header
            for para in header.paragraphs:
                all_texts.append(para.text)
            
            footer = section.footer
            for para in footer.paragraphs:
                all_texts.append(para.text)
        
        return '\n'.join(all_texts)

    def _set_text_to_paragraph(self, paragraph, new_text):
        for run in paragraph.runs:
            run.text = ''
        if paragraph.runs:
            paragraph.runs[0].text = new_text
        else:
            paragraph.add_run(new_text)

    def set_content(self, content: str) -> None:
        if self._document is None:
            self.read()
        
        lines = content.split('\n')
        line_index = 0
        total_lines = len(lines)
        
        for para in self._document.paragraphs:
            if line_index < total_lines:
                self._set_text_to_paragraph(para, lines[line_index])
                line_index += 1
        
        for table in self._document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if line_index < total_lines:
                            self._set_text_to_paragraph(para, lines[line_index])
                            line_index += 1
        
        for section in self._document.sections:
            header = section.header
            for para in header.paragraphs:
                if line_index < total_lines:
                    self._set_text_to_paragraph(para, lines[line_index])
                    line_index += 1
            
            footer = section.footer
            for para in footer.paragraphs:
                if line_index < total_lines:
                    self._set_text_to_paragraph(para, lines[line_index])
                    line_index += 1
