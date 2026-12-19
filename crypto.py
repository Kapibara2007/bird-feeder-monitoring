import json
import os
from cryptography.fernet import Fernet, InvalidToken


def load_cipher(folder, allow_create=False):
    path = folder / 'secrets' / 'feeder.key'
    if not path.exists():
        if not allow_create:
            raise ValueError('Нет feeder.key. Восстановите исходный ключ из резервной копии.')
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
            f.write(Fernet.generate_key())
    try:
        return Fernet(path.read_bytes())
    except ValueError as exc:
        raise ValueError('Файл ключа повреждён. Восстановите исходный ключ.') from exc


def encrypt(cipher, data):
    return cipher.encrypt(json.dumps(data, allow_nan=False).encode())


def decrypt(cipher, token):
    try:
        return json.loads(cipher.decrypt(token))
    except InvalidToken as exc:
        raise ValueError('Неверный ключ или повреждённая запись.') from exc
