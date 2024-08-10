import binascii

import rsa
from fastapi import HTTPException
from starlette import status
import base64

from config import get_private_key


class CypherManager:
    def __init__(self):
        self.__private_key = get_private_key()
        self.__cant_decrypt_error = "can not decrypt password"

    def decrypt_password(self, encrypted_password: str):
        try:
            to_decrypt = base64.b64decode(encrypted_password.encode())
            decrypted = rsa.decrypt(to_decrypt, get_private_key()).decode()
        except (rsa.DecryptionError, binascii.Error):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__cant_decrypt_error},
            )
        return decrypted
