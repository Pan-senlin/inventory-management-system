#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
库存管理系统主入口文件
使用Python + PyQt6 + SQLite3实现
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from main_window import MainWindow

def main():
    """主函数"""
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 设置应用程序属性
    app.setApplicationName("库存管理系统")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("库存管理")
    
    # 设置高DPI支持（PyQt6中默认启用，无需手动设置）
    try:
        app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    except AttributeError:
        # 在较新的PyQt6版本中，这些属性可能不存在
        pass
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec())

if __name__ == "__main__":
    main() 