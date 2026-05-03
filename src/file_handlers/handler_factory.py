import os
from .base_handler import BaseFileHandler
from .text_handler import TextFileHandler
from .json_handler import JsonFileHandler
from .ini_handler import IniFileHandler
from .word_handler import WordFileHandler
from .excel_handler import ExcelFileHandler
from .binary_handler import BinaryFileHandler
from .image_handler import ImageFileHandler


class FileHandlerFactory:
    _HANDLER_MAP = {
        '.txt': TextFileHandler,
        '.text': TextFileHandler,
        '.json': JsonFileHandler,
        '.ini': IniFileHandler,
        '.cfg': IniFileHandler,
        '.conf': IniFileHandler,
        '.docx': WordFileHandler,
        '.doc': WordFileHandler,
        '.xlsx': ExcelFileHandler,
        '.xls': ExcelFileHandler,
        '.png': ImageFileHandler,
        '.jpg': ImageFileHandler,
        '.jpeg': ImageFileHandler,
        '.jpe': ImageFileHandler,
        '.jif': ImageFileHandler,
        '.jfif': ImageFileHandler,
    }

    @classmethod
    def get_handler(cls, file_path: str) -> BaseFileHandler:
        extension = os.path.splitext(file_path)[1].lower()
        
        handler_class = cls._HANDLER_MAP.get(extension)
        if handler_class:
            return handler_class(file_path)
        
        return TextFileHandler(file_path)

    @classmethod
    def get_supported_extensions(cls) -> list:
        return list(cls._HANDLER_MAP.keys())
