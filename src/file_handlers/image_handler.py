import os
from .base_handler import BaseFileHandler
from src.core.encryption import Steganography


class ImageFileHandler(BaseFileHandler):
    PNG_EXTENSIONS = ['.png']
    JPG_EXTENSIONS = ['.jpg', '.jpeg', '.jpe', '.jif', '.jfif']

    def __init__(self, file_path: str):
        super().__init__(file_path)
        self._raw_data = b''
        self._has_hidden_data = False

    def read(self) -> bytes:
        try:
            with open(self.file_path, 'rb') as f:
                self._raw_data = f.read()
            self._has_hidden_data = Steganography.has_hidden_data(self._raw_data)
            return self._raw_data
        except Exception as e:
            raise IOError(f"无法读取图像文件: {str(e)}")

    def write(self, data: bytes, output_path: str) -> str:
        if not output_path.endswith(self.original_extension):
            output_path = os.path.splitext(output_path)[0] + self.original_extension
        
        try:
            with open(output_path, 'wb') as f:
                f.write(data)
        except Exception as e:
            raise IOError(f"无法写入图像文件: {str(e)}")
        
        return output_path

    def get_content(self) -> str:
        return self._format_image_info()

    def set_content(self, content: str) -> None:
        pass

    def get_raw_data(self) -> bytes:
        if not self._raw_data:
            self.read()
        return self._raw_data

    def embed_secret_data(self, secret_data: bytes) -> bytes:
        raw_data = self.get_raw_data()
        return Steganography.embed_into_image(raw_data, secret_data)

    def extract_secret_data(self) -> bytes:
        raw_data = self.get_raw_data()
        return Steganography.extract_from_image(raw_data)

    def has_hidden_data(self) -> bool:
        if not self._raw_data:
            self.read()
        return self._has_hidden_data

    def is_png(self) -> bool:
        return self.original_extension.lower() in self.PNG_EXTENSIONS

    def is_jpg(self) -> bool:
        return self.original_extension.lower() in self.JPG_EXTENSIONS

    def _format_image_info(self) -> str:
        info = []
        info.append(f"文件路径: {self.file_path}")
        info.append(f"文件大小: {os.path.getsize(self.file_path)} 字节")
        info.append(f"文件类型: {self.original_extension}")
        info.append(f"是否PNG: {self.is_png()}")
        info.append(f"是否JPG: {self.is_jpg()}")
        info.append(f"是否包含隐藏数据: {self.has_hidden_data()}")
        return '\n'.join(info)

    @classmethod
    def is_supported_format(cls, extension: str) -> bool:
        ext_lower = extension.lower()
        return ext_lower in cls.PNG_EXTENSIONS or ext_lower in cls.JPG_EXTENSIONS
