"""
超级鹰打码平台 API 封装
官网: https://www.chaojiying.com/
"""

import requests
import json
from typing import Optional
from .base import BaseCaptchaPlatform


class ChaojiyingCaptcha(BaseCaptchaPlatform):
    """超级鹰打码平台"""
    
    BASE_URL = "http://upload.chaojiying.net/Upload/UploadCaptcha"
    
    def __init__(self, username: str, password: str, soft_id: str):
        super().__init__(username, password, soft_id)
        self.user_info = {}
    
    def recognize(self, image_bytes: bytes) -> Optional[str]:
        """识别验证码图片"""
        try:
            # 准备表单数据
            files = {
                'userfile': ('captcha.png', image_bytes, 'image/png')
            }
            data = {
                'user': self.username,
                'pass': self.password,
                'softid': self.soft_id,
                'codetype': '1902'  # 验证码类型，1902 代表4位英文数字混合
            }
            
            response = requests.post(
                self.BASE_URL,
                files=files,
                data=data,
                timeout=30
            )
            
            result = response.json()
            
            if result.get('err_no') == 0:
                captcha_id = result.get('pic_id')
                text = result.get('pic_str')
                self.last_captcha_id = captcha_id
                return text
            else:
                print(f"识别失败: {result.get('err_str')}")
                return None
        except Exception as e:
            print(f"识别请求异常: {e}")
            return None
    
    def report_error(self) -> bool:
        """报告识别错误"""
        if not self.last_captcha_id:
            return False
        
        try:
            url = "http://upload.chaojiying.net/Upload/ReportError"
            data = {
                'user': self.username,
                'pass': self.password,
                'softid': self.soft_id,
                'id': self.last_captcha_id
            }
            response = requests.post(url, data=data, timeout=10)
            result = response.json()
            return result.get('err_no') == 0
        except:
            return False
