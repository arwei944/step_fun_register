# Step Fun 自动注册工具

自动注册 Step Fun 账号的工具，支持自动处理图像验证码、滑块验证码和短信验证码。

## 功能特性

- 支持手机号/邮箱两种注册方式
- 多种验证码处理模式：
  - 图像验证码识别（本地 OCR / 第三方打码平台）
  - 滑块验证码自动拖动（支持第三方平台识别缺口）
  - 短信验证码自动接收（支持 5sim、sms-activate 等服务商）
- 随机账号信息生成
- 支持批量注册
- 自动保存注册结果

## 安装

```bash
# 克隆仓库
git clone <repository-url>
cd step_fun_register

# 创建虚拟环境（推荐）
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

## 配置

编辑 `config/config.yaml` 文件：

```yaml
# 注册方式: phone | email
account:
  method: "phone"
  
  # 手机号短信验证码服务配置
  phone:
    sms_service: "manual"  # manual | 5sim | sms_activate
    
    # 5sim 配置（https://5sim.net/）
    sms_5sim:
      api_key: "你的API密钥"
      country: "any"
      operator: "any"
    
    # sms-activate 配置（https://sms-activate.org/）
    sms_activate:
      api_key: "你的API密钥"
      country: "0"
      operator: "any"

# 验证码处理配置
captcha:
  # 处理方式: local_ocr | manual | third_party
  mode: "third_party"
  
  # 第三方打码平台配置
  third_party:
    platform: "jisu"  # jisu | chaojiying
    username: "你的用户名"
    password: "你的密码"
    soft_id: "你的软件ID"
  
  # 滑块验证码配置
  slider:
    enabled: true
    auto_drag: false
    manual_wait_timeout: 120
```

## 使用方法

### 基本使用

```bash
# 默认注册 1 个账号（手动输入验证码模式）
python main.py

# 指定注册数量
python main.py --count 5

# 指定注册方式
python main.py --method email

# 指定验证码模式
python main.py --captcha-mode third_party

# 指定短信验证码服务
python main.py --sms-service 5sim

# 使用自定义配置
python main.py --config path/to/config.yaml
```

### 短信验证码服务说明

#### 1. 手动模式（默认）
```yaml
account:
  phone:
    sms_service: "manual"
    sms_manual:
      phone: "+8613800000000"  # 你的真实手机号
```
程序会自动点击发送验证码按钮，然后提示你手动输入收到的短信验证码。

#### 2. 5sim 服务
```yaml
account:
  phone:
    sms_service: "5sim"
    sms_5sim:
      api_key: "你的API密钥"
      country: "any"  # 任意国家
      operator: "any"  # 任意运营商
```
- 官网：https://5sim.net/
- 需要注册并充值
- 自动获取临时手机号并接收短信验证码

#### 3. sms-activate 服务
```yaml
account:
  phone:
    sms_service: "sms_activate"
    sms_activate:
      api_key: "你的API密钥"
      country: "0"  # 俄罗斯
      operator: "any"
```
- 官网：https://sms-activate.org/
- 需要注册并充值
- 自动获取临时手机号并接收短信验证码

### 滑块验证码处理

程序支持自动处理滑块验证码：

```yaml
captcha:
  slider:
    enabled: true          # 启用滑块处理
    auto_drag: false       # 自动拖动（需要第三方平台识别缺口）
    manual_wait_timeout: 120  # 手动拖动等待时间
```

**处理流程：**
1. 自动检测滑块验证码
2. 如果配置了第三方打码平台，自动识别缺口位置并拖动
3. 如果无法自动识别，提示用户手动拖动
4. 验证是否通过

### 验证码处理模式说明

#### 1. 手动模式（默认）
```
captcha:
  mode: "manual"
  manual:
    timeout: 120
```
程序会显示验证码图片，用户手动输入验证码。

#### 2. 本地 OCR 模式
```
captcha:
  mode: "local_ocr"
  local_ocr:
    use_ddddocr: true
```
使用 ddddocr 本地识别简单验证码。需要先安装：
```bash
pip install ddddocr
```

#### 3. 第三方打码平台
```
captcha:
  mode: "third_party"
  third_party:
    platform: "jisu"
    username: "你的账号"
    password: "你的密码"
    soft_id: "你的软件ID"
```

**支持的平台：**
- **极速打码**（geetest）：注册地址 https://www.geetest.com/
- **超级鹰**：注册地址 https://www.chaojiying.com/

**注意：** 第三方平台需要充值余额，识别费用约 1-5 分/次。

## 完整注册流程

程序按照以下流程自动完成注册：

1. **生成账号信息** - 随机生成用户名、密码、手机号/邮箱
2. **打开注册页面** - 自动加载 Step Fun 注册页面
3. **填写注册表单** - 自动填写手机号/邮箱和密码
4. **处理滑块验证码** - 自动或手动完成滑块验证
5. **处理图像验证码** - 自动识别或手动输入图像验证码
6. **获取短信验证码** - 自动发送并接收短信验证码
7. **完成注册** - 提交表单并检查注册结果
8. **保存账号信息** - 将注册成功的账号保存到文件

## 验证码识别效果

### 本地 OCR（ddddocr）
- 简单数字验证码：准确率 80-95%
- 简单字母数字混合：准确率 60-80%
- 复杂扭曲/干扰验证码：准确率较低

### 第三方平台
- 通用验证码：准确率 95-99%
- 需要付费，但稳定可靠

## 注意事项

1. **合规性**：请遵守目标网站的《用户协议》和《robots.txt》，仅用于学习和测试目的。
2. **频率限制**：建议控制注册频率，避免被目标网站封禁 IP。
3. **验证码费用**：使用第三方打码平台会产生费用，请提前充值。
4. **短信服务费用**：使用 5sim 或 sms-activate 等短信服务会产生费用，每个号码约 1-5 元。
5. **浏览器驱动**：程序会自动下载匹配的 ChromeDriver，无需手动安装。
6. **代理设置**：如需使用代理，在配置文件中设置：
   ```yaml
   browser:
     proxy: "http://127.0.0.1:7890"
   ```

## 常见问题

### Q: 浏览器启动失败？
A: 确保已安装 Google Chrome 浏览器，或尝试安装 undetected-chromedriver：
```bash
pip install undetected-chromedriver
```

### Q: 验证码识别准确率低？
A: 建议使用第三方打码平台，本地 OCR 仅适用于简单验证码。

### Q: 滑块验证码无法自动拖动？
A: 目前自动拖动需要第三方平台识别缺口位置。如果无法自动识别，程序会提示你手动拖动滑块。

### Q: 短信验证码接收失败？
A: 请检查：
- API 密钥是否正确
- 账户余额是否充足
- 手机号是否在可用国家列表中
- 网络连接是否正常

### Q: 注册过程中页面元素找不到？
A: Step Fun 的注册页面可能会更新，需要根据实际页面调整元素选择器。请查看 `main.py` 中的 `_fill_registration_form`、`_handle_slider_captcha` 等方法。

### Q: 如何调试？
A: 将配置文件中的 `browser.headless` 设置为 `false`，可以看到浏览器操作过程。

## 项目结构

```
step_fun_register/
├── main.py                 # 主程序入口
├── config/
│   └── config.yaml         # 配置文件
├── utils/
│   ├── account_generator.py  # 账号信息生成
│   ├── email_handler.py      # 邮件接收处理
│   └── sms_handler.py        # 短信验证码接收处理
├── captcha/
│   ├── captcha_handler.py    # 验证码识别核心模块
│   ├── slider_handler.py     # 滑块验证码处理模块
│   └── captcha_platforms/    # 第三方打码平台
│       ├── base.py
│       ├── jisu.py
│       └── chaojiying.py
├── accounts/               # 注册成功的账号（自动生成）
└── requirements.txt        # 依赖列表
```

## 扩展建议

如需进一步提高成功率，可以：

1. 添加代理池支持，自动切换 IP
2. 集成更多短信验证码服务商
3. 添加图像预处理算法，提升本地识别引擎的准确率
4. 使用深度学习模型训练专用验证码识别器
5. 添加浏览器指纹伪装技术

## License

MIT
