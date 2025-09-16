import sqlite3
import datetime

class DatabaseManager:
    def __init__(self, db_path="inventory.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库和表结构"""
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
            
            # 执行数据库迁移
            self.migrate_database(conn, cursor)
            
            conn.commit()
    
    def migrate_database(self, conn, cursor):
        """数据库迁移，添加新字段"""
        try:
            # 检查并添加location字段到consumables表
            cursor.execute("PRAGMA table_info(consumables)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'location' not in columns:
                cursor.execute("ALTER TABLE consumables ADD COLUMN location TEXT")
            
            # 检查并添加location字段到asset_codes表
            cursor.execute("PRAGMA table_info(asset_codes)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'location' not in columns:
                cursor.execute("ALTER TABLE asset_codes ADD COLUMN location TEXT")
                
            conn.commit()
        except sqlite3.Error as e:
            print(f"数据库迁移错误: {e}")
    
    def add_consumable(self, name, specification, quantity=0, location=""):
        """添加杂物耗材"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO consumables (name, specification, quantity, location) VALUES (?, ?, ?, ?)",
                    (name, specification, quantity, location)
                )
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"添加杂物耗材错误: {e}")
            return False
    
    def add_equipment(self, name, specification, location=""):
        """添加设备"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO equipment (name, specification) VALUES (?, ?)",
                    (name, specification)
                )
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"添加设备错误: {e}")
            return False
    
    def get_all_consumables(self):
        """获取所有杂物耗材"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, specification, quantity, location FROM consumables")
                return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"获取杂物耗材错误: {e}")
            return []
    
    def get_all_equipment(self):
        """获取所有设备"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, specification, quantity FROM equipment")
                return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"获取设备错误: {e}")
            return []
    
    def update_consumable_quantity(self, item_id, quantity_change, operation_type, notes=""):
        """更新杂物耗材数量"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 获取当前信息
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
                cursor.execute(
                    "UPDATE consumables SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (new_quantity, item_id)
                )
                
                # 记录日志
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, quantity, notes, operation_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (operation_type, "consumable", item_id, name, abs(quantity_change), notes, current_time)
                )
                
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"更新杂物耗材数量错误: {e}")
            return False
    
    def add_equipment_asset(self, equipment_id, asset_code, location="", notes=""):
        """添加设备资产"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 添加资产编号
                cursor.execute(
                    "INSERT INTO asset_codes (equipment_id, asset_code, location, status) VALUES (?, ?, ?, 'in_stock')",
                    (equipment_id, asset_code, location)
                )
                
                # 更新设备数量
                cursor.execute(
                    "UPDATE equipment SET quantity = quantity + 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (equipment_id,)
                )
                
                # 获取设备名称
                cursor.execute("SELECT name FROM equipment WHERE id = ?", (equipment_id,))
                equipment_name = cursor.fetchone()[0]
                
                # 记录日志
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, asset_code, notes, operation_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("in_stock", "equipment", equipment_id, equipment_name, asset_code, notes, current_time)
                )
                
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"添加设备资产错误: {e}")
            return False
    
    def remove_equipment_asset(self, equipment_id, asset_code, notes=""):
        """移除设备资产"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 检查资产是否存在
                cursor.execute(
                    "SELECT id FROM asset_codes WHERE equipment_id = ? AND asset_code = ? AND status = 'in_stock'",
                    (equipment_id, asset_code)
                )
                if not cursor.fetchone():
                    return False
                
                # 移除资产编号
                cursor.execute(
                    "UPDATE asset_codes SET status = 'out_stock' WHERE equipment_id = ? AND asset_code = ?",
                    (equipment_id, asset_code)
                )
                
                # 更新设备数量
                cursor.execute(
                    "UPDATE equipment SET quantity = quantity - 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (equipment_id,)
                )
                
                # 获取设备名称
                cursor.execute("SELECT name FROM equipment WHERE id = ?", (equipment_id,))
                equipment_name = cursor.fetchone()[0]
                
                # 记录日志
                current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute(
                    "INSERT INTO operation_logs (operation_type, item_type, item_id, item_name, asset_code, notes, operation_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("out_stock", "equipment", equipment_id, equipment_name, asset_code, notes, current_time)
                )
                
                conn.commit()
                return True
        except sqlite3.Error as e:
            print(f"移除设备资产错误: {e}")
            return False
    
    def get_equipment_asset_codes(self, equipment_id):
        """获取设备的资产编号"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, asset_code, location, status FROM asset_codes WHERE equipment_id = ? AND status = 'in_stock'",
                    (equipment_id,)
                )
                return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"获取设备资产编号错误: {e}")
            return []
    
    def get_operation_logs(self, item_type=None, item_id=None):
        """获取操作日志"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                if item_type and item_id:
                    cursor.execute(
                        "SELECT operation_type, item_name, quantity, asset_code, operation_date, notes FROM operation_logs WHERE item_type = ? AND item_id = ? ORDER BY operation_date DESC",
                        (item_type, item_id)
                    )
                else:
                    cursor.execute(
                        "SELECT operation_type, item_name, quantity, asset_code, operation_date, notes FROM operation_logs ORDER BY operation_date DESC"
                    )
                
                return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"获取操作日志错误: {e}")
            return [] 