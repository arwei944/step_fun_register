"""
Step Fun 自动注册工具主程序
支持自动处理图像验证码
"""

import os
import sys
import json
import time
import random
import string
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime

# 第三方库
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException
)

# 尝试导入 undetected-chromedriver
try:
    import undetected_chromedriver as uc
    UC_AVAILABLE = True
except ImportError:
    UC_AVAILABLE = False

# 本地模块
from utils.account_generator import generate_batch
from utils.email_handler import create_email_handler
from utils.sms_handler import create_sms_handler
from captcha import create_captcha_handler, find_and_handle_slider

# 配置文件路径
CONFIG_DIR = Path(__file__).parent / "config"
CONFIG_FILE = CONFIG_DIR / "config.yaml"


class StepFunRegister:
    """Step Fun 自动注册器"""
    
    # Step Fun 注册页面 URL
    REGISTER_URL = "https://platform.stepfun.com/register"
    
    def __init__(self, config_path: str = None):
        """初始化注册器"""
        self.config = self._load_config(config_path)
        self.driver = None
        self.accounts: List[Dict] = []
        self.current_account = None
        self.wait = None
        
    def _load_config(self, config_path: str = None) -> Dict:
        """加载配置文件"""
        if not config_path:
            config_path = CONFIG_FILE
        
        try:
            import yaml
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except ImportError:
            print("警告: 未安装 pyyaml，使用默认配置")
            return self._default_config()
        except Exception as e:
            print(f"加载配置文件失败: {e}，使用默认配置")
            return self._default_config()
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            'browser': {
                'headless': False,
                'window_size': '1920,1080',
                'user_agent': '',
                'proxy': ''
            },
            'account': {
                'method': 'phone',
                'phone': {},
                'email': {}
            },
            'captcha': {
                'mode': 'manual',
                'manual': {'timeout': 120}
            },
            'registration': {
                'max_retries': 3,
                'retry_delay': 5
            },
            'output': {
                'save_dir': './accounts',
                'file_format': 'json'
            }
        }
    
    def _init_browser(self) -> webdriver.Chrome:
        """初始化浏览器"""
        browser_config = self.config.get('browser', {})
        
        if UC_AVAILABLE:
            # 使用 undetected-chromedriver
            options = uc.ChromeOptions()
            
            if browser_config.get('headless', False):
                options.add_argument('--headless')
            
            options.add_argument(f"--window-size={browser_config.get('window_size', '1920,1080')}")
            
            # 禁用自动化标识
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option('excludeSwitches', ['enable-automation'])
            options.add_experimental_option('useAutomationExtension', False)
            
            # 代理设置
            proxy = browser_config.get('proxy', '')
            if proxy:
                options.add_argument(f'--proxy-server={proxy}')
            
            # 随机 UA
            user_agent = browser_config.get('user_agent', '')
            if not user_agent:
                user_agent = self._get_random_ua()
            options.add_argument(f'--user-agent={user_agent}')
            
            driver = uc.Chrome(options=options)
            
        else:
            # 使用标准 Selenium
            options = Options()
            
            if browser_config.get('headless', False):
                options.add_argument('--headless')
            
            options.add_argument(f"--window-size={browser_config.get('window_size', '1920,1080')}")
            
            # 禁用自动化标识
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option('excludeSwitches', ['enable-automation'])
            options.add_experimental_option('useAutomationExtension', False)
            
            # 代理
            proxy = browser_config.get('proxy', '')
            if proxy:
                options.add_argument(f'--proxy-server={proxy}')
            
            # UA
            user_agent = browser_config.get('user_agent', '')
            if not user_agent:
                user_agent = self._get_random_ua()
            options.add_argument(f'--user-agent={user_agent}')
            
            # 查找 ChromeDriver
            service = Service()
            driver = webdriver.Chrome(service=service, options=options)
        
        # 设置等待
        self.wait = WebDriverWait(driver, 10)
        return driver
    
    def _get_random_ua(self) -> str:
        """获取随机 User-Agent"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        ]
        return random.choice(user_agents)
    
    def start(self):
        """启动注册器"""
        print("="*60)
        print("Step Fun 自动注册工具")
        print("="*60)
        
        try:
            self.driver = self._init_browser()
            print("浏览器启动成功")
            
            # 循环注册账号
            max_accounts = self.config.get('max_accounts', 1)
            
            for i in range(max_accounts):
                print(f"\n{'='*60}")
                print(f"开始注册第 {i+1}/{max_accounts} 个账号")
                print(f"{'='*60}")
                
                success = self._register_one_account()
                
                if success:
                    self._save_account()
                    print(f"第 {i+1} 个账号注册成功！")
                else:
                    print(f"第 {i+1} 个账号注册失败")
                
                # 间隔一段时间再注册下一个
                if i < max_accounts - 1:
                    delay = random.randint(30, 60)
                    print(f"等待 {delay} 秒后继续...")
                    time.sleep(delay)
            
        except KeyboardInterrupt:
            print("\n用户中断")
        except Exception as e:
            print(f"运行出错: {e}")
        finally:
            self._cleanup()
    
    def _register_one_account(self) -> bool:
        """注册单个账号"""
        max_retries = self.config.get('registration', {}).get('max_retries', 3)
        retry_delay = self.config.get('registration', {}).get('retry_delay', 5)
        
        for attempt in range(max_retries):
            try:
                # 1. 生成账号信息
                self.current_account = self._generate_account_info()
                
                # 2. 打开注册页面
                if not self._open_register_page():
                    continue
                
                # 3. 填写注册表单
                if not self._fill_registration_form():
                    continue
                
                # 4. 处理滑块验证码（如果有）
                if not self._handle_slider_captcha():
                    continue
                
                # 5. 处理图像验证码（如果有）
                if not self._handle_image_captcha():
                    continue
                
                # 6. 获取并填写短信验证码（手机号注册模式）
                if self.current_account.get('method') == 'phone':
                    if not self._handle_sms_verification():
                        continue
                
                # 7. 完成注册
                if self._complete_registration():
                    return True
                
            except Exception as e:
                print(f"注册尝试 {attempt+1} 失败: {e}")
                time.sleep(retry_delay)
        
        return False
    
    def _generate_account_info(self) -> Dict:
        """生成账号信息"""
        account_method = self.config.get('account', {}).get('method', 'phone')
        
        if account_method == 'email':
            # 生成邮箱账号
            email_config = self.config.get('account', {}).get('email', {})
            email_handler = create_email_handler({
                'type': email_config.get('domain', 'manual'),
                'email': email_config.get('address', ''),
                'password': email_config.get('password', '')
            })
            inbox = email_handler.create_inbox()
            
            account = {
                'email': inbox['email'],
                'password': generate_batch(1)[0]['password'],
                'method': 'email',
                'created_at': datetime.now().isoformat()
            }
        else:
            # 生成手机号账号
            account = generate_batch(1)[0]
            account['method'] = 'phone'
        
        # 添加状态
        account['status'] = 'pending'
        account['attempts'] = 0
        
        return account
    
    def _open_register_page(self) -> bool:
        """打开注册页面"""
        try:
            self.driver.get(self.REGISTER_URL)
            time.sleep(2)
            
            # 等待页面加载
            self.wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # 检查是否需要登录（有时会自动跳转到登录页）
            current_url = self.driver.current_url
            if 'login' in current_url.lower():
                print("页面跳转到登录页，尝试返回注册页...")
                self.driver.get(self.REGISTER_URL)
                time.sleep(2)
            
            return True
        except Exception as e:
            print(f"打开注册页面失败: {e}")
            return False
    
    def _fill_registration_form(self) -> bool:
        """填写注册表单"""
        try:
            # 根据注册方式填写不同字段
            if self.current_account['method'] == 'email':
                return self._fill_email_form()
            else:
                return self._fill_phone_form()
        except Exception as e:
            print(f"填写表单失败: {e}")
            return False
    
    def _fill_email_form(self) -> bool:
        """填写邮箱注册表单"""
        try:
            # 填写邮箱
            email_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "email"))
            )
            email_input.clear()
            email_input.send_keys(self.current_account['email'])
            
            # 填写密码
            password_input = self.driver.find_element(By.ID, "password")
            password_input.clear()
            password_input.send_keys(self.current_account['password'])
            
            # 确认密码（如果有）
            try:
                confirm_input = self.driver.find_element(By.ID, "confirmPassword")
                confirm_input.clear()
                confirm_input.send_keys(self.current_account['password'])
            except NoSuchElementException:
                pass
            
            print(f"已填写邮箱: {self.current_account['email']}")
            return True
            
        except TimeoutException:
            print("未找到邮箱输入框")
            return False
        except Exception as e:
            print(f"填写邮箱表单失败: {e}")
            return False
    
    def _fill_phone_form(self) -> bool:
        """填写手机号注册表单"""
        try:
            # 填写手机号
            phone_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "phone"))
            )
            phone_input.clear()
            phone_input.send_keys(self.current_account['phone'])
            
            # 填写密码
            password_input = self.driver.find_element(By.ID, "password")
            password_input.clear()
            password_input.send_keys(self.current_account['password'])
            
            print(f"已填写手机号: {self.current_account['phone']}")
            return True
            
        except TimeoutException:
            print("未找到手机号输入框")
            return False
        except Exception as e:
            print(f"填写手机号表单失败: {e}")
            return False
    
    def _handle_image_captcha(self) -> bool:
        """处理图像验证码"""
        try:
            # 查找验证码图片
            captcha_img = self._find_captcha_image()
            if not captcha_img:
                print("未找到图像验证码，可能不需要验证码")
                return True
            
            # 获取验证码图片
            captcha_path = self._save_captcha_image(captcha_img)
            
            # 识别验证码
            captcha_text = self._recognize_captcha(captcha_path)
            if not captcha_text:
                print("验证码识别失败")
                return False
            
            # 填写验证码
            return self._fill_image_captcha(captcha_text)
            
        except Exception as e:
            print(f"处理图像验证码失败: {e}")
            return False
    
    def _find_captcha_image(self) -> Optional[any]:
        """查找图像验证码图片元素"""
        # 常见的验证码图片选择器
        selectors = [
            "img.captcha",
            "img[id*='captcha']",
            "img[class*='captcha']",
            "img[src*='captcha']",
            "img[src*='verify']",
            "img[src*='code']",
            "#captchaImg",
            ".captcha-img"
        ]
        
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return element
            except:
                continue
        
        # 尝试查找所有图片，找到看起来像验证码的
        try:
            images = self.driver.find_elements(By.TAG_NAME, "img")
            for img in images:
                src = img.get_attribute('src') or ''
                if any(keyword in src.lower() for keyword in ['captcha', 'verify', 'code', 'kaptcha']):
                    if img.is_displayed():
                        return img
        except:
            pass
        
        return None
    
    def _save_captcha_image(self, captcha_element) -> str:
        """保存验证码图片到本地"""
        try:
            # 获取图片的 base64 数据
            src = captcha_element.get_attribute('src')
            
            if src and src.startswith('data:image'):
                # 直接是 base64 编码的图片
                import base64
                img_data = base64.b64decode(src.split(',', 1)[1])
                captcha_path = 'captcha_current.png'
                with open(captcha_path, 'wb') as f:
                    f.write(img_data)
            else:
                # 需要截图
                captcha_path = 'captcha_current.png'
                captcha_element.screenshot(captcha_path)
            
            print(f"验证码图片已保存: {captcha_path}")
            return captcha_path
            
        except Exception as e:
            print(f"保存验证码图片失败: {e}")
            # 尝试整页截图
            self.driver.save_screenshot('page_screenshot.png')
            return 'page_screenshot.png'
    
    def _recognize_captcha(self, image_path: str) -> Optional[str]:
        """识别验证码"""
        captcha_config = self.config.get('captcha', {})
        handler = create_captcha_handler(captcha_config)
        
        return handler.recognize(image_path)
    
    def _fill_image_captcha(self, captcha_text: str) -> bool:
        """填写图像验证码"""
        try:
            # 查找验证码输入框
            captcha_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "captcha"))
            )
            captcha_input.clear()
            captcha_input.send_keys(captcha_text)
            
            print(f"已填写图像验证码: {captcha_text}")
            return True
        except TimeoutException:
            print("未找到图像验证码输入框")
            return False
        except Exception as e:
            print(f"填写图像验证码失败: {e}")
            return False
    
    def _handle_slider_captcha(self) -> bool:
        """处理滑块验证码"""
        try:
            # 检查是否启用了滑块验证处理
            slider_config = self.config.get('captcha', {}).get('slider', {})
            if not slider_config.get('enabled', True):
                return True
            
            # 获取第三方验证码处理器（用于识别缺口位置）
            captcha_handler = None
            captcha_mode = self.config.get('captcha', {}).get('mode', 'manual')
            if captcha_mode == 'third_party':
                captcha_handler = create_captcha_handler(self.config.get('captcha', {}))
            
            # 使用滑块处理模块
            return find_and_handle_slider(self.driver, self.wait, captcha_handler)
            
        except Exception as e:
            print(f"处理滑块验证码失败: {e}")
            return False
    
    def _handle_sms_verification(self) -> bool:
        """处理短信验证码"""
        try:
            # 检查是否需要短信验证
            sms_input = self._find_sms_input()
            if not sms_input:
                print("未找到短信验证码输入框，可能不需要短信验证")
                return True
            
            # 点击"获取验证码"按钮
            if not self._click_send_sms_button():
                print("点击发送短信按钮失败")
                return False
            
            # 获取手机号
            phone = self.current_account.get('phone', '')
            if not phone:
                print("账号信息中没有手机号")
                return False
            
            # 接收短信验证码
            sms_code = self._receive_sms_code(phone)
            if not sms_code:
                print("获取短信验证码失败")
                return False
            
            # 填写短信验证码
            return self._fill_sms_code(sms_code)
            
        except Exception as e:
            print(f"处理短信验证码失败: {e}")
            return False
    
    def _find_sms_input(self) -> Optional[any]:
        """查找短信验证码输入框"""
        selectors = [
            "input[id*='sms']",
            "input[id*='code']",
            "input[placeholder*='验证码']",
            "input[placeholder*='短信']",
            "input[name*='sms']",
            "input[name*='code']",
            ".sms-input"
        ]
        
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return element
            except:
                continue
        
        return None
    
    def _click_send_sms_button(self) -> bool:
        """点击发送短信按钮"""
        selectors = [
            "button[id*='sendSms']",
            "button[class*='sms']",
            "a[class*='sms']",
            "button:contains('获取验证码')",
            "button:contains('发送验证码')"
        ]
        
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed() and element.is_enabled():
                    element.click()
                    print("已点击发送短信按钮")
                    time.sleep(1)
                    return True
            except:
                continue
        
        # 尝试通过文本查找
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                text = btn.text.strip()
                if any(keyword in text for keyword in ['获取验证码', '发送验证码', '获取短信']):
                    if btn.is_displayed() and btn.is_enabled():
                        btn.click()
                        print("已点击发送短信按钮")
                        time.sleep(1)
                        return True
        except:
            pass
        
        return False
    
    def _receive_sms_code(self, phone: str) -> Optional[str]:
        """接收短信验证码"""
        sms_config = self.config.get('account', {}).get('phone', {})
        handler = create_sms_handler(sms_config)
        
        # 获取手机号（如果使用自动服务）
        if sms_config.get('sms_service') != 'manual':
            actual_phone = handler.get_phone_number()
            if actual_phone:
                self.current_account['phone'] = actual_phone
                phone = actual_phone
            else:
                print("获取手机号失败")
                return None
        
        # 获取验证码
        timeout = sms_config.get('timeout', 120)
        code = handler.get_sms_code(phone, timeout)
        
        # 释放手机号
        handler.release_phone(phone)
        
        return code
    
    def _fill_sms_code(self, sms_code: str) -> bool:
        """填写短信验证码"""
        try:
            sms_input = self._find_sms_input()
            if not sms_input:
                print("未找到短信验证码输入框")
                return False
            
            sms_input.clear()
            sms_input.send_keys(sms_code)
            
            print(f"已填写短信验证码: {sms_code}")
            return True
        except Exception as e:
            print(f"填写短信验证码失败: {e}")
            return False
    
    def _complete_registration(self) -> bool:
        """完成注册流程"""
        try:
            # 点击注册按钮
            submit_btn = self.wait.until(
                EC.element_to_be_clickable((By.ID, "submit"))
            )
            submit_btn.click()
            
            # 等待结果
            time.sleep(3)
            
            # 检查是否注册成功
            current_url = self.driver.current_url
            
            # 成功标志：跳转到首页、仪表盘或显示成功消息
            success_indicators = [
                'dashboard',
                'home',
                'welcome',
                'success'
            ]
            
            if any(indicator in current_url.lower() for indicator in success_indicators):
                self.current_account['status'] = 'success'
                return True
            
            # 检查是否有成功消息
            try:
                success_msg = self.driver.find_element(By.CLASS_NAME, "success-message")
                if success_msg.is_displayed():
                    self.current_account['status'] = 'success'
                    return True
            except:
                pass
            
            # 检查错误消息
            error_msg = self._get_error_message()
            if error_msg:
                print(f"注册失败: {error_msg}")
                self.current_account['status'] = 'failed'
                self.current_account['error'] = error_msg
                return False
            
            # 不确定是否成功，假设成功
            self.current_account['status'] = 'success'
            return True
            
        except TimeoutException:
            print("注册按钮未找到或超时")
            return False
        except Exception as e:
            print(f"完成注册失败: {e}")
            return False
    
    def _get_error_message(self) -> Optional[str]:
        """获取页面错误消息"""
        error_selectors = [
            ".error-message",
            ".alert-danger",
            "[class*='error']",
            "[role='alert']"
        ]
        
        for selector in error_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements:
                    if elem.is_displayed():
                        text = elem.text.strip()
                        if text:
                            return text
            except:
                continue
        
        return None
    
    def _save_account(self):
        """保存账号信息"""
        if not self.current_account:
            return
        
        self.accounts.append(self.current_account)
        
        # 创建保存目录
        save_dir = self.config.get('output', {}).get('save_dir', './accounts')
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        
        # 根据格式保存
        file_format = self.config.get('output', {}).get('file_format', 'json')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if file_format == 'json':
            filepath = Path(save_dir) / f"accounts_{timestamp}.json"
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.accounts, f, ensure_ascii=False, indent=2)
        
        elif file_format == 'csv':
            import csv
            filepath = Path(save_dir) / f"accounts_{timestamp}.csv"
            if self.accounts:
                with open(filepath, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=self.accounts[0].keys())
                    writer.writeheader()
                    writer.writerows(self.accounts)
        
        elif file_format == 'txt':
            filepath = Path(save_dir) / f"accounts_{timestamp}.txt"
            with open(filepath, 'w', encoding='utf-8') as f:
                for acc in self.accounts:
                    f.write(f"邮箱: {acc.get('email', 'N/A')}\n")
                    f.write(f"密码: {acc.get('password', 'N/A')}\n")
                    f.write(f"状态: {acc.get('status', 'N/A')}\n")
                    f.write("-" * 40 + "\n")
        
        print(f"账号信息已保存到: {filepath}")
    
    def _cleanup(self):
        """清理资源"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        
        # 清理临时文件
        temp_files = [
            'captcha_current.png', 
            'page_screenshot.png', 
            'temp_captcha.png',
            'temp_captcha_view.png',
            'slider_bg.png'
        ]
        for f in temp_files:
            if os.path.exists(f):
                os.remove(f)


def main():
    """主入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Step Fun 自动注册工具')
    parser.add_argument('--config', '-c', help='配置文件路径')
    parser.add_argument('--count', '-n', type=int, default=1, help='注册账号数量')
    parser.add_argument('--method', '-m', choices=['phone', 'email'], help='注册方式')
    parser.add_argument('--captcha-mode', choices=['local_ocr', 'manual', 'third_party'], help='验证码处理模式')
    parser.add_argument('--sms-service', choices=['5sim', 'sms_activate', 'manual'], help='短信验证码接收服务')
    
    args = parser.parse_args()
    
    # 创建注册器
    register = StepFunRegister(config_path=args.config)
    
    # 应用命令行参数
    if args.count:
        register.config['max_accounts'] = args.count
    if args.method:
        register.config['account']['method'] = args.method
    if args.captcha_mode:
        register.config['captcha']['mode'] = args.captcha_mode
    if args.sms_service:
        register.config['account']['phone']['sms_service'] = args.sms_service
    
    # 启动
    register.start()


if __name__ == "__main__":
    main()
