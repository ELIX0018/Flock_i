import base64
import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import struct
import os
from io import BytesIO


class AdvancedEncryption:
    def __init__(self, key: str):
        self.key = key
        self._initialize_key()

    def _initialize_key(self):
        salt = hashlib.sha256(self.key.encode()).digest()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        self.derived_key = kdf.derive(self.key.encode())

    def _generate_shift_values(self) -> list:
        hash_obj = hashlib.sha256(self.key.encode())
        hash_hex = hash_obj.hexdigest()
        shifts = []
        for i in range(0, len(hash_hex), 2):
            byte_val = int(hash_hex[i:i+2], 16)
            shifts.append(byte_val % 256)
        return shifts

    def _char_shift(self, char: str, shift: int, encrypt: bool = True) -> str:
        if not char.isprintable() or ord(char) < 32 or ord(char) > 126:
            return char
        
        char_code = ord(char) - 32
        if encrypt:
            shifted = (char_code + shift) % 95
        else:
            shifted = (char_code - shift) % 95
        return chr(shifted + 32)

    def _text_confusion(self, text: str, encrypt: bool = True) -> str:
        shifts = self._generate_shift_values()
        result = []
        
        for i, char in enumerate(text):
            shift_val = shifts[i % len(shifts)]
            result.append(self._char_shift(char, shift_val, encrypt))
        
        return ''.join(result)

    def _byte_confusion(self, data: bytes, encrypt: bool = True) -> bytes:
        shifts = self._generate_shift_values()
        result = bytearray()
        
        for i, byte_val in enumerate(data):
            shift_val = shifts[i % len(shifts)]
            if encrypt:
                result.append((byte_val + shift_val) % 256)
            else:
                result.append((byte_val - shift_val) % 256)
        
        return bytes(result)

    def _position_shuffle(self, text: str, encrypt: bool = True) -> str:
        if not text:
            return text
        
        key_hash = hashlib.sha256(self.key.encode()).digest()
        seed = struct.unpack('>Q', key_hash[:8])[0]
        
        indices = list(range(len(text)))
        shuffled = []
        
        if encrypt:
            for i in range(len(text)):
                pos = (seed + i * 7 + len(text)) % len(indices)
                shuffled.append(text[indices[pos]])
                indices.pop(pos)
            return ''.join(shuffled)
        else:
            positions = []
            temp_indices = list(range(len(text)))
            for i in range(len(text)):
                pos = (seed + i * 7 + len(text)) % len(temp_indices)
                positions.append(temp_indices[pos])
                temp_indices.pop(pos)
            
            result = [''] * len(text)
            for i, pos in enumerate(positions):
                result[pos] = text[i]
            return ''.join(result)

    def _aes_encrypt(self, data: bytes) -> bytes:
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self.derived_key), modes.CBC(iv))
        encryptor = cipher.encryptor()
        
        pad_length = 16 - (len(data) % 16)
        padded_data = data + bytes([pad_length] * pad_length)
        
        encrypted = encryptor.update(padded_data) + encryptor.finalize()
        return iv + encrypted

    def _aes_decrypt(self, encrypted_data: bytes) -> bytes:
        iv = encrypted_data[:16]
        ciphertext = encrypted_data[16:]
        
        cipher = Cipher(algorithms.AES(self.derived_key), modes.CBC(iv))
        decryptor = cipher.decryptor()
        
        decrypted = decryptor.update(ciphertext) + decryptor.finalize()
        
        pad_length = decrypted[-1]
        if 1 <= pad_length <= 16:
            return decrypted[:-pad_length]
        return decrypted

    def encrypt_text(self, text: str) -> str:
        confused = self._text_confusion(text, encrypt=True)
        shuffled = self._position_shuffle(confused, encrypt=True)
        encrypted = self._aes_encrypt(shuffled.encode('utf-8'))
        return base64.b64encode(encrypted).decode('utf-8')

    def decrypt_text(self, encrypted_text: str) -> str:
        try:
            encrypted_bytes = base64.b64decode(encrypted_text)
            decrypted = self._aes_decrypt(encrypted_bytes).decode('utf-8')
            unshuffled = self._position_shuffle(decrypted, encrypt=False)
            original = self._text_confusion(unshuffled, encrypt=False)
            return original
        except Exception:
            confused = self._text_confusion(encrypted_text, encrypt=False)
            return confused

    def encrypt_bytes(self, data: bytes) -> bytes:
        confused = self._byte_confusion(data, encrypt=True)
        encrypted = self._aes_encrypt(confused)
        return encrypted

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        try:
            decrypted = self._aes_decrypt(encrypted_data)
            original = self._byte_confusion(decrypted, encrypt=False)
            return original
        except Exception:
            return self._byte_confusion(encrypted_data, encrypt=False)

    @staticmethod
    def to_binary(data: bytes) -> str:
        return ' '.join(format(byte, '08b') for byte in data)

    @staticmethod
    def from_binary(binary_str: str) -> bytes:
        binary_str = binary_str.replace(' ', '').replace('\n', '').replace('\t', '')
        if len(binary_str) % 8 != 0:
            binary_str = binary_str[:-(len(binary_str) % 8)]
        return bytes(int(binary_str[i:i+8], 2) for i in range(0, len(binary_str), 8))

    @staticmethod
    def text_to_binary(text: str, encoding: str = 'utf-8') -> str:
        try:
            data = text.encode(encoding)
        except UnicodeEncodeError:
            data = text.encode('utf-8', errors='ignore')
        return AdvancedEncryption.to_binary(data)

    @staticmethod
    def binary_to_text(binary_str: str, encoding: str = 'utf-8') -> str:
        data = AdvancedEncryption.from_binary(binary_str)
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            try:
                return data.decode('gbk')
            except UnicodeDecodeError:
                return data.decode('utf-8', errors='replace')


class Steganography:
    PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
    JPG_SOI = b'\xff\xd8'
    JPG_EOI = b'\xff\xd9'
    
    @staticmethod
    def is_png(data: bytes) -> bool:
        return data.startswith(Steganography.PNG_SIGNATURE)
    
    @staticmethod
    def is_jpg(data: bytes) -> bool:
        return data.startswith(Steganography.JPG_SOI)
    
    @staticmethod
    def embed_into_png(png_data: bytes, secret_data: bytes) -> bytes:
        if not Steganography.is_png(png_data):
            raise ValueError("Not a valid PNG file")
        
        result = BytesIO()
        result.write(png_data[:8])
        
        i = 8
        while i < len(png_data):
            if i + 8 > len(png_data):
                break
            
            chunk_length = struct.unpack('>I', png_data[i:i+4])[0]
            chunk_type = png_data[i+4:i+8]
            
            chunk_start = i
            chunk_end = i + 8 + chunk_length + 4
            
            result.write(png_data[chunk_start:chunk_end])
            
            if chunk_type == b'IEND':
                secret_length = len(secret_data)
                result.write(struct.pack('>I', secret_length))
                result.write(secret_data)
            
            i = chunk_end
        
        return result.getvalue()
    
    @staticmethod
    def extract_from_png(png_data: bytes) -> bytes:
        if not Steganography.is_png(png_data):
            raise ValueError("Not a valid PNG file")
        
        i = 8
        while i < len(png_data):
            if i + 8 > len(png_data):
                break
            
            chunk_length = struct.unpack('>I', png_data[i:i+4])[0]
            chunk_type = png_data[i+4:i+8]
            
            chunk_end = i + 8 + chunk_length + 4
            
            if chunk_type == b'IEND':
                if chunk_end + 4 <= len(png_data):
                    secret_length = struct.unpack('>I', png_data[chunk_end:chunk_end+4])[0]
                    if chunk_end + 4 + secret_length <= len(png_data):
                        return png_data[chunk_end+4:chunk_end+4+secret_length]
                break
            
            i = chunk_end
        
        return b''
    
    @staticmethod
    def embed_into_jpg(jpg_data: bytes, secret_data: bytes) -> bytes:
        if not Steganography.is_jpg(jpg_data):
            raise ValueError("Not a valid JPG file")
        
        eoi_pos = jpg_data.rfind(Steganography.JPG_EOI)
        if eoi_pos == -1:
            eoi_pos = len(jpg_data)
        
        result = BytesIO()
        result.write(jpg_data[:eoi_pos+2])
        
        secret_length = len(secret_data)
        result.write(struct.pack('>I', secret_length))
        result.write(secret_data)
        
        return result.getvalue()
    
    @staticmethod
    def extract_from_jpg(jpg_data: bytes) -> bytes:
        if not Steganography.is_jpg(jpg_data):
            raise ValueError("Not a valid JPG file")
        
        eoi_pos = jpg_data.rfind(Steganography.JPG_EOI)
        if eoi_pos == -1 or eoi_pos + 6 > len(jpg_data):
            return b''
        
        secret_length = struct.unpack('>I', jpg_data[eoi_pos+2:eoi_pos+6])[0]
        if eoi_pos + 6 + secret_length <= len(jpg_data):
            return jpg_data[eoi_pos+6:eoi_pos+6+secret_length]
        
        return b''
    
    @staticmethod
    def embed_into_image(image_data: bytes, secret_data: bytes) -> bytes:
        if Steganography.is_png(image_data):
            return Steganography.embed_into_png(image_data, secret_data)
        elif Steganography.is_jpg(image_data):
            return Steganography.embed_into_jpg(image_data, secret_data)
        else:
            raise ValueError("Unsupported image format. Only PNG and JPG are supported.")
    
    @staticmethod
    def extract_from_image(image_data: bytes) -> bytes:
        if Steganography.is_png(image_data):
            return Steganography.extract_from_png(image_data)
        elif Steganography.is_jpg(image_data):
            return Steganography.extract_from_jpg(image_data)
        else:
            raise ValueError("Unsupported image format. Only PNG and JPG are supported.")
    
    @staticmethod
    def has_hidden_data(image_data: bytes) -> bool:
        try:
            secret_data = Steganography.extract_from_image(image_data)
            return len(secret_data) > 0
        except Exception:
            return False
