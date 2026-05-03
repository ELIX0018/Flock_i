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


def encrypt_bytes(data: bytes, key: str) -> bytes:
    cipher = AdvancedEncryption(key)
    return cipher.encrypt_bytes(data)


def decrypt_bytes(data: bytes, key: str) -> bytes:
    cipher = AdvancedEncryption(key)
    return cipher.decrypt_bytes(data)


def to_binary(data: bytes) -> str:
    return AdvancedEncryption.to_binary(data)


def from_binary(binary_str: str) -> bytes:
    return AdvancedEncryption.from_binary(binary_str)


def text_to_binary(text: str, encoding: str = 'utf-8') -> str:
    return AdvancedEncryption.text_to_binary(text, encoding)


def binary_to_text(binary_str: str, encoding: str = 'utf-8') -> str:
    return AdvancedEncryption.binary_to_text(binary_str, encoding)


def main():
    print("启动文件内容混淆与加密工具...")
    print(f"支持的文件格式: {FileHandlerFactory.get_supported_extensions()}")
    print("\n功能说明:")
    print("1. 加密/解密: 支持文本、JSON、INI、Word、Excel等文件的加密解密")
    print("2. 二进制转换: 将文件内容转换为二进制字符串，无需密钥")
    print("3. 伪装加密: 将加密后的文件隐藏在图片中，图片可正常打开")
    print("\n特性:")
    print("- 错误密钥不会报错，只会生成不同的解密结果")
    print("- 只有正确的密钥才能还原原始文件内容")
    
    window = MainWindow(
        encrypt_func=encrypt_content,
        decrypt_func=decrypt_content,
        encrypt_bytes_func=encrypt_bytes,
        decrypt_bytes_func=decrypt_bytes,
        to_binary_func=to_binary,
        from_binary_func=from_binary,
        text_to_binary_func=text_to_binary,
        binary_to_text_func=binary_to_text,
        file_handler_factory=FileHandlerFactory
    )
    
    window.run()


if __name__ == "__main__":
    main()
