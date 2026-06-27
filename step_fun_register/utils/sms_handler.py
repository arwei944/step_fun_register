"""
短信验证码接收处理模块
支持多种短信验证码接收服务
"""

import time
import requests
import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class SMSHandlerBase(ABC):
    """短信处理器基类"""
    
    @abstractmethod
    def get_phone_number(self) -> str:
        """获取手机号"""
        pass
    
    @abstractmethod
    def get_sms_code(self, phone: str, timeout: int = 120) -> Optional[str]:
        """获取短信验证码"""
        pass
    
    @abstractmethod
    def release_phone(self, phone: str) -> bool:
        """释放手机号"""
        pass
    
    @abstractmethod
    def add_to_blacklist(self, phone: str) -> bool:
        """将手机号加入黑名单"""
        pass


class FiveSimHandler(SMSHandlerBase):
    """5sim 服务处理器
    官网：https://5sim.net/
    """
    
    BASE_URL = "https://5sim.net/v1"
    
    def __init__(self, api_key: str, country: str = "any", operator: str = "any"):
        self.api_key = api_key
        self.country = country
        self.operator = operator
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Accept': 'application/json'
        }
        self.current_phone = None
        self.current_order_id = None
    
    def get_phone_number(self) -> str:
        """获取手机号"""
        try:
            # 购买号码
            url = f"{self.BASE_URL}/user/buy/activation/{self.country}/{self.operator}/any"
            response = requests.get(url, headers=self.headers, timeout=30)
            result = response.json()
            
            if result.get('status') == 'PENDING':
                self.current_order_id = result.get('id')
                phone = result.get('phone', '')
                self.current_phone = phone
                return phone
            else:
                print(f"获取手机号失败: {result}")
                return ""
        except Exception as e:
            print(f"获取手机号异常: {e}")
            return ""
    
    def get_sms_code(self, phone: str, timeout: int = 120) -> Optional[str]:
        """获取短信验证码（轮询方式）"""
        if not self.current_order_id:
            print("没有进行中的订单")
            return None
        
        start_time = time.time()
        check_interval = 5
        
        while time.time() - start_time < timeout:
            try:
                # 查询验证码状态
                url = f"{self.BASE_URL}/user/check/{self.current_order_id}"
                response = requests.get(url, headers=self.headers, timeout=10)
                result = response.json()
                
                status = result.get('status')
                
                if status == 'PENDING':
                    # 等待中
                    print(f"等待短信验证码... ({int(time.time() - start_time)}秒)")
                    time.sleep(check_interval)
                elif status == 'RECEIVED':
                    # 已收到验证码
                    sms_text = result.get('text', '')
                    code = self._extract_code_from_sms(sms_text)
                    if code:
                        print(f"收到短信验证码: {code}")
                        return code
                    else:
                        print(f"无法从短信中提取验证码: {sms_text}")
                        time.sleep(check_interval)
                elif status == 'TIMEOUT':
                    print("获取验证码超时")
                    return None
                elif status == 'CANCELED':
                    print("订单已取消")
                    return None
                else:
                    time.sleep(check_interval)
                    
            except Exception as e:
                print(f"查询验证码失败: {e}")
                time.sleep(check_interval)
        
        print(f"等待 {timeout} 秒后未收到验证码")
        return None
    
    def _extract_code_from_sms(self, sms_text: str) -> Optional[str]:
        """从短信文本中提取验证码"""
        # 常见的验证码模式：4-6 位数字
        patterns = [
            r'\b\d{4,6}\b',  # 4-6 位数字
            r'code[:\s]+(\d{4,6})',  # code: 123456
            r'验证码[:\s]*(\d{4,6})',  # 验证码：123456
            r'verification code[:\s]*(\d{4,6})',  # verification code: 123456
        ]
        
        for pattern in patterns:
            match = re.search(pattern, sms_text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def release_phone(self, phone: str) -> bool:
        """释放手机号"""
        try:
            if self.current_order_id:
                url = f"{self.BASE_URL}/user/release/{self.current_order_id}"
                response = requests.get(url, headers=self.headers, timeout=10)
                result = response.json()
                return result.get('status') == 'OK'
        except:
            pass
        return False
    
    def add_to_blacklist(self, phone: str) -> bool:
        """将手机号加入黑名单"""
        try:
            if self.current_order_id:
                url = f"{self.BASE_URL}/user/ban/{self.current_order_id}"
                response = requests.get(url, headers=self.headers, timeout=10)
                result = response.json()
                return result.get('status') == 'OK'
        except:
            pass
        return False


class SMSActivateHandler(SMSHandlerBase):
    """sms-activate 服务处理器
    官网：https://sms-activate.org/
    """
    
    BASE_URL = "https://api.sms-activate.org/stubs/handler_api.php"
    
    def __init__(self, api_key: str, country: str = "0", operator: str = "any"):
        self.api_key = api_key
        self.country = country
        self.operator = operator
        self.current_phone = None
        self.current_order_id = None
    
    def get_phone_number(self) -> str:
        """获取手机号"""
        try:
            # 获取号码
            params = {
                'api_key': self.api_key,
                'action': 'getNumber',
                'service': 'go',
                'country': self.country,
                'operator': self.operator
            }
            response = requests.get(self.BASE_URL, params=params, timeout=30)
            result = response.text
            
            # 返回格式：ACCESS_NUMBER:order_id:phone_number
            if result.startswith('ACCESS_NUMBER'):
                parts = result.split(':')
                self.current_order_id = parts[1]
                phone = parts[2]
                self.current_phone = phone
                return phone
            else:
                print(f"获取手机号失败: {result}")
                return ""
        except Exception as e:
            print(f"获取手机号异常: {e}")
            return ""
    
    def get_sms_code(self, phone: str, timeout: int = 120) -> Optional[str]:
        """获取短信验证码"""
        if not self.current_order_id:
            return None
        
        start_time = time.time()
        check_interval = 5
        
        while time.time() - start_time < timeout:
            try:
                params = {
                    'api_key': self.api_key,
                    'action': 'getStatus',
                    'id': self.current_order_id
                }
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                result = response.text
                
                if result.startswith('STATUS_OK'):
                    # 已收到验证码
                    code = result.split(':')[1]
                    print(f"收到短信验证码: {code}")
                    return code
                elif result == 'STATUS_WAIT_CODE':
                    print(f"等待短信验证码... ({int(time.time() - start_time)}秒)")
                    time.sleep(check_interval)
                else:
                    print(f"状态: {result}")
                    time.sleep(check_interval)
                    
            except Exception as e:
                print(f"查询验证码失败: {e}")
                time.sleep(check_interval)
        
        return None
    
    def release_phone(self, phone: str) -> bool:
        """释放手机号"""
        try:
            if self.current_order_id:
                params = {
                    'api_key': self.api_key,
                    'action': 'setStatus',
                    'id': self.current_order_id,
                    'status': 8  # 释放号码
                }
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                return response.text == 'ACCESS_CANCEL'
        except:
            pass
        return False
    
    def add_to_blacklist(self, phone: str) -> bool:
        """将手机号加入黑名单"""
        try:
            if self.current_order_id:
                params = {
                    'api_key': self.api_key,
                    'action': 'setStatus',
                    'id': self.current_order_id,
                    'status': 6  # 加入黑名单
                }
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                return response.text == 'ACCESS_BAN'
        except:
            pass
        return False


class ManualSMSHandler(SMSHandlerBase):
    """手动短信验证码处理（使用真实手机号）"""
    
    def __init__(self, phone: str):
        self.phone = phone
    
    def get_phone_number(self) -> str:
        return self.phone
    
    def get_sms_code(self, phone: str, timeout: int = 120) -> Optional[str]:
        """手动输入短信验证码"""
        print(f"\n{'='*50}")
        print(f"请查看手机 {phone} 的短信")
        print(f"请在 {timeout} 秒内输入收到的验证码")
        print(f"{'='*50}")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                code = input("短信验证码: ").strip()
                if code and code.isdigit():
                    return code
            except:
                pass
            time.sleep(1)
        
        return None
    
    def release_phone(self, phone: str) -> bool:
        return True
    
    def add_to_blacklist(self, phone: str) -> bool:
        return True


def create_sms_handler(config: Dict[str, Any]) -> SMSHandlerBase:
    """根据配置创建短信处理器"""
    handler_type = config.get('type', 'manual')
    
    if handler_type == '5sim':
        return FiveSimHandler(
            api_key=config.get('api_key', ''),
            country=config.get('country', 'any'),
            operator=config.get('operator', 'any')
        )
    elif handler_type == 'sms_activate':
        return SMSActivateHandler(
            api_key=config.get('api_key', ''),
            country=config.get('country', '0'),
            operator=config.get('operator', 'any')
        )
    elif handler_type == 'manual':
        return ManualSMSHandler(
            phone=config.get('phone', '')
        )
    else:
        raise ValueError(f"不支持的短信处理器类型: {handler_type}")


if __name__ == "__main__":
    # 测试
    print("短信验证码接收模块测试")
    
    # 手动模式测试
    handler = ManualSMSHandler("+8613800000000")
    phone = handler.get_phone_number()
    print(f"手机号: {phone}")
