import os
from abc import ABC, abstractmethod
from typing import Any, Tuple


class BaseFileHandler(ABC):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.original_extension = os.path.splitext(file_path)[1]

    @abstractmethod
    def read(self) -> Any:
        pass

    @abstractmethod
    def write(self, data: Any, output_path: str) -> str:
        pass

    @abstractmethod
    def get_content(self) -> str:
        pass

    @abstractmethod
    def set_content(self, content: str) -> None:
        pass

    def get_file_info(self) -> dict:
        return {
            'path': self.file_path,
            'name': os.path.basename(self.file_path),
            'extension': self.original_extension,
            'size': os.path.getsize(self.file_path) if os.path.exists(self.file_path) else 0
        }
