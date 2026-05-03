import os
import json
from .base_handler import BaseFileHandler


class JsonFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._data = None
        self._indent = 4

    def read(self) -> dict:
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                self._data = json.load(f)
        except UnicodeDecodeError:
            with open(self.file_path, 'r', encoding='gbk') as f:
                self._data = json.load(f)
        return self._data

    def write(self, data: dict, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=self._indent)
        
        return output_path

    def get_content(self) -> str:
        if self._data is None:
            self.read()
        return json.dumps(self._data, ensure_ascii=False, indent=self._indent)

    def set_content(self, content: str) -> None:
        self._data = json.loads(content)
