"""
图像验证码处理模块
支持多种验证码识别方式：
1. 本地 OCR（ddddocr、Tesseract）
2. 手动输入
3. 第三方打码平台（超级鹰、极速、若快）
"""

import os
import time
import base64
import io
from typing import Optional, Tuple
from PIL import Image
from io import BytesIO


class CaptchaHandlerBase(ABC):
    """验证码处理器基类"""
    
    @abstractmethod
    def recognize(self, image_path: str) -> Optional[str]:
        """识别验证码图片，返回识别结果"""
        pass
    
    @abstractmethod
    def recognize_base64(self, image_base64: str) -> Optional[str]:
        """识别 base64 编码的验证码图片"""
        pass
    
    @abstractmethod
    def report_error(self, image_path: str) -> bool:
        """报告识别错误（用于机器学习平台优化）"""
        pass


class LocalOCRHandler(CaptchaHandlerBase):
    """本地 OCR 处理器"""
    
    def __init__(self, use_ddddocr: bool = True, tesseract_path: str = ""):
        self.use_ddddocr = use_ddddocr
        self.tesseract_path = tesseract_path
        self.ocr_engine = None
        
        if use_ddddocr:
            self._init_ddddocr()
        elif tesseract_path:
            self._init_tesseract()
    
    def _init_ddddocr(self):
        """初始化 ddddocr"""
        try:
            import ddddocr
            self.ocr_engine = ddddocr.DdddOcr(show_ad=False)
            print("ddddocr 初始化成功")
        except ImportError:
            print("警告: 未安装 ddddocr，请运行: pip install ddddocr")
            self.use_ddddocr = False
        except Exception as e:
            print(f"ddddocr 初始化失败: {e}")
            self.use_ddddocr = False
    
    def _init_tesseract(self):
        """初始化 Tesseract"""
        try:
            import pytesseract
            if self.tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
            self.ocr_engine = pytesseract
            print("Tesseract 初始化成功")
        except ImportError:
            print("警告: 未安装 pytesseract，请运行: pip install pytesseract")
        except Exception as e:
            print(f"Tesseract 初始化失败: {e}")
    
    def _preprocess_image(self, image_path: str) -> Image.Image:
        """预处理图片"""
        img = Image.open(image_path)
        
        # 转换为灰度图
        img = img.convert('L')
        
        # 二值化
        threshold = 128
        img = img.point(lambda p: 255 if p > threshold else 0)
        
        # 调整大小（如果太小）
        width, height = img.size
        if width < 50 or height < 20:
            img = img.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
        
        return img
    
    def recognize(self, image_path: str) -> Optional[str]:
        """识别验证码"""
        if not os.path.exists(image_path):
            print(f"图片不存在: {image_path}")
            return None
        
        try:
            img = self._preprocess_image(image_path)
            
            if self.use_ddddocr and self.ocr_engine:
                # 使用 ddddocr
                with open(image_path, 'rb') as f:
                    img_bytes = f.read()
                result = self.ocr_engine.classification(img_bytes)
                return result if result else None
            
            elif self.ocr_engine:
                # 使用 Tesseract
                result = self.ocr_engine.image_to_string(
                    img,
                    lang='eng',
                    config='--psm 7 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                )
                result = ''.join(e for e in result if e.isalnum())
                return result if result else None
            
            else:
                print("未初始化任何 OCR 引擎")
                return None
                
        except Exception as e:
            print(f"OCR 识别失败: {e}")
            return None
    
    def recognize_base64(self, image_base64: str) -> Optional[str]:
        """识别 base64 图片"""
        try:
            # 移除 data URL 前缀
            if ',' in image_base64:
                image_base64 = image_base64.split(',', 1)[1]
            
            img_data = base64.b64decode(image_base64)
            img = Image.open(BytesIO(img_data))
            
            # 保存临时文件
            temp_path = 'temp_captcha.png'
            img.save(temp_path)
            
            result = self.recognize(temp_path)
            
            # 清理临时文件
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return result
        except Exception as e:
            print(f"Base64 图片识别失败: {e}")
            return None
    
    def report_error(self, image_path: str) -> bool:
        """报告识别错误"""
        # 本地 OCR 不需要报告
        return True


class ManualHandler(CaptchaHandlerBase):
    """手动输入模式"""
    
    def __init__(self, timeout: int = 120):
        self.timeout = timeout
    
    def recognize(self, image_path: str) -> Optional[str]:
        """手动输入验证码"""
        print(f"\n{'='*50}")
        print(f"请查看验证码图片: {image_path}")
        print(f"请在 {self.timeout} 秒内输入验证码（不区分大小写）")
        print(f"{'='*50}")
        
        start_time = time.time()
        while time.time() - start_time < self.timeout:
            try:
                code = input("验证码: ").strip().upper()
                if code:
                    return code
            except:
                pass
            time.sleep(0.5)
        
        print("超时，未输入验证码")
        return None
    
    def recognize_base64(self, image_base64: str) -> Optional[str]:
        """手动输入 base64 验证码"""
        # 将 base64 转换为图片并显示
        try:
            img_data = base64.b64decode(image_base64.split(',', 1)[1] if ',' in image_base64 else image_base64)
            img = Image.open(BytesIO(img_data))
            temp_path = 'temp_captcha_view.png'
            img.save(temp_path)
            return self.recognize(temp_path)
        except Exception as e:
            print(f"显示图片失败: {e}")
            return None
    
    def report_error(self, image_path: str) -> bool:
        return True


class ThirdPartyHandler(CaptchaHandlerBase):
    """第三方打码平台处理器"""
    
    def __init__(self, platform: str = "jisu", username: str = "", password: str = "", soft_id: str = ""):
        self.platform = platform
        self.username = username
        self.password = password
        self.soft_id = soft_id
        self.api_client = None
        
        self._init_platform()
    
    def _init_platform(self):
        """初始化打码平台"""
        try:
            if self.platform == "jisu":
                from captcha_platforms.jisu import JisuCaptcha
                self.api_client = JisuCaptcha(self.username, self.password, self.soft_id)
            elif self.platform == "chaojiying":
                from captcha_platforms.chaojiying import ChaojiyingCaptcha
                self.api_client = ChaojiyingCaptcha(self.username, self.password, self.soft_id)
            else:
                print(f"暂不支持的打码平台: {self.platform}")
        except ImportError as e:
            print(f"导入打码平台模块失败: {e}")
        except Exception as e:
            print(f"初始化打码平台失败: {e}")
    
    def recognize(self, image_path: str) -> Optional[str]:
        """使用第三方平台识别"""
        if not self.api_client:
            print("打码平台未初始化")
            return None
        
        try:
            with open(image_path, 'rb') as f:
                img_bytes = f.read()
            
            result = self.api_client.recognize(img_bytes)
            return result
        except Exception as e:
            print(f"第三方识别失败: {e}")
            return None
    
    def recognize_base64(self, image_base64: str) -> Optional[str]:
        """识别 base64 图片"""
        if ',' in image_base64:
            image_base64 = image_base64.split(',', 1)[1]
        
        img_bytes = base64.b64decode(image_base64)
        
        if not self.api_client:
            return None
        
        try:
            result = self.api_client.recognize(img_bytes)
            return result
        except Exception as e:
            print(f"第三方识别失败: {e}")
            return None
    
    def report_error(self, image_path: str) -> bool:
        """报告识别错误"""
        if self.api_client:
            try:
                return self.api_client.report_error()
            except:
                pass
        return False


def create_captcha_handler(config: Dict[str, Any]) -> CaptchaHandlerBase:
    """根据配置创建验证码处理器"""
    mode = config.get('mode', 'manual')
    
    if mode == 'local_ocr':
        return LocalOCRHandler(
            use_ddddocr=config.get('use_ddddocr', True),
            tesseract_path=config.get('tesseract_path', '')
        )
    elif mode == 'manual':
        return ManualHandler(timeout=config.get('timeout', 120))
    elif mode == 'third_party':
        platform_config = config.get('third_party', {})
        return ThirdPartyHandler(
            platform=platform_config.get('platform', 'jisu'),
            username=platform_config.get('username', ''),
            password=platform_config.get('password', ''),
            soft_id=platform_config.get('soft_id', '')
        )
    else:
        raise ValueError(f"不支持的验证码处理模式: {mode}")


if __name__ == "__main__":
    # 测试本地 OCR
    print("测试验证码识别模块...")
    
    # 创建测试图片（简单的数字验证码）
    from PIL import Image, ImageDraw, ImageFont
    
    # 生成测试验证码
    test_code = "A7B3"
    img = Image.new('RGB', (120, 40), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # 绘制验证码
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        font = ImageFont.load_default()
    
    draw.text((10, 10), test_code, fill=(0, 0, 0), font=font)
    img.save('test_captcha.png')
    print(f"测试验证码已保存: test_captcha.png (内容: {test_code})")
    
    # 测试识别
    handler = LocalOCRHandler(use_ddddocr=True)
    result = handler.recognize('test_captcha.png')
    print(f"识别结果: {result}")
