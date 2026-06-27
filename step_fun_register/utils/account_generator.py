"""
账号信息生成工具
用于生成随机的注册信息
"""

import random
import string
from datetime import datetime, timedelta
from faker import Faker

fake = Faker('zh_CN')
Faker.seed(0)
random.seed(0)


class AccountGenerator:
    """账号信息生成器"""
    
    @staticmethod
    def generate_password(length=12) -> str:
        """生成随机密码"""
        # 确保包含大小写、数字、特殊字符
        uppercase = random.choices(string.ascii_uppercase, k=2)
        lowercase = random.choices(string.ascii_lowercase, k=4)
        digits = random.choices(string.digits, k=3)
        special = random.choices('!@#$%^&*', k=2)
        
        all_chars = uppercase + lowercase + digits + special
        random.shuffle(all_chars)
        return ''.join(all_chars)
    
    @staticmethod
    def generate_email() -> tuple[str, str]:
        """
        生成随机邮箱
        返回: (邮箱地址, 临时邮箱服务商 API 所需的用户名)
        """
        # 使用常见邮箱域名
        domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']
        domain = random.choice(domains)
        username = fake.user_name() + str(random.randint(100, 9999))
        email = f"{username}@{domain}"
        return email, username
    
    @staticmethod
    def generate_phone() -> str:
        """生成中国手机号"""
        # 中国手机号前三位
        prefixes = ['130', '131', '132', '133', '134', '135', '136', '137', '138', '139',
                    '150', '151', '152', '153', '155', '156', '157', '158', '159',
                    '180', '181', '182', '183', '184', '185', '186', '187', '188', '189']
        prefix = random.choice(prefixes)
        suffix = ''.join([str(random.randint(0, 9)) for _ in range(8)])
        return f"+86{prefix}{suffix}"
    
    @staticmethod
    def generate_name() -> str:
        """生成中文姓名"""
        return fake.name()
    
    @staticmethod
    def generate_birth_date() -> str:
        """生成出生日期（18-60岁）"""
        start_date = datetime.now() - timedelta(days=60*365)
        end_date = datetime.now() - timedelta(days=18*365)
        birth_date = fake.date_between(start_date=start_date, end_date=end_date)
        return birth_date.strftime('%Y-%m-%d')
    
    @classmethod
    def generate_full_account(cls) -> dict:
        """生成完整的账号信息"""
        password = cls.generate_password()
        email, email_username = cls.generate_email()
        
        return {
            "username": fake.user_name() + str(random.randint(100, 9999)),
            "email": email,
            "email_username": email_username,
            "phone": cls.generate_phone(),
            "password": password,
            "name": cls.generate_name(),
            "birth_date": cls.generate_birth_date(),
            "created_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "status": "pending"
        }


def generate_batch(count: int = 1) -> list[dict]:
    """批量生成账号"""
    return [AccountGenerator.generate_full_account() for _ in range(count)]


if __name__ == "__main__":
    # 测试生成
    account = generate_batch(1)[0]
    print("生成的账号信息：")
    for k, v in account.items():
        print(f"  {k}: {v}")
