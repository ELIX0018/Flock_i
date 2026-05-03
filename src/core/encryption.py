import base64
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import struct


class AdvancedEncryption:
    def __init__(self, key: str):
        self.key = key
        self._initialize_cipher()

    def _initialize_cipher(self):
        salt = hashlib.sha256(self.key.encode()).digest()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        derived_key = base64.urlsafe_b64encode(kdf.derive(self.key.encode()))
        self.cipher = Fernet(derived_key)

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

    def encrypt_text(self, text: str) -> str:
        confused = self._text_confusion(text, encrypt=True)
        shuffled = self._position_shuffle(confused, encrypt=True)
        encrypted = self.cipher.encrypt(shuffled.encode('utf-8'))
        return base64.b64encode(encrypted).decode('utf-8')

    def decrypt_text(self, encrypted_text: str) -> str:
        encrypted_bytes = base64.b64decode(encrypted_text)
        decrypted = self.cipher.decrypt(encrypted_bytes).decode('utf-8')
        unshuffled = self._position_shuffle(decrypted, encrypt=False)
        original = self._text_confusion(unshuffled, encrypt=False)
        return original

    def encrypt_bytes(self, data: bytes) -> bytes:
        confused = self._byte_confusion(data, encrypt=True)
        encrypted = self.cipher.encrypt(confused)
        return encrypted

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        decrypted = self.cipher.decrypt(encrypted_data)
        original = self._byte_confusion(decrypted, encrypt=False)
        return original
