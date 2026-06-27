"""
验证码处理模块
"""

from .captcha_handler import (
    CaptchaHandlerBase,
    LocalOCRHandler,
    ManualHandler,
    ThirdPartyHandler,
    create_captcha_handler
)

from .slider_handler import (
    SliderCaptchaHandler,
    find_and_handle_slider
)

__all__ = [
    'CaptchaHandlerBase',
    'LocalOCRHandler',
    'ManualHandler',
    'ThirdPartyHandler',
    'create_captcha_handler',
    'SliderCaptchaHandler',
    'find_and_handle_slider'
]
