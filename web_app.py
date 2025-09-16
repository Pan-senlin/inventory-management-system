from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
try:
    from database_cloud import CloudDatabaseManager as DatabaseManager
    print("Web应用使用云端数据库连接")
except ImportError:
    from database import DatabaseManager
    print("Web应用使用本地数据库连接")
import os
import json
from datetime import datetime

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 初始化数据库管理器
db_manager = DatabaseManager()

# API路由

@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

@app.route('/api/consumables', methods=['GET'])
def get_consumables():
    """获取所有杂物耗材"""
    try:
        consumables = db_manager.get_all_consumables()
        result = []
        for item in consumables:
            result.append({
                'id': item[0],
                'name': item[1],
                'specification': item[2],
                'quantity': item[3],
                'location': item[4] if len(item) > 4 else None
            })
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/equipment', methods=['GET'])
def get_equipment():
    """获取所有设备"""
    try:
        equipment = db_manager.get_all_equipment()
        result = []
        for item in equipment:
            result.append({
                'id': item[0],
                'name': item[1],
                'specification': item[2],
                'quantity': item[3]
            })
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/consumables', methods=['POST'])
def add_consumable():
    """添加杂物耗材"""
    try:
        data = request.json
        name = data.get('name')
        specification = data.get('specification', '')
        quantity = data.get('quantity', 0)
        location = data.get('location', '')
        
        if not name:
            return jsonify({'success': False, 'error': '名称不能为空'}), 400
        
        success = db_manager.add_consumable(name, specification, quantity, location)
        if success:
            return jsonify({'success': True, 'message': '添加成功'})
        else:
            return jsonify({'success': False, 'error': '添加失败'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/equipment', methods=['POST'])
def add_equipment():
    """添加设备"""
    try:
        data = request.json
        name = data.get('name')
        specification = data.get('specification', '')
        location = data.get('location', '')
        
        if not name:
            return jsonify({'success': False, 'error': '名称不能为空'}), 400
        
        success = db_manager.add_equipment(name, specification, location)
        if success:
            return jsonify({'success': True, 'message': '添加成功'})
        else:
            return jsonify({'success': False, 'error': '添加失败'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/consumables/<int:item_id>/stock', methods=['POST'])
def update_consumable_stock():
    """更新杂物耗材库存"""
    try:
        data = request.json
        operation = data.get('operation')  # 'in_stock' or 'out_stock'
        quantity = data.get('quantity', 0)
        notes = data.get('notes', '')
        
        if operation not in ['in_stock', 'out_stock']:
            return jsonify({'success': False, 'error': '无效的操作类型'}), 400
        
        quantity_change = quantity if operation == 'in_stock' else -quantity
        success = db_manager.update_consumable_quantity(item_id, quantity_change, operation, notes)
        
        if success:
            return jsonify({'success': True, 'message': f'{"入库" if operation == "in_stock" else "出库"}成功'})
        else:
            return jsonify({'success': False, 'error': '操作失败'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/equipment/<int:item_id>/assets', methods=['GET'])
def get_equipment_assets():
    """获取设备的资产编号"""
    try:
        assets = db_manager.get_equipment_asset_codes(item_id)
        result = []
        for asset in assets:
            result.append({
                'id': asset[0],
                'asset_code': asset[1],
                'location': asset[2] if len(asset) > 2 else None,
                'status': asset[3] if len(asset) > 3 else 'in_stock'
            })
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/equipment/<int:item_id>/assets', methods=['POST'])
def add_equipment_asset():
    """添加设备资产"""
    try:
        data = request.json
        asset_code = data.get('asset_code')
        location = data.get('location', '')
        notes = data.get('notes', '')
        
        if not asset_code:
            return jsonify({'success': False, 'error': '资产编号不能为空'}), 400
        
        success = db_manager.add_equipment_asset(item_id, asset_code, location, notes)
        if success:
            return jsonify({'success': True, 'message': '资产添加成功'})
        else:
            return jsonify({'success': False, 'error': '资产添加失败，可能编号已存在'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/equipment/<int:item_id>/assets/<asset_code>', methods=['DELETE'])
def remove_equipment_asset(item_id, asset_code):
    """移除设备资产"""
    try:
        data = request.json or {}
        notes = data.get('notes', '')
        
        success = db_manager.remove_equipment_asset(item_id, asset_code, notes)
        if success:
            return jsonify({'success': True, 'message': '资产移除成功'})
        else:
            return jsonify({'success': False, 'error': '资产移除失败'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/logs', methods=['GET'])
def get_logs():
    """获取操作日志"""
    try:
        item_type = request.args.get('item_type')
        item_id = request.args.get('item_id')
        
        logs = db_manager.get_operation_logs(item_type, item_id)
        result = []
        for log in logs:
            result.append({
                'operation_type': log[0],
                'item_name': log[1],
                'quantity': log[2],
                'asset_code': log[3] if len(log) > 3 else None,
                'operation_date': log[4] if len(log) > 4 else None,
                'notes': log[5] if len(log) > 5 else None
            })
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取统计信息"""
    try:
        consumables = db_manager.get_all_consumables()
        equipment = db_manager.get_all_equipment()
        
        stats = {
            'consumables_count': len(consumables),
            'equipment_count': len(equipment),
            'total_consumable_quantity': sum(item[3] for item in consumables),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return jsonify({'success': True, 'data': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# 静态文件服务
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    # 创建模板和静态文件目录
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    # 开发环境运行
    app.run(debug=True, host='0.0.0.0', port=5000) 