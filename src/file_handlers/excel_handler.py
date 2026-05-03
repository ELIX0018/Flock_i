import os
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from .base_handler import BaseFileHandler


class ExcelFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._workbook = None

    def read(self):
        self._workbook = load_workbook(self.file_path)
        return self._workbook

    def write(self, workbook, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        workbook.save(output_path)
        return output_path

    def get_content(self) -> str:
        if self._workbook is None:
            self.read()
        
        all_texts = []
        
        for sheet_name in self._workbook.sheetnames:
            sheet = self._workbook[sheet_name]
            all_texts.append(f"[SHEET: {sheet_name}]")
            
            for row in sheet.iter_rows(values_only=True):
                row_texts = []
                for cell_value in row:
                    if cell_value is not None:
                        row_texts.append(str(cell_value))
                    else:
                        row_texts.append('')
                if any(row_texts):
                    all_texts.append('\t'.join(row_texts))
        
        return '\n'.join(all_texts)

    def set_content(self, content: str) -> None:
        if self._workbook is None:
            self.read()
        
        lines = content.split('\n')
        line_index = 0
        total_lines = len(lines)
        
        for sheet_name in self._workbook.sheetnames:
            sheet = self._workbook[sheet_name]
            
            while line_index < total_lines and lines[line_index].strip().startswith('[SHEET:'):
                line_index += 1
            
            for row_idx, row in enumerate(sheet.iter_rows(), start=1):
                if line_index >= total_lines:
                    break
                
                row_line = lines[line_index]
                if not row_line.strip().startswith('[SHEET:'):
                    cell_values = row_line.split('\t')
                    
                    for col_idx, cell in enumerate(row, start=1):
                        value_index = col_idx - 1
                        if value_index < len(cell_values):
                            cell.value = cell_values[value_index]
                        else:
                            cell.value = ''
                    
                    line_index += 1
