import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.encryption import AdvancedEncryption
from src.file_handlers.handler_factory import FileHandlerFactory
from src.ui.main_window import MainWindow


def encrypt_content(content: str, key: str) -> str:
    cipher = AdvancedEncryption(key)
    return cipher.encrypt_text(content)


def decrypt_content(content: str, key: str) -> str:
    cipher = AdvancedEncryption(key)
    return cipher.decrypt_text(content)


def main():
    print("启动文件内容混淆与加密工具...")
    print(f"支持的文件格式: {FileHandlerFactory.get_supported_extensions()}")
    
    window = MainWindow(
        encrypt_func=encrypt_content,
        decrypt_func=decrypt_content,
        file_handler_factory=FileHandlerFactory
    )
    
    window.run()


if __name__ == "__main__":
    main()
