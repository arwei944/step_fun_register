"""
邮件接收处理模块
支持多种临时邮箱服务
"""

import time
import random
import string
import requests
import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class EmailHandlerBase(ABC):
    """邮件处理器基类"""
    
    @abstractmethod
    def create_inbox(self) -> Dict[str, Any]:
        """创建临时邮箱，返回邮箱地址和必要信息"""
        pass
    
    @abstractmethod
    def get_verification_code(self, email: str, timeout: int = 120) -> Optional[str]:
        """获取验证码"""
        pass
    
    @abstractmethod
    def delete_inbox(self, email: str) -> bool:
        """删除临时邮箱"""
        pass


class TempMailPlusHandler(EmailHandlerBase):
    """TempMail.plus 服务处理器"""
    
    BASE_URL = "https://api.tempmail.plus"
    
    def __init__(self, api_key: str = ""):
        self.api_key = api_key
    
    def create_inbox(self) -> Dict[str, Any]:
        """创建临时邮箱"""
        try:
            # 生成随机域名
            domains = ["mailto.plus", "fexbox.org", "minbox.net"]
            domain = random.choice(domains)
            
            # 生成随机用户名
            username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
            email = f"{username}@{domain}"
            
            return {
                "email": email,
                "username": username,
                "domain": domain
            }
        except Exception as e:
            print(f"创建临时邮箱失败: {e}")
            # 回退到简单方案
            return self._fallback_inbox()
    
    def _fallback_inbox(self) -> Dict[str, Any]:
        """备用邮箱生成方案"""
        import secrets
        domain = "tempmail.plus"
        username = secrets.token_hex(8)
        email = f"{username}@{domain}"
        return {"email": email, "username": username}
    
    def get_verification_code(self, email: str, timeout: int = 120) -> Optional[str]:
        """获取验证码（轮询方式）"""
        start_time = time.time()
        check_interval = 5
        
        while time.time() - start_time < timeout:
            try:
                # 这里需要根据具体 API 实现邮件获取逻辑
                # 由于 tempmail.plus 需要登录，实际使用可能需要浏览器自动化
                print(f"等待 {email} 的验证码邮件...")
                time.sleep(check_interval)
                
                # TODO: 实现实际的邮件获取逻辑
                # 这里返回 None 表示需要手动确认或其他方式
                return None
                
            except Exception as e:
                print(f"获取邮件失败: {e}")
                time.sleep(check_interval)
        
        print(f"等待 {timeout} 秒后未收到验证码")
        return None
    
    def delete_inbox(self, email: str) -> bool:
        """删除临时邮箱"""
        # 实际实现
        return True


class ManualEmailHandler(EmailHandlerBase):
    """手动邮箱处理（使用真实邮箱）"""
    
    def __init__(self, email: str, password: str = ""):
        self.email = email
        self.password = password
    
    def create_inbox(self) -> Dict[str, Any]:
        return {
            "email": self.email,
            "username": self.email.split('@')[0],
            "manual": True
        }
    
    def get_verification_code(self, email: str, timeout: int = 120) -> Optional[str]:
        """手动输入验证码"""
        print(f"\n请查看邮箱 {email} 的收件箱")
        print(f"请在 {timeout} 秒内输入收到的验证码: ")
        
        # 等待用户输入
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                code = input("验证码: ").strip()
                if code and code.isdigit():
                    return code
            except:
                pass
            time.sleep(1)
        
        return None
    
    def delete_inbox(self, email: str) -> bool:
        return True


def create_email_handler(config: Dict[str, Any]) -> EmailHandlerBase:
    """根据配置创建邮件处理器"""
    handler_type = config.get('type', 'manual')
    
    if handler_type == 'tempmail':
        return TempMailPlusHandler(config.get('api_key', ''))
    elif handler_type == 'manual':
        return ManualEmailHandler(
            config.get('email', ''),
            config.get('password', '')
        )
    else:
        raise ValueError(f"不支持的邮件处理器类型: {handler_type}")


if __name__ == "__main__":
    # 测试
    import string
    handler = TempMailPlusHandler()
    inbox = handler.create_inbox()
    print(f"创建邮箱: {inbox}")
