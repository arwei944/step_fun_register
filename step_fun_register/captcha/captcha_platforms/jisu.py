"""
极速打码平台 API 封装
官网: https://www.geetest.com/
"""

import requests
import json
from typing import Optional
from .base import BaseCaptchaPlatform


class JisuCaptcha(BaseCaptchaPlatform):
    """极速打码平台（geetest）"""
    
    BASE_URL = "http://api.geetest.com"
    
    def __init__(self, username: str, password: str, soft_id: str):
        super().__init__(username, password, soft_id)
        self.access_token = None
    
    def _get_access_token(self) -> bool:
        """获取 access_token"""
        try:
            url = f"{self.BASE_URL}/getaccess.php"
            params = {
                'username': self.username,
                'password': self.password,
                'softid': self.soft_id
            }
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if result.get('code') == 0:
                self.access_token = result.get('access_token')
                return True
            else:
                print(f"获取 access_token 失败: {result.get('msg')}")
                return False
        except Exception as e:
            print(f"获取 access_token 异常: {e}")
            return False
    
    def recognize(self, image_bytes: bytes) -> Optional[str]:
        """识别验证码图片"""
        if not self.access_token and not self._get_access_token():
            return None
        
        try:
            url = f"{self.BASE_URL}/recognize.php"
            
            # 准备请求参数
            files = {
                'image': ('captcha.png', image_bytes, 'image/png')
            }
            data = {
                'access_token': self.access_token,
                'type': '3000',  # 验证码类型，3000 代表通用数字字母
                'len': 4        # 验证码长度
            }
            
            response = requests.post(url, files=files, data=data, timeout=30)
            result = response.json()
            
            if result.get('code') == 0:
                return result.get('data', {}).get('result')
            else:
                print(f"识别失败: {result.get('msg')}")
                return None
        except Exception as e:
            print(f"识别请求异常: {e}")
            return None
    
    def report_error(self, captcha_id: str = "") -> bool:
        """报告识别错误"""
        try:
            url = f"{self.BASE_URL}/report.php"
            params = {
                'access_token': self.access_token,
                'id': captcha_id
            }
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            return result.get('code') == 0
        except:
            return False
