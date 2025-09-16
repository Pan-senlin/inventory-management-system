import os

def load_env_file(file_path='.env'):
    """加载环境变量文件"""
    if not os.path.exists(file_path):
        print(f"环境配置文件 {file_path} 不存在，使用默认配置")
        return
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
        print(f"已加载环境配置文件: {file_path}")
    except Exception as e:
        print(f"加载环境配置文件失败: {e}")

# 自动加载
load_env_file() 