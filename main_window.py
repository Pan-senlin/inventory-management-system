import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QTabWidget, QTableWidget, QTableWidgetItem, 
                             QPushButton, QToolBar, QMessageBox, QDialog, QFormLayout,
                             QLineEdit, QSpinBox, QDialogButtonBox, QHeaderView,
                             QAbstractItemView, QInputDialog, QTextEdit, QLabel,
                             QFileDialog, QProgressDialog, QCheckBox)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QAction, QIcon, QKeySequence
import csv
import os
from datetime import datetime
import load_env  # 加载环境变量
try:
    from database_cloud import CloudDatabaseManager as DatabaseManager
    print("使用云端数据库连接")
except ImportError:
    from database import DatabaseManager
    print("使用本地数据库连接")
import re

class EnhancedTableWidget(QTableWidget):
    """增强的表格控件，支持Excel风格操作"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard_data = []
        self.scan_buffer = ""
        self.scan_timer = QTimer()
        self.scan_timer.timeout.connect(self.process_scan_input)
        self.scan_timer.setSingleShot(True)
        
    def keyPressEvent(self, event):
        """处理键盘事件"""
        # Ctrl+C 复制
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_selection()
        # Ctrl+V 粘贴
        elif event.matches(QKeySequence.StandardKey.Paste):
            self.paste_selection()
        # Ctrl+D 向下填充
        elif event.key() == Qt.Key.Key_D and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.fill_down()
        # Del 删除内容
        elif event.key() == Qt.Key.Key_Delete:
            self.delete_selection()
        # 回车键处理 - 换行到下一行
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.handle_enter_key()
        # Tab键处理 - 移动到下一列
        elif event.key() == Qt.Key.Key_Tab:
            self.handle_tab_key()
        # 扫描枪输入处理
        elif event.text().isprintable() and len(event.text()) == 1:
            self.handle_scan_input(event.text())
        else:
            super().keyPressEvent(event)
    
    def copy_selection(self):
        """复制选中内容"""
        selected_items = self.selectedItems()
        if not selected_items:
            return
        
        # 获取选中项的行列信息
        selected_positions = []
        for item in selected_items:
            row = self.row(item)
            col = self.column(item)
            selected_positions.append((row, col, item.text()))
        
        if not selected_positions:
            return
        
        # 按行列排序
        selected_positions.sort(key=lambda x: (x[0], x[1]))
        
        # 构建矩形区域数据
        min_row = min(pos[0] for pos in selected_positions)
        max_row = max(pos[0] for pos in selected_positions)
        min_col = min(pos[1] for pos in selected_positions)
        max_col = max(pos[1] for pos in selected_positions)
        
        self.clipboard_data = []
        for row in range(min_row, max_row + 1):
            row_data = []
            for col in range(min_col, max_col + 1):
                # 查找该位置是否有选中的内容
                found_text = ""
                for pos in selected_positions:
                    if pos[0] == row and pos[1] == col:
                        found_text = pos[2]
                        break
                row_data.append(found_text)
            self.clipboard_data.append(row_data)
        
        # 将数据复制到系统剪贴板
        clipboard_text = ""
        for row_data in self.clipboard_data:
            clipboard_text += "\t".join(row_data) + "\n"
        
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(clipboard_text.strip())
    
    def paste_selection(self):
        """粘贴内容"""
        from PyQt6.QtWidgets import QApplication
        
        # 获取系统剪贴板数据
        clipboard = QApplication.clipboard()
        clipboard_text = clipboard.text()
        
        paste_data = []
        if clipboard_text:
            # 解析系统剪贴板数据
            lines = clipboard_text.split('\n')
            for line in lines:
                if line.strip():
                    # 支持制表符和逗号分隔
                    if '\t' in line:
                        row_data = line.split('\t')
                    else:
                        row_data = line.split(',')
                    paste_data.append([cell.strip() for cell in row_data])
        elif self.clipboard_data:
            # 使用内部剪贴板数据
            paste_data = self.clipboard_data
        
        if not paste_data:
            return
        
        # 获取选中的单元格
        selected_items = self.selectedItems()
        
        if selected_items:
            # 多单元格粘贴模式：将复制的内容粘贴到所有选中的单元格
            self.paste_to_selected_cells(paste_data, selected_items)
        else:
            # 传统粘贴模式：从当前单元格开始按区域粘贴
            self.paste_to_area(paste_data)
    
    def paste_to_selected_cells(self, paste_data, selected_items):
        """将数据粘贴到选中的单元格"""
        if not paste_data or not selected_items:
            return
        
        # 如果复制的是单个值，则将其粘贴到所有选中的单元格
        if len(paste_data) == 1 and len(paste_data[0]) == 1:
            # 单值粘贴到多个选中单元格
            single_value = paste_data[0][0]
            for item in selected_items:
                item.setText(single_value)
        else:
            # 多值粘贴：循环使用复制的数据填充选中的单元格
            selected_positions = []
            for item in selected_items:
                row = self.row(item)
                col = self.column(item)
                selected_positions.append((row, col, item))
            
            # 按行列排序
            selected_positions.sort(key=lambda x: (x[0], x[1]))
            
            # 循环粘贴数据
            paste_row_count = len(paste_data)
            paste_col_count = len(paste_data[0]) if paste_data else 0
            
            for i, (row, col, item) in enumerate(selected_positions):
                # 计算应该使用复制数据中的哪个值
                data_row = i // paste_col_count % paste_row_count
                data_col = i % paste_col_count
                
                if data_row < len(paste_data) and data_col < len(paste_data[data_row]):
                    item.setText(paste_data[data_row][data_col])
    
    def paste_to_area(self, paste_data):
        """传统区域粘贴模式"""
        current_row = self.currentRow()
        current_col = self.currentColumn()
        
        if current_row < 0 or current_col < 0:
            return
        
        # 确保有足够的行
        needed_rows = current_row + len(paste_data)
        while self.rowCount() < needed_rows:
            self.insertRow(self.rowCount())
        
        # 粘贴数据
        for i, row_data in enumerate(paste_data):
            for j, cell_data in enumerate(row_data):
                target_row = current_row + i
                target_col = current_col + j
                
                if target_col < self.columnCount():
                    item = self.item(target_row, target_col)
                    if not item:
                        item = QTableWidgetItem()
                        self.setItem(target_row, target_col, item)
                    item.setText(cell_data)
    
    def fill_down(self):
        """向下填充"""
        selected_items = self.selectedItems()
        if not selected_items:
            return
        
        # 获取选中区域的范围
        selected_positions = []
        for item in selected_items:
            row = self.row(item)
            col = self.column(item)
            selected_positions.append((row, col))
        
        if len(selected_positions) < 2:
            return
        
        # 按列分组处理
        columns = {}
        for row, col in selected_positions:
            if col not in columns:
                columns[col] = []
            columns[col].append(row)
        
        # 对每列进行填充
        for col, rows in columns.items():
            rows.sort()
            if len(rows) < 2:
                continue
            
            first_row = rows[0]
            source_item = self.item(first_row, col)
            source_text = source_item.text() if source_item else ""
            
            # 检查是否为数字序列
            if self.is_numeric_sequence(source_text):
                self.fill_numeric_sequence_for_rows(rows, col, source_text)
            else:
                # 普通文本填充
                for row in rows[1:]:
                    item = self.item(row, col)
                    if not item:
                        item = QTableWidgetItem()
                        self.setItem(row, col, item)
                    item.setText(source_text)
    
    def is_numeric_sequence(self, text):
        """检查是否为数字序列"""
        return bool(re.search(r'\d+', text))
    
    def fill_numeric_sequence(self, start_row, end_row, col, source_text):
        """填充数字序列（保持向后兼容）"""
        rows = list(range(start_row, end_row + 1))
        self.fill_numeric_sequence_for_rows(rows, col, source_text)
    
    def fill_numeric_sequence_for_rows(self, rows, col, source_text):
        """为指定行填充数字序列"""
        if len(rows) < 2:
            return
        
        # 提取数字部分
        numbers = re.findall(r'\d+', source_text)
        if not numbers:
            return
        
        # 找到最后一个数字的位置和值
        last_number = numbers[-1]
        last_number_pos = source_text.rfind(last_number)
        
        base_text = source_text[:last_number_pos]
        suffix_text = source_text[last_number_pos + len(last_number):]
        start_num = int(last_number)
        
        # 填充序列
        for i, row in enumerate(rows[1:], 1):
            new_number = start_num + i
            # 保持原有的位数（前导零）
            if last_number.startswith('0') and len(last_number) > 1:
                new_number_str = str(new_number).zfill(len(last_number))
            else:
                new_number_str = str(new_number)
            
            new_text = base_text + new_number_str + suffix_text
            
            item = self.item(row, col)
            if not item:
                item = QTableWidgetItem()
                self.setItem(row, col, item)
            item.setText(new_text)
    
    def delete_selection(self):
        """删除选中内容"""
        for item in self.selectedItems():
            item.setText("")
    
    def handle_enter_key(self):
        """处理回车键 - 移动到下一行"""
        current_row = self.currentRow()
        current_col = self.currentColumn()
        
        if current_row >= 0 and current_col >= 0:
            # 如果是最后一行，添加新行
            if current_row + 1 >= self.rowCount():
                self.insertRow(self.rowCount())
            
            # 移动到下一行的同一列
            self.setCurrentCell(current_row + 1, current_col)
            
            # 如果移动到了新行，自动开始编辑
            self.edit(self.currentIndex())
    
    def handle_tab_key(self):
        """处理Tab键 - 移动到下一列"""
        current_row = self.currentRow()
        current_col = self.currentColumn()
        
        if current_row >= 0 and current_col >= 0:
            # 移动到下一列，如果是最后一列则移动到下一行第一列
            if current_col + 1 >= self.columnCount():
                # 移动到下一行第一列
                if current_row + 1 >= self.rowCount():
                    self.insertRow(self.rowCount())
                self.setCurrentCell(current_row + 1, 0)
            else:
                # 移动到下一列
                self.setCurrentCell(current_row, current_col + 1)
            
            # 自动开始编辑
            self.edit(self.currentIndex())

    def handle_scan_input(self, char):
        """处理扫描枪输入"""
        self.scan_buffer += char
        self.scan_timer.start(100)  # 100ms后处理输入
    
    def process_scan_input(self):
        """处理扫描输入"""
        if len(self.scan_buffer) > 5:  # 假设扫描枪输入长度大于5
            current_row = self.currentRow()
            current_col = self.currentColumn()
            
            if current_row >= 0 and current_col >= 0:
                # 设置当前单元格内容
                item = self.item(current_row, current_col)
                if not item:
                    item = QTableWidgetItem()
                    self.setItem(current_row, current_col, item)
                item.setText(self.scan_buffer.strip())
                
                # 自动移动到下一行
                if current_row + 1 >= self.rowCount():
                    self.insertRow(self.rowCount())
                
                self.setCurrentCell(current_row + 1, current_col)
        
        self.scan_buffer = ""

class AssetCodesDialog(QDialog):
    """资产编号录入对话框"""
    def __init__(self, existing_assets=None, parent=None):
        super().__init__(parent)
        self.existing_assets = existing_assets or []
        self.init_ui()
        self.load_existing_assets()
    
    def init_ui(self):
        self.setWindowTitle("录入资产编号")
        self.setModal(True)
        self.resize(800, 600)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题区域
        title_label = QLabel("录入设备资产编号")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #2196F3;
                padding: 10px 0;
                border-bottom: 2px solid #2196F3;
            }
        """)
        main_layout.addWidget(title_label)
        
        # 工具栏区域
        toolbar_widget = QWidget()
        toolbar_widget.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #e9ecef;
            }
        """)
        toolbar_layout = QHBoxLayout(toolbar_widget)
        toolbar_layout.setContentsMargins(15, 10, 15, 10)
        toolbar_layout.setSpacing(10)
        
        # 工具栏按钮样式
        btn_style = """
            QPushButton {
                padding: 8px 16px;
                border: 2px solid #2196F3;
                border-radius: 6px;
                background-color: white;
                color: #2196F3;
                font-size: 13px;
                font-weight: 500;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #2196F3;
                color: white;
            }
            QPushButton:pressed {
                background-color: #1976D2;
            }
        """
        
        add_row_btn = QPushButton("➕ 添加行")
        add_row_btn.setStyleSheet(btn_style)
        add_row_btn.clicked.connect(self.add_row)
        toolbar_layout.addWidget(add_row_btn)
        
        delete_row_btn = QPushButton("🗑️ 删除选中行")
        delete_row_btn.setStyleSheet(btn_style.replace("#2196F3", "#FF5722"))
        delete_row_btn.clicked.connect(self.delete_selected_rows)
        toolbar_layout.addWidget(delete_row_btn)
        
        clear_btn = QPushButton("🧹 清空表格")
        clear_btn.setStyleSheet(btn_style.replace("#2196F3", "#FF9800"))
        clear_btn.clicked.connect(self.clear_table)
        toolbar_layout.addWidget(clear_btn)
        
        toolbar_layout.addStretch()
        
        main_layout.addWidget(toolbar_widget)
        
        # 创建增强表格
        self.table = EnhancedTableWidget()
        
        # 序列填充按钮（在表格创建后连接）
        fill_btn = QPushButton("📊 序列填充")
        fill_btn.setStyleSheet(btn_style.replace("#2196F3", "#4CAF50"))
        fill_btn.clicked.connect(self.table.fill_down)
        
        # 将按钮插入到工具栏中
        toolbar_layout.insertWidget(3, fill_btn)
        
        # 表格区域
        table_widget = QWidget()
        table_layout = QVBoxLayout(table_widget)
        table_layout.setContentsMargins(0, 0, 0, 0)
        
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["资产编号", "存放位置"])
        
        # 设置表格样式
        self.table.setStyleSheet("""
            QTableWidget {
                gridline-color: #e0e0e0;
                background-color: white;
                alternate-background-color: #f8f9fa;
                selection-background-color: #e3f2fd;
                border: 1px solid #ddd;
                border-radius: 6px;
            }
            QTableWidget::item {
                padding: 10px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
                font-size: 14px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
            }
        """)
        
        # 设置表格属性
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.table.verticalHeader().setDefaultSectionSize(45)  # 行高
        # 设置单击编辑
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.CurrentChanged | 
                                  QAbstractItemView.EditTrigger.SelectedClicked)
        
        table_layout.addWidget(self.table)
        main_layout.addWidget(table_widget)
        
        # 说明区域 - 紧凑版本
        instruction_widget = QWidget()
        instruction_widget.setStyleSheet("""
            QWidget {
                background-color: #e8f5e8;
                border: 1px solid #c8e6c9;
                border-radius: 6px;
            }
        """)
        instruction_widget.setMaximumHeight(120)  # 限制最大高度
        instruction_layout = QVBoxLayout(instruction_widget)
        instruction_layout.setContentsMargins(15, 8, 15, 8)
        instruction_layout.setSpacing(3)
        
        instruction_title = QLabel("🚀 Excel风格快捷键")
        instruction_title.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #2e7d32;
                margin-bottom: 5px;
            }
        """)
        instruction_layout.addWidget(instruction_title)
        
        # 简化的快捷键说明 - 使用水平布局节省空间
        shortcuts_layout = QHBoxLayout()
        shortcuts_layout.setSpacing(20)
        
        # 第一列
        col1_layout = QVBoxLayout()
        col1_layout.setSpacing(2)
        shortcuts1 = [
            "Ctrl+C/V：复制粘贴",
            "Ctrl+D：序列填充",
            "Del：删除内容"
        ]
        for shortcut in shortcuts1:
            label = QLabel(f"• {shortcut}")
            label.setStyleSheet("""
                QLabel {
                    color: #2e7d32;
                    font-size: 11px;
                }
            """)
            col1_layout.addWidget(label)
        shortcuts_layout.addLayout(col1_layout)
        
        # 第二列
        col2_layout = QVBoxLayout()
        col2_layout.setSpacing(2)
        shortcuts2 = [
            "Enter：下一行",
            "Tab：下一列",
            "扫描枪：自动换行"
        ]
        for shortcut in shortcuts2:
            label = QLabel(f"• {shortcut}")
            label.setStyleSheet("""
                QLabel {
                    color: #2e7d32;
                    font-size: 11px;
                }
            """)
            col2_layout.addWidget(label)
        shortcuts_layout.addLayout(col2_layout)
        
        instruction_layout.addLayout(shortcuts_layout)
        main_layout.addWidget(instruction_widget)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #ddd;
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #f5f5f5;
                border-color: #bbb;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        ok_btn = QPushButton("确定")
        ok_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #4CAF50;
                border-radius: 6px;
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #45a049;
                border-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        
        button_layout.addWidget(cancel_btn)
        button_layout.addSpacing(10)
        button_layout.addWidget(ok_btn)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
    
    def add_row(self):
        """添加新行"""
        row_count = self.table.rowCount()
        self.table.insertRow(row_count)
    
    def delete_selected_rows(self):
        """删除选中的行"""
        selected_rows = set()
        for item in self.table.selectedItems():
            selected_rows.add(item.row())
        
        # 从后往前删除，避免索引变化
        for row in sorted(selected_rows, reverse=True):
            self.table.removeRow(row)
    
    def clear_table(self):
        """清空表格"""
        self.table.setRowCount(0)
        # 重新添加几行
        for _ in range(3):
            self.add_row()
    
    def load_existing_assets(self):
        """加载已有的资产编号"""
        if self.existing_assets:
            self.table.setRowCount(len(self.existing_assets))
            for row, asset in enumerate(self.existing_assets):
                self.table.setItem(row, 0, QTableWidgetItem(asset.get('asset_code', '')))
                self.table.setItem(row, 1, QTableWidgetItem(asset.get('location', '')))
        else:
            # 添加几个空行
            for _ in range(3):
                self.add_row()
    
    def get_assets(self):
        """获取资产编号数据"""
        assets = []
        for row in range(self.table.rowCount()):
            asset_code_item = self.table.item(row, 0)
            location_item = self.table.item(row, 1)
            
            asset_code = asset_code_item.text().strip() if asset_code_item else ""
            location = location_item.text().strip() if location_item else ""
            
            if asset_code:  # 只保存有资产编号的行
                assets.append({
                    'asset_code': asset_code,
                    'location': location
                })
        
        return assets

class BatchAddDialog(QDialog):
    """批量添加物品对话框 - 表格形式"""
    def __init__(self, item_type="consumable", parent=None):
        super().__init__(parent)
        self.item_type = item_type
        self.init_ui()
    
    def init_ui(self):
        item_text = "杂物耗材" if self.item_type == "consumable" else "设备"
        self.setWindowTitle(f"批量添加{item_text}")
        self.setModal(True)
        self.resize(1000, 700)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题区域
        title_label = QLabel(f"批量添加{item_text}")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: bold;
                color: #2196F3;
                padding: 15px 0;
                border-bottom: 3px solid #2196F3;
            }
        """)
        main_layout.addWidget(title_label)
        
        # 工具栏区域
        toolbar_widget = QWidget()
        toolbar_widget.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #e9ecef;
            }
        """)
        toolbar_layout = QHBoxLayout(toolbar_widget)
        toolbar_layout.setContentsMargins(15, 10, 15, 10)
        toolbar_layout.setSpacing(10)
        
        # 工具栏按钮样式
        btn_style = """
            QPushButton {
                padding: 8px 16px;
                border: 2px solid #2196F3;
                border-radius: 6px;
                background-color: white;
                color: #2196F3;
                font-size: 13px;
                font-weight: 500;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #2196F3;
                color: white;
            }
            QPushButton:pressed {
                background-color: #1976D2;
            }
        """
        
        add_row_btn = QPushButton("➕ 添加行")
        add_row_btn.setStyleSheet(btn_style)
        add_row_btn.clicked.connect(self.add_row)
        toolbar_layout.addWidget(add_row_btn)
        
        delete_row_btn = QPushButton("🗑️ 删除选中行")
        delete_row_btn.setStyleSheet(btn_style.replace("#2196F3", "#FF5722"))
        delete_row_btn.clicked.connect(self.delete_selected_rows)
        toolbar_layout.addWidget(delete_row_btn)
        
        clear_btn = QPushButton("🧹 清空表格")
        clear_btn.setStyleSheet(btn_style.replace("#2196F3", "#FF9800"))
        clear_btn.clicked.connect(self.clear_table)
        toolbar_layout.addWidget(clear_btn)
        
        toolbar_layout.addStretch()
        
        # 添加统计标签
        self.stats_label = QLabel("共 0 行数据")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 12px;
                padding: 5px 10px;
                background-color: white;
                border-radius: 4px;
            }
        """)
        toolbar_layout.addWidget(self.stats_label)
        
        main_layout.addWidget(toolbar_widget)
        
        # 表格区域
        table_widget = QWidget()
        table_layout = QVBoxLayout(table_widget)
        table_layout.setContentsMargins(0, 0, 0, 0)
        
        self.table = QTableWidget()
        if self.item_type == "consumable":
            # 杂物耗材表格：名称、规格、数量、存放位置
            self.table.setColumnCount(4)
            self.table.setHorizontalHeaderLabels(["名称", "规格", "数量", "存放位置"])
        else:
            # 设备表格：名称、规格、资产编号（按钮）、资产数量
            self.table.setColumnCount(4)
            self.table.setHorizontalHeaderLabels(["名称", "规格", "资产编号", "资产数量"])
            # 存储每行的资产编号数据
            self.equipment_assets = {}
        
        # 设置表格样式
        self.table.setStyleSheet("""
            QTableWidget {
                gridline-color: #e0e0e0;
                background-color: white;
                alternate-background-color: #f8f9fa;
                selection-background-color: #e3f2fd;
                border: 1px solid #ddd;
                border-radius: 6px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
            }
            QHeaderView::section {
                background-color: #2196F3;
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 14px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
            }
        """)
        
        # 设置表格属性
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(40)  # 行高
        
        # 初始添加几行
        for _ in range(5):
            self.add_row()
        
        table_layout.addWidget(self.table)
        main_layout.addWidget(table_widget)
        
        # 说明区域
        instruction_widget = QWidget()
        instruction_widget.setStyleSheet("""
            QWidget {
                background-color: #fff3cd;
                border: 1px solid #ffeaa7;
                border-radius: 6px;
            }
        """)
        instruction_layout = QVBoxLayout(instruction_widget)
        instruction_layout.setContentsMargins(15, 10, 15, 10)
        
        instruction_title = QLabel("💡 操作说明")
        instruction_title.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #856404;
                margin-bottom: 5px;
            }
        """)
        instruction_layout.addWidget(instruction_title)
        
        if self.item_type == "consumable":
            instructions = [
                "• 名称：必填，物品的名称",
                "• 规格：可选，物品的规格型号",
                "• 数量：必填，只接受数字",
                "• 存放位置：可选，物品的存放位置"
            ]
        else:
            instructions = [
                "• 名称：必填，设备的名称",
                "• 规格：可选，设备的规格型号",
                "• 资产编号：点击'录入资产编号'按钮，为设备录入多个资产编号和存放位置",
                "• 资产数量：自动显示已录入的资产编号数量"
            ]
        
        for instruction in instructions:
            label = QLabel(instruction)
            label.setStyleSheet("""
                QLabel {
                    color: #856404;
                    font-size: 12px;
                    padding: 2px 0;
                }
            """)
            instruction_layout.addWidget(label)
        
        main_layout.addWidget(instruction_widget)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #ddd;
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #f5f5f5;
                border-color: #bbb;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        ok_btn = QPushButton("确定添加")
        ok_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #4CAF50;
                border-radius: 6px;
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #45a049;
                border-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        
        button_layout.addWidget(cancel_btn)
        button_layout.addSpacing(10)
        button_layout.addWidget(ok_btn)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
        
        # 更新统计
        self.update_stats()
    
    def add_row(self):
        """添加新行"""
        row_count = self.table.rowCount()
        self.table.insertRow(row_count)
        
        if self.item_type == "consumable":
            # 为数量列设置初始值
            quantity_item = QTableWidgetItem("0")
            self.table.setItem(row_count, 2, quantity_item)
        else:
            # 设备：添加资产编号按钮和资产数量显示
            asset_button = QPushButton("录入资产编号")
            asset_button.clicked.connect(lambda checked, row=row_count: self.edit_assets(row))
            self.table.setCellWidget(row_count, 2, asset_button)
            
            # 资产数量显示
            count_item = QTableWidgetItem("0")
            count_item.setFlags(count_item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # 设为只读
            self.table.setItem(row_count, 3, count_item)
            
            # 初始化该行的资产数据
            self.equipment_assets[row_count] = []
        
        # 更新统计
        self.update_stats()
    
    def delete_selected_rows(self):
        """删除选中的行"""
        selected_rows = set()
        for item in self.table.selectedItems():
            selected_rows.add(item.row())
        
        # 从后往前删除，避免索引变化
        for row in sorted(selected_rows, reverse=True):
            self.table.removeRow(row)
            # 清理设备资产数据
            if self.item_type == "equipment" and row in self.equipment_assets:
                del self.equipment_assets[row]
        
        # 重新映射资产数据的行号
        if self.item_type == "equipment":
            new_assets = {}
            for old_row, assets in self.equipment_assets.items():
                new_row = old_row
                # 计算删除行后的新行号
                for deleted_row in sorted(selected_rows):
                    if old_row > deleted_row:
                        new_row -= 1
                new_assets[new_row] = assets
            self.equipment_assets = new_assets
        
        # 更新统计
        self.update_stats()
    
    def clear_table(self):
        """清空表格"""
        self.table.setRowCount(0)
        # 清空设备资产数据
        if self.item_type == "equipment":
            self.equipment_assets = {}
        # 重新添加几行
        for _ in range(5):
            self.add_row()
        
        # 更新统计
        self.update_stats()
    
    def update_stats(self):
        """更新统计信息"""
        row_count = self.table.rowCount()
        if self.item_type == "consumable":
            # 统计有名称的行数
            valid_rows = 0
            for row in range(row_count):
                name_item = self.table.item(row, 0)
                if name_item and name_item.text().strip():
                    valid_rows += 1
            self.stats_label.setText(f"共 {row_count} 行数据，其中 {valid_rows} 行有效")
        else:
            # 统计有名称的行数和总资产数
            valid_rows = 0
            total_assets = 0
            for row in range(row_count):
                name_item = self.table.item(row, 0)
                if name_item and name_item.text().strip():
                    valid_rows += 1
                if row in self.equipment_assets:
                    total_assets += len(self.equipment_assets[row])
            self.stats_label.setText(f"共 {row_count} 行数据，其中 {valid_rows} 行有效，总计 {total_assets} 个资产")
    
    def edit_assets(self, row):
        """编辑指定行的资产编号"""
        existing_assets = self.equipment_assets.get(row, [])
        dialog = AssetCodesDialog(existing_assets, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            assets = dialog.get_assets()
            self.equipment_assets[row] = assets
            
            # 更新资产数量显示
            count_item = self.table.item(row, 3)
            if count_item:
                count_item.setText(str(len(assets)))
            
            # 更新统计
            self.update_stats()
    
    def get_data(self):
        """从表格获取数据"""
        items = []
        
        if self.item_type == "consumable":
            # 杂物耗材数据处理
            for row in range(self.table.rowCount()):
                name_item = self.table.item(row, 0)
                spec_item = self.table.item(row, 1)
                quantity_item = self.table.item(row, 2)
                location_item = self.table.item(row, 3)
                
                name = name_item.text().strip() if name_item else ""
                if not name:  # 跳过空名称行
                    continue
                
                specification = spec_item.text().strip() if spec_item else ""
                location = location_item.text().strip() if location_item else ""
                
                # 处理数量
                try:
                    quantity = int(quantity_item.text()) if quantity_item and quantity_item.text().strip() else 0
                except ValueError:
                    quantity = 0
                
                items.append({
                    'name': name,
                    'specification': specification,
                    'quantity': quantity,
                    'location': location
                })
        else:
            # 设备数据处理
            for row in range(self.table.rowCount()):
                name_item = self.table.item(row, 0)
                spec_item = self.table.item(row, 1)
                
                name = name_item.text().strip() if name_item else ""
                if not name:  # 跳过空名称行
                    continue
                
                specification = spec_item.text().strip() if spec_item else ""
                assets = self.equipment_assets.get(row, [])
                
                items.append({
                    'name': name,
                    'specification': specification,
                    'assets': assets
                })
        
        return items

class AddItemDialog(QDialog):
    """添加物品对话框"""
    def __init__(self, item_type="consumable", parent=None):
        super().__init__(parent)
        self.item_type = item_type
        self.init_ui()
    
    def init_ui(self):
        item_text = "杂物耗材" if self.item_type == "consumable" else "设备"
        self.setWindowTitle(f"添加{item_text}")
        self.setModal(True)
        self.resize(500, 400)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题区域
        title_label = QLabel(f"添加新的{item_text}")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #2196F3;
                padding: 10px 0;
                border-bottom: 2px solid #2196F3;
            }
        """)
        main_layout.addWidget(title_label)
        
        # 表单区域
        form_widget = QWidget()
        form_layout = QFormLayout(form_widget)
        form_layout.setVerticalSpacing(15)
        form_layout.setHorizontalSpacing(20)
        
        # 输入字段样式
        input_style = """
            QLineEdit, QSpinBox {
                padding: 8px 12px;
                border: 2px solid #ddd;
                border-radius: 6px;
                font-size: 14px;
                min-height: 20px;
            }
            QLineEdit:focus, QSpinBox:focus {
                border-color: #2196F3;
                outline: none;
            }
        """
        
        # 标签样式
        label_style = """
            QLabel {
                font-size: 14px;
                font-weight: 500;
                color: #333;
                min-width: 80px;
            }
        """
        
        self.name_edit = QLineEdit()
        self.name_edit.setStyleSheet(input_style)
        self.name_edit.setPlaceholderText("请输入物品名称")
        name_label = QLabel("名称:")
        name_label.setStyleSheet(label_style)
        form_layout.addRow(name_label, self.name_edit)
        
        self.specification_edit = QLineEdit()
        self.specification_edit.setStyleSheet(input_style)
        self.specification_edit.setPlaceholderText("请输入规格型号（可选）")
        spec_label = QLabel("规格:")
        spec_label.setStyleSheet(label_style)
        form_layout.addRow(spec_label, self.specification_edit)
        
        if self.item_type == "consumable":
            self.quantity_spin = QSpinBox()
            self.quantity_spin.setMinimum(0)
            self.quantity_spin.setMaximum(99999)
            self.quantity_spin.setValue(1)
            self.quantity_spin.setStyleSheet(input_style)
            quantity_label = QLabel("数量:")
            quantity_label.setStyleSheet(label_style)
            form_layout.addRow(quantity_label, self.quantity_spin)
        
        self.location_edit = QLineEdit()
        self.location_edit.setStyleSheet(input_style)
        self.location_edit.setPlaceholderText("请输入存放位置（可选）")
        location_label = QLabel("存放位置:")
        location_label.setStyleSheet(label_style)
        form_layout.addRow(location_label, self.location_edit)
        
        main_layout.addWidget(form_widget)
        
        # 说明文本
        if self.item_type == "equipment":
            note_label = QLabel("提示：设备添加后，可通过入库操作添加具体的资产编号")
            note_label.setStyleSheet("""
                QLabel {
                    color: #666;
                    font-size: 12px;
                    background-color: #f5f5f5;
                    padding: 10px;
                    border-radius: 4px;
                    border-left: 4px solid #2196F3;
                }
            """)
            main_layout.addWidget(note_label)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 20px;
                border: 2px solid #ddd;
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #f5f5f5;
                border-color: #bbb;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        ok_btn = QPushButton("确定")
        ok_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 20px;
                border: 2px solid #2196F3;
                border-radius: 6px;
                background-color: #2196F3;
                color: white;
                font-size: 14px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1976D2;
                border-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        
        button_layout.addWidget(cancel_btn)
        button_layout.addSpacing(10)
        button_layout.addWidget(ok_btn)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
        
        # 设置焦点到名称输入框
        self.name_edit.setFocus()
    
    def get_data(self):
        data = {
            'name': self.name_edit.text().strip(),
            'specification': self.specification_edit.text().strip(),
            'location': self.location_edit.text().strip()
        }
        if self.item_type == "consumable":
            data['quantity'] = self.quantity_spin.value()
        return data

class InventoryOperationDialog(QDialog):
    """库存操作对话框"""
    def __init__(self, operation_type, item_type, item_data, parent=None):
        super().__init__(parent)
        self.operation_type = operation_type  # in_stock, out_stock
        self.item_type = item_type           # consumable, equipment
        self.item_data = item_data           # (id, name, specification, quantity)
        self.init_ui()
    
    def init_ui(self):
        op_text = "入库" if self.operation_type == "in_stock" else "出库"
        type_text = "杂物耗材" if self.item_type == "consumable" else "设备"
        
        self.setWindowTitle(f"{type_text}{op_text}")
        self.setModal(True)
        self.resize(600, 500)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # 标题区域
        title_label = QLabel(f"{type_text}{op_text}操作")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #2196F3;
                padding: 10px 0;
                border-bottom: 2px solid #2196F3;
            }
        """)
        main_layout.addWidget(title_label)
        
        # 物品信息区域
        info_widget = QWidget()
        info_widget.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #e9ecef;
            }
        """)
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(20, 15, 20, 15)
        
        info_title = QLabel("物品信息")
        info_title.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                color: #495057;
                margin-bottom: 10px;
            }
        """)
        info_layout.addWidget(info_title)
        
        # 物品信息表格样式布局
        info_grid = QFormLayout()
        info_grid.setVerticalSpacing(8)
        info_grid.setHorizontalSpacing(20)
        
        info_label_style = """
            QLabel {
                font-size: 13px;
                color: #6c757d;
                font-weight: 500;
            }
        """
        
        info_value_style = """
            QLabel {
                font-size: 13px;
                color: #212529;
                font-weight: normal;
                padding: 4px 8px;
                background-color: white;
                border-radius: 4px;
            }
        """
        
        name_label = QLabel("名称:")
        name_label.setStyleSheet(info_label_style)
        name_value = QLabel(self.item_data[1])
        name_value.setStyleSheet(info_value_style)
        info_grid.addRow(name_label, name_value)
        
        spec_label = QLabel("规格:")
        spec_label.setStyleSheet(info_label_style)
        spec_value = QLabel(self.item_data[2] or "无")
        spec_value.setStyleSheet(info_value_style)
        info_grid.addRow(spec_label, spec_value)
        
        qty_label = QLabel("当前数量:")
        qty_label.setStyleSheet(info_label_style)
        qty_value = QLabel(str(self.item_data[3]))
        qty_value.setStyleSheet(info_value_style)
        info_grid.addRow(qty_label, qty_value)
        
        if len(self.item_data) > 4:
            loc_label = QLabel("存放位置:")
            loc_label.setStyleSheet(info_label_style)
            loc_value = QLabel(self.item_data[4] or "无")
            loc_value.setStyleSheet(info_value_style)
            info_grid.addRow(loc_label, loc_value)
        
        info_layout.addLayout(info_grid)
        main_layout.addWidget(info_widget)
        
        # 操作区域
        operation_widget = QWidget()
        operation_layout = QFormLayout(operation_widget)
        operation_layout.setVerticalSpacing(15)
        operation_layout.setHorizontalSpacing(20)
        
        # 输入字段样式
        input_style = """
            QLineEdit, QSpinBox, QTextEdit {
                padding: 8px 12px;
                border: 2px solid #ddd;
                border-radius: 6px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus, QSpinBox:focus, QTextEdit:focus {
                border-color: #2196F3;
                outline: none;
            }
        """
        
        # 标签样式
        label_style = """
            QLabel {
                font-size: 14px;
                font-weight: 500;
                color: #333;
                min-width: 100px;
            }
        """
        
        if self.item_type == "consumable":
            # 杂物耗材操作
            self.quantity_spin = QSpinBox()
            self.quantity_spin.setMinimum(1)
            self.quantity_spin.setMaximum(99999)
            self.quantity_spin.setValue(1)
            self.quantity_spin.setStyleSheet(input_style)
            
            qty_label = QLabel(f"{op_text}数量:")
            qty_label.setStyleSheet(label_style)
            operation_layout.addRow(qty_label, self.quantity_spin)
        else:
            # 设备操作
            if self.operation_type == "in_stock":
                # 入库支持多资产录入
                asset_widget = QWidget()
                asset_layout = QHBoxLayout()
                asset_layout.setContentsMargins(0, 0, 0, 0)
                asset_layout.setSpacing(10)
                
                self.asset_code_edit = QLineEdit()
                self.asset_code_edit.setStyleSheet(input_style)
                self.asset_code_edit.setPlaceholderText("输入单个资产编号")
                
                self.multi_asset_button = QPushButton("多资产录入")
                self.multi_asset_button.setStyleSheet("""
                    QPushButton {
                        padding: 8px 16px;
                        border: 2px solid #2196F3;
                        border-radius: 6px;
                        background-color: white;
                        color: #2196F3;
                        font-size: 13px;
                        font-weight: 500;
                        min-width: 100px;
                    }
                    QPushButton:hover {
                        background-color: #2196F3;
                        color: white;
                    }
                """)
                self.multi_asset_button.clicked.connect(self.open_multi_asset_dialog)
                
                asset_layout.addWidget(self.asset_code_edit, 2)
                asset_layout.addWidget(self.multi_asset_button, 1)
                asset_widget.setLayout(asset_layout)
                
                asset_label = QLabel("资产编号:")
                asset_label.setStyleSheet(label_style)
                operation_layout.addRow(asset_label, asset_widget)
                
                self.location_edit = QLineEdit()
                self.location_edit.setStyleSheet(input_style)
                self.location_edit.setPlaceholderText("输入存放位置")
                
                location_label = QLabel("存放位置:")
                location_label.setStyleSheet(label_style)
                operation_layout.addRow(location_label, self.location_edit)
                
                # 存储多资产数据
                self.multi_assets = []
            else:
                # 设备出库 - 支持多资产出库，不需要存放位置
                asset_widget = QWidget()
                asset_layout = QHBoxLayout()
                asset_layout.setContentsMargins(0, 0, 0, 0)
                asset_layout.setSpacing(10)
                
                self.asset_code_edit = QLineEdit()
                self.asset_code_edit.setStyleSheet(input_style)
                self.asset_code_edit.setPlaceholderText("输入单个资产编号")
                
                self.multi_asset_button = QPushButton("多资产出库")
                self.multi_asset_button.setStyleSheet("""
                    QPushButton {
                        padding: 8px 16px;
                        border: 2px solid #FF5722;
                        border-radius: 6px;
                        background-color: white;
                        color: #FF5722;
                        font-size: 13px;
                        font-weight: 500;
                        min-width: 100px;
                    }
                    QPushButton:hover {
                        background-color: #FF5722;
                        color: white;
                    }
                """)
                self.multi_asset_button.clicked.connect(self.open_multi_asset_outstock_dialog)
                
                asset_layout.addWidget(self.asset_code_edit, 2)
                asset_layout.addWidget(self.multi_asset_button, 1)
                asset_widget.setLayout(asset_layout)
                
                asset_label = QLabel("资产编号:")
                asset_label.setStyleSheet(label_style)
                operation_layout.addRow(asset_label, asset_widget)
                
                # 存储多资产数据
                self.multi_assets = []
        
        # 备注区域
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(100)
        self.notes_edit.setStyleSheet(input_style)
        self.notes_edit.setPlaceholderText("输入操作备注（可选）")
        
        notes_label = QLabel("备注:")
        notes_label.setStyleSheet(label_style)
        operation_layout.addRow(notes_label, self.notes_edit)
        
        main_layout.addWidget(operation_widget)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #ddd;
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #f5f5f5;
                border-color: #bbb;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        ok_text = "确认入库" if self.operation_type == "in_stock" else "确认出库"
        ok_btn = QPushButton(ok_text)
        ok_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                border: 2px solid #2196F3;
                border-radius: 6px;
                background-color: #2196F3;
                color: white;
                font-size: 14px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1976D2;
                border-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        ok_btn.setDefault(True)
        
        button_layout.addWidget(cancel_btn)
        button_layout.addSpacing(10)
        button_layout.addWidget(ok_btn)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
    
    def open_multi_asset_dialog(self):
        """打开多资产录入对话框"""
        dialog = AssetCodesDialog(self.multi_assets, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            assets = dialog.get_assets()
            self.multi_assets = assets
            
            # 更新单资产编号显示
            if assets:
                asset_codes = [asset['asset_code'] for asset in assets if asset['asset_code'].strip()]
                if len(asset_codes) == 1:
                    self.asset_code_edit.setText(asset_codes[0])
                elif len(asset_codes) > 1:
                    self.asset_code_edit.setText(f"{asset_codes[0]} 等{len(asset_codes)}个资产")
                else:
                    self.asset_code_edit.setText("")
                
                # 如果所有资产的位置都相同，则填充到位置字段
                locations = [asset['location'] for asset in assets if asset['location'].strip()]
                if locations and all(loc == locations[0] for loc in locations):
                    self.location_edit.setText(locations[0])
            else:
                self.asset_code_edit.setText("")
    
    def open_multi_asset_outstock_dialog(self):
        """打开多资产出库对话框"""
        # 获取当前设备的所有在库资产
        equipment_id = self.item_data[0]
        db_manager = self.parent().db_manager
        asset_codes = db_manager.get_equipment_asset_codes(equipment_id)
        
        # 只显示在库状态的资产
        available_assets = [
            {'asset_code': asset[1], 'location': asset[2] or ''}
            for asset in asset_codes if asset[3] == 'in_stock'
        ]
        
        if not available_assets:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(self, "提示", "该设备没有可出库的资产")
            return
        
        dialog = MultiAssetOutstockDialog(available_assets, self.multi_assets, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected_assets = dialog.get_selected_assets()
            self.multi_assets = selected_assets
            
            # 更新单资产编号显示
            if selected_assets:
                asset_codes = [asset['asset_code'] for asset in selected_assets]
                if len(asset_codes) == 1:
                    self.asset_code_edit.setText(asset_codes[0])
                elif len(asset_codes) > 1:
                    self.asset_code_edit.setText(f"{asset_codes[0]} 等{len(asset_codes)}个资产")
                else:
                    self.asset_code_edit.setText("")
            else:
                self.asset_code_edit.setText("")
    
    def get_data(self):
        data = {
            'notes': self.notes_edit.toPlainText().strip()
        }
        if self.item_type == "consumable":
            data['quantity'] = self.quantity_spin.value()
        else:
            # 检查是否使用了多资产模式
            if hasattr(self, 'multi_assets') and self.multi_assets:
                data['multi_assets'] = self.multi_assets
                data['asset_code'] = ''  # 多资产模式下单个资产编号为空
            else:
                data['asset_code'] = self.asset_code_edit.text().strip()
            
            # 入库时需要位置信息，出库时不需要
            if self.operation_type == "in_stock":
                data['location'] = self.location_edit.text().strip()
        return data

class MultiAssetOutstockDialog(QDialog):
    """多资产出库对话框"""
    def __init__(self, available_assets, selected_assets=None, parent=None):
        super().__init__(parent)
        self.available_assets = available_assets
        self.selected_assets = selected_assets or []
        self.init_ui()
        self.load_assets()
    
    def init_ui(self):
        self.setWindowTitle("选择要出库的资产")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout()
        
        # 说明文本
        instruction_label = QLabel("请选择要出库的资产编号（可多选）：")
        layout.addWidget(instruction_label)
        
        # 添加选择统计标签
        self.selection_label = QLabel("已选择：0 个资产")
        self.selection_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.selection_label)
        
        # 资产列表表格
        self.asset_table = QTableWidget()
        self.asset_table.setColumnCount(3)
        self.asset_table.setHorizontalHeaderLabels(["选择", "资产编号", "存放位置"])
        
        # 设置表格属性
        self.asset_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.asset_table.setAlternatingRowColors(True)  # 交替行颜色
        self.asset_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)  # 禁止编辑
        
        header = self.asset_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(0, 80)  # 固定复选框列宽度
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        
        # 设置行高
        self.asset_table.verticalHeader().setDefaultSectionSize(35)
        
        layout.addWidget(self.asset_table)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(select_all_btn)
        
        select_none_btn = QPushButton("取消全选")
        select_none_btn.clicked.connect(self.select_none)
        button_layout.addWidget(select_none_btn)
        
        button_layout.addStretch()
        
        # 对话框按钮
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        button_layout.addWidget(buttons)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def load_assets(self):
        """加载资产列表"""
        self.asset_table.setRowCount(len(self.available_assets))
        
        for row, asset in enumerate(self.available_assets):
            # 复选框 - 创建一个容器widget来居中显示复选框
            checkbox_widget = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_widget)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            checkbox = QCheckBox()
            checkbox.setStyleSheet("""
                QCheckBox {
                    spacing: 5px;
                }
                QCheckBox::indicator {
                    width: 20px;
                    height: 20px;
                }
                QCheckBox::indicator:unchecked {
                    border: 2px solid #cccccc;
                    background-color: white;
                    border-radius: 4px;
                }
                QCheckBox::indicator:checked {
                    border: 2px solid #2196F3;
                    background-color: #2196F3;
                    border-radius: 4px;
                }
                QCheckBox::indicator:checked:hover {
                    background-color: #1976D2;
                }
                QCheckBox::indicator:unchecked:hover {
                    border: 2px solid #1976D2;
                }
            """)
            
            # 检查是否已经被选中
            if any(sel['asset_code'] == asset['asset_code'] for sel in self.selected_assets):
                checkbox.setChecked(True)
            
            # 连接状态变化信号用于调试
            checkbox.stateChanged.connect(lambda state, r=row: self.on_checkbox_changed(r, state))
            
            checkbox_layout.addWidget(checkbox)
            self.asset_table.setCellWidget(row, 0, checkbox_widget)
            
            # 资产编号
            asset_item = QTableWidgetItem(asset['asset_code'])
            asset_item.setFlags(asset_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.asset_table.setItem(row, 1, asset_item)
            
            # 存放位置
            location_item = QTableWidgetItem(asset['location'])
            location_item.setFlags(location_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.asset_table.setItem(row, 2, location_item)
        
        # 初始化选择统计
        self.update_selection_count()
    
    def on_checkbox_changed(self, row, state):
        """复选框状态变化处理"""
        asset_code = self.asset_table.item(row, 1).text()
        print(f"Row {row}, Asset {asset_code}, State: {'Checked' if state == 2 else 'Unchecked'}")
        self.update_selection_count()
    
    def update_selection_count(self):
        """更新选择统计"""
        count = 0
        for row in range(self.asset_table.rowCount()):
            checkbox_widget = self.asset_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    count += 1
        self.selection_label.setText(f"已选择：{count} 个资产")
    
    def select_all(self):
        """全选"""
        for row in range(self.asset_table.rowCount()):
            checkbox_widget = self.asset_table.cellWidget(row, 0)
            if checkbox_widget:
                # 从容器widget中找到复选框
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(True)
        self.update_selection_count()
    
    def select_none(self):
        """取消全选"""
        for row in range(self.asset_table.rowCount()):
            checkbox_widget = self.asset_table.cellWidget(row, 0)
            if checkbox_widget:
                # 从容器widget中找到复选框
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(False)
        self.update_selection_count()
    
    def get_selected_assets(self):
        """获取选中的资产"""
        selected = []
        for row in range(self.asset_table.rowCount()):
            checkbox_widget = self.asset_table.cellWidget(row, 0)
            if checkbox_widget:
                # 从容器widget中找到复选框
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    asset_code = self.asset_table.item(row, 1).text()
                    location = self.asset_table.item(row, 2).text()
                    selected.append({
                        'asset_code': asset_code,
                        'location': location
                    })
        return selected

class LogViewDialog(QDialog):
    """日志查看对话框"""
    def __init__(self, db_manager, item_type=None, item_id=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.item_type = item_type
        self.item_id = item_id
        self.init_ui()
        self.load_logs()
    
    def init_ui(self):
        self.setWindowTitle("操作日志")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout()
        
        self.log_table = QTableWidget()
        if self.item_type and self.item_id:
            # 单个物品的日志
            if self.item_type == "consumable":
                # 杂物耗材日志不显示资产编号
                self.log_table.setColumnCount(4)
                self.log_table.setHorizontalHeaderLabels(["操作类型", "数量", "操作时间", "备注"])
            else:
                # 设备日志显示资产编号
                self.log_table.setColumnCount(5)
                self.log_table.setHorizontalHeaderLabels(["操作类型", "数量", "资产编号", "操作时间", "备注"])
        else:
            # 所有日志
            self.log_table.setColumnCount(6)
            self.log_table.setHorizontalHeaderLabels(["操作类型", "物品类型", "物品名称", "数量", "资产编号", "操作时间"])
        
        header = self.log_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        self.log_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.log_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.log_table)
        
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button)
        
        self.setLayout(layout)
    
    def load_logs(self):
        logs = self.db_manager.get_operation_logs(self.item_type, self.item_id)
        self.log_table.setRowCount(len(logs))
        
        for row, log in enumerate(logs):
            if self.item_type and self.item_id:
                # 单个物品日志
                operation_type, item_name, quantity, asset_code, operation_date, notes = log
                self.log_table.setItem(row, 0, QTableWidgetItem("入库" if operation_type == "in_stock" else "出库"))
                
                if self.item_type == "consumable":
                    # 杂物耗材日志：操作类型、数量、操作时间、备注
                    self.log_table.setItem(row, 1, QTableWidgetItem(str(quantity) if quantity else ""))
                    self.log_table.setItem(row, 2, QTableWidgetItem(operation_date))
                    self.log_table.setItem(row, 3, QTableWidgetItem(notes or ""))
                else:
                    # 设备日志：操作类型、数量、资产编号、操作时间、备注
                    self.log_table.setItem(row, 1, QTableWidgetItem(str(quantity) if quantity else ""))
                    self.log_table.setItem(row, 2, QTableWidgetItem(asset_code or ""))
                    self.log_table.setItem(row, 3, QTableWidgetItem(operation_date))
                    self.log_table.setItem(row, 4, QTableWidgetItem(notes or ""))
            else:
                # 所有日志
                operation_type, item_type, item_name, quantity, asset_code, operation_date, notes = log
                self.log_table.setItem(row, 0, QTableWidgetItem("入库" if operation_type == "in_stock" else "出库"))
                self.log_table.setItem(row, 1, QTableWidgetItem("杂物耗材" if item_type == "consumable" else "设备"))
                self.log_table.setItem(row, 2, QTableWidgetItem(item_name))
                self.log_table.setItem(row, 3, QTableWidgetItem(str(quantity) if quantity else ""))
                self.log_table.setItem(row, 4, QTableWidgetItem(asset_code or ""))
                self.log_table.setItem(row, 5, QTableWidgetItem(operation_date))

class AssetCodeDialog(QDialog):
    """资产编号查看对话框"""
    def __init__(self, db_manager, equipment_id, equipment_name, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.equipment_id = equipment_id
        self.equipment_name = equipment_name
        self.init_ui()
        self.load_asset_codes()
    
    def init_ui(self):
        self.setWindowTitle(f"{self.equipment_name} - 资产编号")
        self.setModal(True)
        self.resize(500, 400)
        
        layout = QVBoxLayout()
        
        self.asset_table = QTableWidget()
        self.asset_table.setColumnCount(3)
        self.asset_table.setHorizontalHeaderLabels(["资产编号", "存放位置", "状态"])
        
        header = self.asset_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        self.asset_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.asset_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.asset_table)
        
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button)
        
        self.setLayout(layout)
    
    def load_asset_codes(self):
        assets = self.db_manager.get_equipment_asset_codes(self.equipment_id)
        self.asset_table.setRowCount(len(assets))
        
        for row, (asset_id, asset_code, location, status) in enumerate(assets):
            self.asset_table.setItem(row, 0, QTableWidgetItem(asset_code))
            self.asset_table.setItem(row, 1, QTableWidgetItem(location or ""))
            status_text = "在库" if status == "in_stock" else "出库"
            self.asset_table.setItem(row, 2, QTableWidgetItem(status_text))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db_manager = DatabaseManager()
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        self.setWindowTitle("🏢 现代化库存管理系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置主窗口样式
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f8f9fa, stop:1 #e9ecef);
            }
            QWidget {
                font-family: 'Segoe UI', 'Microsoft YaHei', 'PingFang SC', sans-serif;
                font-size: 13px;
            }
            QLabel {
                color: #495057;
            }
            QMessageBox {
                background-color: white;
                border-radius: 8px;
            }
            QMessageBox QLabel {
                font-size: 14px;
                color: #495057;
            }
            QMessageBox QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 500;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #1976D2;
            }
            QMessageBox QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建中央部件
        central_widget = QWidget()
        central_widget.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 10, 20, 20)
        layout.setSpacing(15)
        central_widget.setLayout(layout)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 2px solid #dee2e6;
                border-radius: 8px;
                background-color: white;
                margin-top: -2px;
            }
            QTabBar::tab {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #f8f9fa);
                border: 2px solid #dee2e6;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 12px 24px;
                margin-right: 2px;
                font-size: 14px;
                font-weight: 500;
                color: #495057;
            }
            QTabBar::tab:selected {
                background: white;
                border-color: #2196F3;
                color: #2196F3;
                font-weight: 600;
            }
            QTabBar::tab:hover:!selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f8f9fa, stop:1 #e9ecef);
                color: #2196F3;
            }
        """)
        layout.addWidget(self.tab_widget)
        
        # 杂物耗材标签页
        self.consumables_widget = QWidget()
        self.consumables_widget.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        self.consumables_layout = QVBoxLayout()
        self.consumables_layout.setContentsMargins(15, 15, 15, 15)
        self.consumables_layout.setSpacing(10)
        self.consumables_widget.setLayout(self.consumables_layout)
        
        self.consumables_table = QTableWidget()
        self.consumables_table.setColumnCount(5)
        self.consumables_table.setHorizontalHeaderLabels(["ID", "名称", "规格", "数量", "存放位置"])
        self.consumables_table.hideColumn(0)  # 隐藏ID列
        
        # 美化杂物耗材表格
        self.apply_modern_table_style(self.consumables_table)
        
        header = self.consumables_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.consumables_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.consumables_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        self.consumables_layout.addWidget(self.consumables_table)
        self.tab_widget.addTab(self.consumables_widget, "杂物耗材")
        
        # 设备标签页
        self.equipment_widget = QWidget()
        self.equipment_widget.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        self.equipment_layout = QVBoxLayout()
        self.equipment_layout.setContentsMargins(15, 15, 15, 15)
        self.equipment_layout.setSpacing(10)
        self.equipment_widget.setLayout(self.equipment_layout)
        
        self.equipment_table = QTableWidget()
        self.equipment_table.setColumnCount(4)
        self.equipment_table.setHorizontalHeaderLabels(["ID", "名称", "规格", "数量"])
        self.equipment_table.hideColumn(0)  # 隐藏ID列
        
        # 美化设备表格
        self.apply_modern_table_style(self.equipment_table)
        
        header = self.equipment_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.equipment_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.equipment_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        # 双击查看资产编号
        self.equipment_table.cellDoubleClicked.connect(self.show_asset_codes)
        
        self.equipment_layout.addWidget(self.equipment_table)
        
        # 添加标签页
        self.tab_widget.addTab(self.consumables_widget, "📦 杂物耗材")
        self.tab_widget.addTab(self.equipment_widget, "🔧 设备")
        
        # 创建状态栏
        self.create_status_bar()
    
    def apply_modern_table_style(self, table):
        """应用现代化表格样式"""
        table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                gridline-color: #f1f3f4;
                selection-background-color: #e3f2fd;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 12px 8px;
                border-bottom: 1px solid #f8f9fa;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #1976d2;
            }
            QTableWidget::item:hover {
                background-color: #f5f5f5;
            }
            QHeaderView::section {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2196F3, stop:1 #1976D2);
                color: white;
                padding: 12px 8px;
                border: none;
                font-weight: 600;
                font-size: 14px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 8px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 8px;
            }
            QTableWidget::horizontalHeader {
                background-color: #2196F3;
            }
            QScrollBar:vertical {
                background-color: #f8f9fa;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background-color: #dee2e6;
                border-radius: 6px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #adb5bd;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        
        # 设置表格属性
        table.setAlternatingRowColors(True)
        table.verticalHeader().setDefaultSectionSize(50)
        table.verticalHeader().hide()
        table.setShowGrid(True)
    
    def create_toolbar(self):
        """创建现代化工具栏"""
        toolbar = QToolBar()
        toolbar.setStyleSheet("""
            QToolBar {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #f8f9fa);
                border: none;
                border-bottom: 2px solid #e9ecef;
                padding: 8px;
                spacing: 4px;
            }
            QToolButton {
                background-color: white;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 10px 16px;
                margin: 2px;
                font-size: 13px;
                font-weight: 500;
                color: #495057;
                min-width: 80px;
            }
            QToolButton:hover {
                background-color: #f8f9fa;
                border-color: #2196F3;
                color: #2196F3;
            }
            QToolButton:pressed {
                background-color: #e3f2fd;
                border-color: #1976D2;
                color: #1976D2;
            }
            QToolBar::separator {
                background-color: #dee2e6;
                width: 2px;
                margin: 4px 8px;
            }
        """)
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        self.addToolBar(toolbar)
        
        # 添加物品
        add_action = QAction("➕ 添加", self)
        add_action.setToolTip("添加新的物品或设备")
        add_action.triggered.connect(self.add_item)
        toolbar.addAction(add_action)
        
        # 批量添加
        batch_add_action = QAction("📋 批量添加", self)
        batch_add_action.setToolTip("批量添加多个物品或设备")
        batch_add_action.triggered.connect(self.batch_add_items)
        toolbar.addAction(batch_add_action)
        
        toolbar.addSeparator()
        
        # 入库
        in_stock_action = QAction("📥 入库", self)
        in_stock_action.setToolTip("物品入库操作")
        in_stock_action.triggered.connect(self.in_stock)
        toolbar.addAction(in_stock_action)
        
        # 出库
        out_stock_action = QAction("📤 出库", self)
        out_stock_action.setToolTip("物品出库操作")
        out_stock_action.triggered.connect(self.out_stock)
        toolbar.addAction(out_stock_action)
        
        toolbar.addSeparator()
        
        # 导入
        import_action = QAction("📂 导入", self)
        import_action.setToolTip("从CSV文件导入数据")
        import_action.triggered.connect(self.import_data)
        toolbar.addAction(import_action)
        
        # 导出
        export_action = QAction("📄 导出", self)
        export_action.setToolTip("导出数据到CSV文件")
        export_action.triggered.connect(self.export_data)
        toolbar.addAction(export_action)
        
        # 导入模板下载
        template_action = QAction("📝 模板", self)
        template_action.setToolTip("下载导入模板")
        template_action.triggered.connect(self.download_template)
        toolbar.addAction(template_action)
        
        toolbar.addSeparator()
        
        # 日志
        log_action = QAction("📊 日志", self)
        log_action.setToolTip("查看操作日志")
        log_action.triggered.connect(self.show_logs)
        toolbar.addAction(log_action)
        
        toolbar.addSeparator()
        
        # 删除
        delete_action = QAction("🗑️ 删除", self)
        delete_action.setToolTip("删除选中的物品")
        delete_action.triggered.connect(self.delete_item)
        toolbar.addAction(delete_action)
    
    def create_status_bar(self):
        """创建现代化状态栏"""
        status_bar = self.statusBar()
        status_bar.setStyleSheet("""
            QStatusBar {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff, stop:1 #f8f9fa);
                border-top: 1px solid #dee2e6;
                color: #6c757d;
                font-size: 12px;
                padding: 5px;
            }
            QStatusBar::item {
                border: none;
            }
        """)
        
        # 添加状态信息
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #28a745; font-weight: 500;")
        status_bar.addWidget(self.status_label)
        
        # 添加分隔符
        status_bar.addPermanentWidget(QLabel(" | "))
        
        # 添加数据统计
        self.stats_label = QLabel("统计信息加载中...")
        status_bar.addPermanentWidget(self.stats_label)
        
        # 添加版本信息
        version_label = QLabel("v2.0 现代化版本")
        version_label.setStyleSheet("color: #6c757d; font-style: italic;")
        status_bar.addPermanentWidget(version_label)
    
    def update_status_bar(self):
        """更新状态栏信息"""
        try:
            # 获取统计信息
            consumables_count = self.consumables_table.rowCount()
            equipment_count = self.equipment_table.rowCount()
            
            # 更新统计标签
            self.stats_label.setText(f"杂物耗材: {consumables_count} 项 | 设备: {equipment_count} 项")
            self.status_label.setText("数据已更新")
        except Exception as e:
            self.status_label.setText("状态更新失败")
    
    def get_current_table_and_type(self):
        """获取当前活动的表格和类型"""
        current_index = self.tab_widget.currentIndex()
        if current_index == 0:
            return self.consumables_table, "consumable"
        else:
            return self.equipment_table, "equipment"
    
    def load_data(self):
        """加载数据到表格"""
        # 加载杂物耗材
        consumables = self.db_manager.get_all_consumables()
        self.consumables_table.setRowCount(len(consumables))
        
        for row, (id, name, specification, quantity, location) in enumerate(consumables):
            self.consumables_table.setItem(row, 0, QTableWidgetItem(str(id)))
            self.consumables_table.setItem(row, 1, QTableWidgetItem(name))
            self.consumables_table.setItem(row, 2, QTableWidgetItem(specification or ""))
            self.consumables_table.setItem(row, 3, QTableWidgetItem(str(quantity)))
            self.consumables_table.setItem(row, 4, QTableWidgetItem(location or ""))
        
        # 加载设备
        equipment = self.db_manager.get_all_equipment()
        self.equipment_table.setRowCount(len(equipment))
        
        for row, (id, name, specification, quantity) in enumerate(equipment):
            self.equipment_table.setItem(row, 0, QTableWidgetItem(str(id)))
            self.equipment_table.setItem(row, 1, QTableWidgetItem(name))
            self.equipment_table.setItem(row, 2, QTableWidgetItem(specification or ""))
            self.equipment_table.setItem(row, 3, QTableWidgetItem(str(quantity)))
        
        # 更新状态栏
        if hasattr(self, 'stats_label'):
            self.update_status_bar()
    
    def add_item(self):
        """添加物品"""
        table, item_type = self.get_current_table_and_type()
        
        dialog = AddItemDialog(item_type, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "警告", "请输入名称")
                return
            
            if item_type == "consumable":
                self.db_manager.add_consumable(data['name'], data['specification'], data['quantity'], data['location'])
            else:
                self.db_manager.add_equipment(data['name'], data['specification'])
            
            self.load_data()
            QMessageBox.information(self, "成功", "添加成功")
    
    def batch_add_items(self):
        """批量添加物品"""
        table, item_type = self.get_current_table_and_type()
        
        dialog = BatchAddDialog(item_type, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            items = dialog.get_data()
            if not items:
                QMessageBox.warning(self, "警告", "没有有效的数据")
                return
            
            success_count = 0
            error_count = 0
            error_messages = []
            
            for item in items:
                try:
                    if item_type == "consumable":
                        # 批量添加杂物耗材
                        if not item.get('name'):
                            continue
                        
                        self.db_manager.add_consumable(
                            item['name'], 
                            item.get('specification', ''), 
                            item.get('quantity', 0),
                            item.get('location', '')
                        )
                        success_count += 1
                        
                    else:
                        # 批量添加设备
                        if not item.get('name'):
                            continue
                        
                        # 先添加设备
                        equipment_id = self.db_manager.add_equipment(
                            item['name'], 
                            item.get('specification', '')
                        )
                        
                        # 然后添加资产编号
                        assets = item.get('assets', [])
                        for asset in assets:
                            if asset.get('asset_code'):
                                try:
                                    self.db_manager.add_equipment_asset(
                                        equipment_id,
                                        asset['asset_code'],
                                        asset.get('location', '')
                                    )
                                except Exception as e:
                                    error_messages.append(f"资产编号 {asset['asset_code']} 添加失败: 可能已存在")
                                    error_count += 1
                        
                        success_count += 1
                        
                except Exception as e:
                    error_count += 1
                    error_messages.append(f"添加 {item.get('name', '未知')} 失败: {str(e)}")
            
            self.load_data()
            
            # 显示结果
            message = f"批量添加完成！\n成功: {success_count} 项"
            if error_count > 0:
                message += f"\n失败: {error_count} 项"
                if error_messages:
                    message += "\n\n错误详情:\n" + "\n".join(error_messages[:5])  # 只显示前5个错误
                    if len(error_messages) > 5:
                        message += f"\n... 还有 {len(error_messages) - 5} 个错误"
            
            if error_count > 0:
                QMessageBox.warning(self, "批量添加结果", message)
            else:
                QMessageBox.information(self, "批量添加成功", message)
    
    def get_selected_item(self, table):
        """获取选中的物品"""
        current_row = table.currentRow()
        if current_row < 0:
            return None
        
        id_item = table.item(current_row, 0)
        name_item = table.item(current_row, 1)
        spec_item = table.item(current_row, 2)
        quantity_item = table.item(current_row, 3)
        location_item = table.item(current_row, 4) if table.columnCount() > 4 else None
        
        if not all([id_item, name_item, quantity_item]):
            return None
        
        result = [
            int(id_item.text()),
            name_item.text(),
            spec_item.text() if spec_item else "",
            int(quantity_item.text()) if quantity_item and quantity_item.text().strip() else 0
        ]
        
        if location_item is not None:
            result.append(location_item.text() if location_item else "")
        
        return tuple(result)
    
    def in_stock(self):
        """入库操作"""
        table, item_type = self.get_current_table_and_type()
        item_data = self.get_selected_item(table)
        
        if not item_data:
            QMessageBox.warning(self, "警告", "请选择要入库的物品")
            return
        
        dialog = InventoryOperationDialog("in_stock", item_type, item_data, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            
            if item_type == "consumable":
                quantity = data.get('quantity', 0)
                notes = data.get('notes', '')
                if quantity <= 0:
                    QMessageBox.warning(self, "警告", "请输入有效的数量")
                    return
                
                success = self.db_manager.update_consumable_quantity(item_data[0], quantity, "in_stock", notes)
                if success:
                    self.load_data()
                    QMessageBox.information(self, "成功", f"入库成功，数量: {quantity}")
                else:
                    QMessageBox.warning(self, "错误", "入库失败")
            else:
                # 检查是否使用多资产模式
                multi_assets = data.get('multi_assets', [])
                if multi_assets:
                    # 多资产入库
                    success_count = 0
                    failed_assets = []
                    notes = data.get('notes', '')
                    
                    for asset in multi_assets:
                        asset_code = asset.get('asset_code', '').strip()
                        location = asset.get('location', '').strip()
                        if asset_code:
                            success = self.db_manager.add_equipment_asset(item_data[0], asset_code, location, notes)
                            if success:
                                success_count += 1
                            else:
                                failed_assets.append(asset_code)
                    
                    if success_count > 0:
                        self.load_data()
                        if failed_assets:
                            QMessageBox.warning(self, "部分成功", 
                                              f"成功入库 {success_count} 个资产\n失败资产编号: {', '.join(failed_assets)}\n可能是资产编号已存在")
                        else:
                            QMessageBox.information(self, "成功", f"成功入库 {success_count} 个资产")
                    else:
                        QMessageBox.warning(self, "错误", "所有资产入库失败，资产编号可能已存在")
                else:
                    # 单资产入库
                    asset_code = data.get('asset_code', '').strip()
                    location = data.get('location', '').strip()
                    notes = data.get('notes', '')
                    if not asset_code:
                        QMessageBox.warning(self, "警告", "请输入资产编号")
                        return
                    
                    success = self.db_manager.add_equipment_asset(item_data[0], asset_code, location, notes)
                    if success:
                        self.load_data()
                        QMessageBox.information(self, "成功", f"入库成功，资产编号: {asset_code}")
                    else:
                        QMessageBox.warning(self, "错误", "入库失败，资产编号可能已存在")
    
    def out_stock(self):
        """出库操作"""
        table, item_type = self.get_current_table_and_type()
        item_data = self.get_selected_item(table)
        
        if not item_data:
            QMessageBox.warning(self, "警告", "请选择要出库的物品")
            return
        
        if item_data[3] <= 0:
            QMessageBox.warning(self, "警告", "库存不足，无法出库")
            return
        
        dialog = InventoryOperationDialog("out_stock", item_type, item_data, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            
            if item_type == "consumable":
                quantity = data.get('quantity', 0)
                notes = data.get('notes', '')
                if quantity <= 0:
                    QMessageBox.warning(self, "警告", "请输入有效的数量")
                    return
                
                if quantity > item_data[3]:
                    QMessageBox.warning(self, "警告", f"出库数量不能超过库存数量 ({item_data[3]})")
                    return
                
                success = self.db_manager.update_consumable_quantity(item_data[0], -quantity, "out_stock", notes)
                if success:
                    self.load_data()
                    QMessageBox.information(self, "成功", f"出库成功，数量: {quantity}")
                else:
                    QMessageBox.warning(self, "错误", "出库失败")
            else:
                # 检查是否使用多资产模式
                multi_assets = data.get('multi_assets', [])
                if multi_assets:
                    # 多资产出库
                    success_count = 0
                    failed_assets = []
                    notes = data.get('notes', '')
                    
                    for asset in multi_assets:
                        asset_code = asset.get('asset_code', '').strip()
                        if asset_code:
                            success = self.db_manager.remove_equipment_asset(item_data[0], asset_code, notes)
                            if success:
                                success_count += 1
                            else:
                                failed_assets.append(asset_code)
                    
                    if success_count > 0:
                        self.load_data()
                        if failed_assets:
                            QMessageBox.warning(self, "部分成功", 
                                              f"成功出库 {success_count} 个资产\n失败资产编号: {', '.join(failed_assets)}\n可能是资产编号不存在或已出库")
                        else:
                            QMessageBox.information(self, "成功", f"成功出库 {success_count} 个资产")
                    else:
                        QMessageBox.warning(self, "错误", "所有资产出库失败，请检查资产编号是否正确或已在库")
                else:
                    # 单资产出库
                    asset_code = data.get('asset_code', '').strip()
                    notes = data.get('notes', '')
                    if not asset_code:
                        QMessageBox.warning(self, "警告", "请输入资产编号")
                        return
                    
                    success = self.db_manager.remove_equipment_asset(item_data[0], asset_code, notes)
                    if success:
                        self.load_data()
                        QMessageBox.information(self, "成功", f"出库成功，资产编号: {asset_code}")
                    else:
                        QMessageBox.warning(self, "错误", "出库失败，请检查资产编号是否正确或已在库")
    
    def show_asset_codes(self, row, column):
        """显示设备的资产编号"""
        if self.tab_widget.currentIndex() != 1:  # 只在设备标签页有效
            return
        
        item_data = self.get_selected_item(self.equipment_table)
        if item_data:
            dialog = AssetCodeDialog(self.db_manager, item_data[0], item_data[1], self)
            dialog.exec()
    
    def show_logs(self):
        """显示日志"""
        table, item_type = self.get_current_table_and_type()
        item_data = self.get_selected_item(table)
        
        if item_data:
            # 显示选中物品的日志
            dialog = LogViewDialog(self.db_manager, item_type, item_data[0], self)
        else:
            # 显示所有日志
            dialog = LogViewDialog(self.db_manager, None, None, self)
        
        dialog.exec()
    
    def delete_item(self):
        """删除物品"""
        table, item_type = self.get_current_table_and_type()
        item_data = self.get_selected_item(table)
        
        if not item_data:
            QMessageBox.warning(self, "警告", "请选择要删除的物品")
            return
        
        reply = QMessageBox.question(self, "确认删除", 
                                   f"确定要删除 '{item_data[1]}' 吗？\n此操作不可撤销。",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            if item_type == "consumable":
                success = self.db_manager.delete_consumable(item_data[0])
            else:
                success = self.db_manager.delete_equipment(item_data[0])
            
            if success:
                self.load_data()
                QMessageBox.information(self, "成功", "删除成功")
            else:
                QMessageBox.warning(self, "错误", "删除失败")
    
    def import_data(self):
        """导入数据"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择导入文件", "", "CSV Files (*.csv)")
        if not file_path:
            return
        
        table, item_type = self.get_current_table_and_type()
        
        try:
            with open(file_path, 'r', encoding='utf-8-sig', newline='') as file:
                reader = csv.reader(file)
                header = next(reader, None)
                
                if not header:
                    QMessageBox.warning(self, "错误", "文件格式错误")
                    return
                
                count = 0
                for row in reader:
                    if len(row) < 2:
                        continue
                    
                    name = row[0].strip()
                    specification = row[1].strip() if len(row) > 1 else ""
                    
                    if not name:
                        continue
                    
                    if item_type == "consumable":
                        quantity = int(row[2]) if len(row) > 2 and row[2].strip().isdigit() else 0
                        location = row[3].strip() if len(row) > 3 else ""
                        self.db_manager.add_consumable(name, specification, quantity, location)
                    else:
                        self.db_manager.add_equipment(name, specification)
                    
                    count += 1
                
                self.load_data()
                QMessageBox.information(self, "成功", f"导入完成，共导入 {count} 条记录")
        
        except Exception as e:
            QMessageBox.warning(self, "错误", f"导入失败: {str(e)}")
    
    def export_data(self):
        """导出数据"""
        table, item_type = self.get_current_table_and_type()
        
        file_path, _ = QFileDialog.getSaveFileName(self, "保存导出文件", 
                                                 f"{'杂物耗材' if item_type == 'consumable' else '设备'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                                 "CSV Files (*.csv)")
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8-sig', newline='') as file:
                writer = csv.writer(file)
                
                if item_type == "consumable":
                    writer.writerow(["名称", "规格", "数量", "存放位置"])
                    data = self.db_manager.get_all_consumables()
                    for id, name, specification, quantity, location in data:
                        writer.writerow([name, specification or "", quantity, location or ""])
                else:
                    writer.writerow(["名称", "规格", "数量"])
                    data = self.db_manager.get_all_equipment()
                    for id, name, specification, quantity in data:
                        writer.writerow([name, specification or "", quantity])
            
            QMessageBox.information(self, "成功", f"导出完成，文件保存至: {file_path}")
        
        except Exception as e:
            QMessageBox.warning(self, "错误", f"导出失败: {str(e)}")
    
    def download_template(self):
        """下载导入模板"""
        table, item_type = self.get_current_table_and_type()
        
        file_path, _ = QFileDialog.getSaveFileName(self, "保存模板文件", 
                                                 f"{'杂物耗材' if item_type == 'consumable' else '设备'}_导入模板.csv",
                                                 "CSV Files (*.csv)")
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8-sig', newline='') as file:
                writer = csv.writer(file)
                
                if item_type == "consumable":
                    writer.writerow(["名称", "规格", "数量", "存放位置"])
                    writer.writerow(["示例笔", "0.5mm黑色", "100", "1号箱"])
                    writer.writerow(["示例本", "A4白纸", "50", "2号箱"])
                else:
                    writer.writerow(["名称", "规格"])
                    writer.writerow(["示例电脑", "ThinkPad E15"])
                    writer.writerow(["示例打印机", "HP LaserJet Pro"])
            
            QMessageBox.information(self, "成功", f"模板下载完成，文件保存至: {file_path}")
        
        except Exception as e:
            QMessageBox.warning(self, "错误", f"模板下载失败: {str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec()) 