import os
from .base_handler import BaseFileHandler
from src.core.encryption import AdvancedEncryption


class BinaryFileHandler(BaseFileHandler):
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._content = ''
        self._raw_bytes = b''
        self._encoding = 'utf-8'

    def read(self) -> str:
        try:
            with open(self.file_path, 'rb') as f:
                self._raw_bytes = f.read()
        except Exception as e:
            raise IOError(f"无法读取文件: {str(e)}")
        
        try:
            self._content = self._raw_bytes.decode(self._encoding)
        except UnicodeDecodeError:
            try:
                self._content = self._raw_bytes.decode('gbk')
                self._encoding = 'gbk'
            except UnicodeDecodeError:
                self._content = self._raw_bytes.decode('utf-8', errors='replace')
        
        return self._content

    def write(self, data: str, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        try:
            with open(output_path, 'w', encoding=self._encoding) as f:
                f.write(data)
        except UnicodeEncodeError:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(data)
        
        return output_path

    def get_content(self) -> str:
        if not self._content:
            self.read()
        return self._content

    def set_content(self, content: str) -> None:
        self._content = content

    def get_raw_bytes(self) -> bytes:
        if not self._raw_bytes:
            self.read()
        return self._raw_bytes

    def to_binary_string(self) -> str:
        raw_bytes = self.get_raw_bytes()
        return AdvancedEncryption.to_binary(raw_bytes)

    def from_binary_string(self, binary_str: str) -> bytes:
        return AdvancedEncryption.from_binary(binary_str)

    def is_binary_file(self) -> bool:
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read(1024)
                if b'\x00' in content:
                    return True
                text_characters = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7f})
                return bool(content.translate(None, text_characters))
        except Exception:
            return False
