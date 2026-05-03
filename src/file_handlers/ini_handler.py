import os
import configparser
from .base_handler import BaseFileHandler


class IniFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._config = configparser.ConfigParser()
        self._config.optionxform = str  # 保留大小写

    def read(self) -> configparser.ConfigParser:
        try:
            self._config.read(self.file_path, encoding='utf-8')
        except UnicodeDecodeError:
            self._config.read(self.file_path, encoding='gbk')
        return self._config

    def write(self, config: configparser.ConfigParser, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        with open(output_path, 'w', encoding='utf-8') as f:
            config.write(f)
        
        return output_path

    def get_content(self) -> str:
        if not self._config.sections():
            self.read()
        
        import io
        output = io.StringIO()
        self._config.write(output)
        return output.getvalue()

    def set_content(self, content: str) -> None:
        import io
        self._config = configparser.ConfigParser()
        self._config.optionxform = str
        self._config.read_file(io.StringIO(content))
