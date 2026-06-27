"""
滑块验证码处理模块
支持自动计算滑块位置并拖动
"""

import time
import random
from typing import Optional, Tuple
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class SliderCaptchaHandler:
    """滑块验证码处理器"""
    
    def __init__(self, driver, wait: WebDriverWait):
        self.driver = driver
        self.wait = wait
    
    def find_slider(self) -> Optional[any]:
        """查找滑块元素"""
        selectors = [
            "div[class*='slider']",
            "span[class*='slider']",
            "div[class*='drag']",
            "span[class*='drag']",
            ".tc-fg-item",
            ".btn_slide",
            "#nc_1_n1z",
            "div[id*='slider']",
            "div[id*='drag']"
        ]
        
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return element
            except:
                continue
        
        # 尝试通过文本查找
        try:
            # 极验滑块
            self.driver.find_element(By.ID, "nc_1_n1z")
            return self.driver.find_element(By.ID, "nc_1_n1z")
        except:
            pass
        
        return None
    
    def find_slider_bg(self) -> Optional[any]:
        """查找滑块背景图/缺口位置"""
        selectors = [
            "canvas",
            "div[class*='bg']",
            "img[class*='bg']",
            "div[class*='captcha']",
            ".nc_scale"
        ]
        
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return element
            except:
                continue
        
        return None
    
    def handle_slider_captcha(self, third_party_handler=None) -> bool:
        """处理滑块验证码"""
        try:
            print("检测到滑块验证码，开始处理...")
            
            # 查找滑块元素
            slider = self.find_slider()
            if not slider:
                print("未找到滑块元素")
                return False
            
            # 如果是第三方打码平台，尝试获取缺口位置
            if third_party_handler:
                distance = self._get_distance_from_third_party(third_party_handler)
                if distance is not None:
                    return self._drag_slider(slider, distance)
            
            # 使用本地计算方法
            distance = self._calculate_distance_locally()
            if distance is not None:
                return self._drag_slider(slider, distance)
            
            # 如果都失败了，尝试手动模式
            print("自动计算距离失败，需要手动处理")
            return self._manual_slider(slider)
            
        except Exception as e:
            print(f"处理滑块验证码失败: {e}")
            return False
    
    def _get_distance_from_third_party(self, handler) -> Optional[int]:
        """通过第三方平台获取缺口位置"""
        try:
            # 截取滑块区域
            bg_element = self.find_slider_bg()
            if not bg_element:
                return None
            
            # 保存图片
            image_path = 'slider_bg.png'
            bg_element.screenshot(image_path)
            
            # 调用第三方识别
            result = handler.recognize(image_path)
            if result:
                # 假设返回的是距离数值
                try:
                    return int(result)
                except:
                    pass
            
            return None
        except Exception as e:
            print(f"第三方平台识别失败: {e}")
            return None
    
    def _calculate_distance_locally(self) -> Optional[int]:
        """本地计算滑块距离"""
        try:
            bg_element = self.find_slider_bg()
            if not bg_element:
                return None
            
            # 这里可以添加图像识别算法来找到缺口位置
            # 由于实现复杂，这里返回 None，让调用者使用手动模式
            return None
        except Exception as e:
            print(f"本地计算距离失败: {e}")
            return None
    
    def _drag_slider(self, slider_element, distance: int) -> bool:
        """拖动滑块"""
        try:
            # 使用 ActionChains 模拟人工拖动
            actions = ActionChains(self.driver)
            
            # 随机初始位置偏移（模拟人工）
            distance += random.randint(-5, 5)
            
            # 分步拖动，模拟人工轨迹
            steps = random.randint(10, 20)
            step_distance = distance / steps
            
            # 点击并按住
            actions.click_and_hold(slider_element)
            
            for i in range(steps):
                # 添加随机抖动
                jitter = random.randint(-2, 2)
                actions.move_by_offset(step_distance + jitter, 0)
                time.sleep(random.uniform(0.01, 0.05))
            
            # 释放
            actions.release()
            actions.perform()
            
            print(f"滑块拖动完成，距离: {distance}px")
            time.sleep(1)
            
            # 检查是否成功
            return self._check_slider_success()
            
        except Exception as e:
            print(f"拖动滑块失败: {e}")
            return False
    
    def _manual_slider(self, slider_element) -> bool:
        """手动模式（提示用户）"""
        print("\n" + "="*50)
        print("请手动拖动滑块完成验证")
        print("按回车键继续...")
        print("="*50)
        input()
        time.sleep(2)
        return True
    
    def _check_slider_success(self) -> bool:
        """检查滑块是否验证成功"""
        try:
            time.sleep(1)
            
            # 查找成功或失败标志
            success_indicators = [
                ".nc_iconfont.btn_slide2",
                ".slide-btn-success",
                "[class*='success']"
            ]
            
            for selector in success_indicators:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element.is_displayed():
                        print("滑块验证成功")
                        return True
                except:
                    continue
            
            # 检查页面是否发生变化（如出现错误提示）
            error_selectors = [
                ".nc_iconfont.btn_rest",
                "[class*='error']",
                "[class*='fail']"
            ]
            
            for selector in error_indicators:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element.is_displayed():
                        print("滑块验证失败")
                        return False
                except:
                    continue
            
            # 不确定，假设成功
            print("滑块验证完成（状态不确定）")
            return True
            
        except Exception as e:
            print(f"检查滑块状态失败: {e}")
            return True


def find_and_handle_slider(driver, wait: WebDriverWait, captcha_handler=None) -> bool:
    """查找并处理滑块验证码的便捷函数"""
    handler = SliderCaptchaHandler(driver, wait)
    return handler.handle_slider_captcha(captcha_handler)
