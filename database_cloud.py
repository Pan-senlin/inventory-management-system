import os
import datetime
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False
    print("PostgreSQL 支持不可用，将使用 SQLite")

import sqlite3

class CloudDatabaseManager:
    def __init__(self, use_cloud=True):
        self.use_cloud = use_cloud and POSTGRESQL_AVAILABLE
        
        if self.use_cloud:
            # 云端数据库配置（Render提供的免费PostgreSQL）
            self.db_config = {
                'host': os.getenv('DATABASE_HOST', 'localhost'),
                'database': os.getenv('DATABASE_NAME', 'inventory_db'),
                'user': os.getenv('DATABASE_USER', 'inventory_user'),
                'password': os.getenv('DATABASE_PASSWORD', ''),
                'port': os.getenv('DATABASE_PORT', '5432')
            }
            self.init_postgresql_database()
        else:
            # 本地SQLite作为备用
            self.db_path = "inventory.db"
            self.init_sqlite_database()
    
    def get_connection(self):
        """获取数据库连接"""
        if self.use_cloud:
            return psycopg2.connect(**self.db_config)
        else:
            return sqlite3.connect(self.db_path)
    
    def init_postgresql_database(self):
        """初始化PostgreSQL数据库"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 创建杂物耗材表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS consumables (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    specification TEXT,
                    quantity INTEGER DEFAULT 0,
                    location TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建设备表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS equipment (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    specification TEXT,
                    quantity INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建资产编号表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_codes (
                    id SERIAL PRIMARY KEY,
                    equipment_id INTEGER,
                    asset_code VARCHAR(255) NOT NULL UNIQUE,
                    location TEXT,
                    status VARCHAR(50) DEFAULT 'in_stock',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (equipment_id) REFERENCES equipment (id)
                )
            """)
            
            # 创建操作日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS operation_logs (
                    id SERIAL PRIMARY KEY,
                    operation_type VARCHAR(50) NOT NULL,
                    item_type VARCHAR(50) NOT NULL,
                    item_id INTEGER,
                    item_name VARCHAR(255),
                    quantity INTEGER,
                    asset_code VARCHAR(255),
                    notes TEXT,
                    operation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            cursor.close()
            conn.close()
            print("PostgreSQL 数据库初始化成功")
            
        except Exception as e:
            print(f"PostgreSQL 数据库初始化失败: {e}")
            print("切换到本地 SQLite 数据库")
            self.use_cloud = False
            self.init_sqlite_database()
    
    def init_sqlite_database(self):
        """初始化SQLite数据库（备用）"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 创建杂物耗材表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS consumables (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    specification TEXT,
                    quantity INTEGER DEFAULT 0,
                    location TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建设备表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS equipment (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    specification TEXT,
                    quantity INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 创建资产编号表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_codes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    equipment_id INTEGER,
                    asset_code TEXT NOT NULL UNIQUE,
                    location TEXT,
                    status TEXT DEFAULT 'in_stock',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (equipment_id) REFERENCES equipment (id)
                )
            """)
            
            # 创建操作日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS operation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation_type TEXT NOT NULL,
                    item_type TEXT NOT NULL,
                    item_id INTEGER,
                    item_name TEXT,
                    quantity INTEGER,
                    asset_code TEXT,
                    notes TEXT,
                    operation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def add_consumable(self, name, specification, quantity=0, location=""):
        """添加杂物耗材"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if self.use_cloud:
                cursor.execute(
                    "INSERT INTO consumables (name, specification, quantity, location) VALUES (%s, %s, %s, %s)",
                    (name, specification, quantity, location)
                )
            else:
                cursor.execute(
                    "INSERT INTO consumables (name, specification, quantity, location) VALUES (?, ?, ?, ?)",
                    (name, specification, quantity, location)
                )
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"添加杂物耗材错误: {e}")
            return False
    
    def get_all_consumables(self):
        """获取所有杂物耗材"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, name, specification, quantity, location FROM consumables")
            result = cursor.fetchall()
            
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            print(f"获取杂物耗材错误: {e}")
            return []
    
    def add_equipment(self, name, specification, location=""):
        """添加设备"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if self.use_cloud:
                cursor.execute(
                    "INSERT INTO equipment (name, specification) VALUES (%s, %s)",
                    (name, specification)
                )
            else:
                cursor.execute(
                    "INSERT INTO equipment (name, specification) VALUES (?, ?)",
                    (name, specification)
                )
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"添加设备错误: {e}")
            return False
    
    def get_all_equipment(self):
        """获取所有设备"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, name, specification, quantity FROM equipment")
            result = cursor.fetchall()
            
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            print(f"获取设备错误: {e}")
            return []
    
    def update_consumable_quantity(self, item_id, quantity_change, operation_type, notes=""):
        """更新杂物耗材数量"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 获取当前信息
            if self.use_cloud:
                cursor.execute("SELECT name, quantity FROM consumables WHERE id = %s", (item_id,))
            else:
                cursor.execute("SELECT name, quantity FROM consumables WHERE id = ?", (item_id,))
            
            result = cursor.fetchone()
            if not result:
                return False
            
            name, current_quantity = result
            new_quantity = current_quantity + quantity_change
            
            if new_quantity < 0:
                print("库存不足")
                return False
            
            # 更新数量
            if self.use_cloud:
                cursor.execute(
                    "UPDATE consumables SET quantity = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                    (new_quantity, item_id)
                )
            else:
                cursor.execute(
                    "UPDATE consumables SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (new_quantity, item_id)
                )
            
            # 记录日志
            current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            if self.use_cloud:
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, quantity, notes, operation_date) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (operation_type, "consumable", item_id, name, abs(quantity_change), notes, current_time)
                )
            else:
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, quantity, notes, operation_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (operation_type, "consumable", item_id, name, abs(quantity_change), notes, current_time)
                )
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"更新杂物耗材数量错误: {e}")
            return False
    
    def add_equipment_asset(self, equipment_id, asset_code, location="", notes=""):
        """添加设备资产"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 添加资产编号
            if self.use_cloud:
                cursor.execute(
                    "INSERT INTO asset_codes (equipment_id, asset_code, location, status) VALUES (%s, %s, %s, 'in_stock')",
                    (equipment_id, asset_code, location)
                )
            else:
                cursor.execute(
                    "INSERT INTO asset_codes (equipment_id, asset_code, location, status) VALUES (?, ?, ?, 'in_stock')",
                    (equipment_id, asset_code, location)
                )
            
            # 更新设备数量
            if self.use_cloud:
                cursor.execute(
                    "UPDATE equipment SET quantity = quantity + 1, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                    (equipment_id,)
                )
                cursor.execute("SELECT name FROM equipment WHERE id = %s", (equipment_id,))
            else:
                cursor.execute(
                    "UPDATE equipment SET quantity = quantity + 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (equipment_id,)
                )
                cursor.execute("SELECT name FROM equipment WHERE id = ?", (equipment_id,))
            
            equipment_name = cursor.fetchone()[0]
            
            # 记录日志
            current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            if self.use_cloud:
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, asset_code, notes, operation_date) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    ("in_stock", "equipment", equipment_id, equipment_name, asset_code, notes, current_time)
                )
            else:
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, asset_code, notes, operation_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("in_stock", "equipment", equipment_id, equipment_name, asset_code, notes, current_time)
                )
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            print(f"添加设备资产错误: {e}")
            return False
    
    def get_equipment_asset_codes(self, equipment_id):
        """获取设备的资产编号"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if self.use_cloud:
                cursor.execute(
                    "SELECT id, asset_code, location, status FROM asset_codes WHERE equipment_id = %s AND status = 'in_stock'",
                    (equipment_id,)
                )
            else:
                cursor.execute(
                    "SELECT id, asset_code, location, status FROM asset_codes WHERE equipment_id = ? AND status = 'in_stock'",
                    (equipment_id,)
                )
            
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            print(f"获取设备资产编号错误: {e}")
            return []
    
    def get_operation_logs(self, item_type=None, item_id=None):
        """获取操作日志"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if item_type and item_id:
                if self.use_cloud:
                    cursor.execute(
                        "SELECT operation_type, item_name, quantity, asset_code, operation_date, notes FROM operation_logs WHERE item_type = %s AND item_id = %s ORDER BY operation_date DESC",
                        (item_type, item_id)
                    )
                else:
                    cursor.execute(
                        "SELECT operation_type, item_name, quantity, asset_code, operation_date, notes FROM operation_logs WHERE item_type = ? AND item_id = ? ORDER BY operation_date DESC",
                        (item_type, item_id)
                    )
            else:
                cursor.execute(
                    "SELECT operation_type, item_name, quantity, asset_code, operation_date, notes FROM operation_logs ORDER BY operation_date DESC"
                )
            
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            print(f"获取操作日志错误: {e}")
            return [] 