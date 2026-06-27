"""
验证码平台基类
"""

from abc import ABC, abstractmethod
from typing import Optional


class BaseCaptchaPlatform(ABC):
    """验证码平台基类"""
    
    def __init__(self, username: str, password: str, soft_id: str):
        self.username = username
        self.password = password
        self.soft_id = soft_id
        self.last_captcha_id = None
    
    @abstractmethod
    def recognize(self, image_bytes: bytes) -> Optional[str]:
        """识别验证码图片字节"""
        pass
    
    @abstractmethod
    def report_error(self, captcha_id: str = "") -> bool:
        """报告识别错误"""
        pass
