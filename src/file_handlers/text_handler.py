import os
from .base_handler import BaseFileHandler
from typing import Any


class TextFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._content = ''
        self._encoding = 'utf-8'

    def read(self) -> str:
        try:
            with open(self.file_path, 'r', encoding=self._encoding) as f:
                self._content = f.read()
        except UnicodeDecodeError:
            with open(self.file_path, 'r', encoding='gbk') as f:
                self._content = f.read()
                self._encoding = 'gbk'
        return self._content

    def write(self, data: str, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        with open(output_path, 'w', encoding=self._encoding) as f:
            f.write(data)
        
        return output_path

    def get_content(self) -> str:
        if not self._content:
            self.read()
        return self._content

    def set_content(self, content: str) -> None:
        self._content = content
