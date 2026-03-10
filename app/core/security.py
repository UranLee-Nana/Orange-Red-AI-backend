import base64
import json
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import BusinessError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])


def decrypt_wx_data(session_key: str, encrypted_data: str, iv: str) -> dict:
    """解密微信加密数据（如手机号）。

    Args:
        session_key: 微信 session_key（Base64 编码）
        encrypted_data: 加密数据（Base64 编码）
        iv: 初始向量（Base64 编码）

    Returns:
        解密后的数据字典

    Raises:
        BusinessError: 解密失败或 appid 校验失败
    """
    try:
        # Base64 解码
        session_key_bytes = base64.b64decode(session_key)
        encrypted_data_bytes = base64.b64decode(encrypted_data)
        iv_bytes = base64.b64decode(iv)

        # AES-128-CBC 解密
        cipher = Cipher(
            algorithms.AES(session_key_bytes),
            modes.CBC(iv_bytes),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(encrypted_data_bytes) + decryptor.finalize()

        # 去除 PKCS7 padding
        padding_len = decrypted[-1]
        decrypted = decrypted[:-padding_len]

        # 解析 JSON
        data = json.loads(decrypted.decode('utf-8'))

        # 验证 appid
        if data.get("watermark", {}).get("appid") != settings.WX_APPID:
            raise BusinessError(
                code="WX_APPID_MISMATCH",
                message="appid 校验失败",
            )

        return data

    except json.JSONDecodeError:
        raise BusinessError(
            code="WX_DECRYPT_FAILED",
            message="解密数据格式错误",
        )
    except Exception as e:
        raise BusinessError(
            code="WX_DECRYPT_FAILED",
            message=f"微信数据解密失败: {str(e)}",
        )
