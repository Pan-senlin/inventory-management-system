// 现代化库存管理系统 - 前端逻辑

class InventoryApp {
    constructor() {
        this.currentTab = 'consumables';
        this.selectedItems = new Set();
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadData();
        this.updateStats();
        this.checkPWAInstallation();
    }

    setupEventListeners() {
        // 标签页切换
        document.querySelectorAll('[data-tab]').forEach(tab => {
            tab.addEventListener('click', (e) => {
                e.preventDefault();
                this.switchTab(e.target.dataset.tab);
            });
        });

        // 工具栏按钮
        document.getElementById('add-btn').addEventListener('click', () => this.showAddModal());
        document.getElementById('batch-add-btn').addEventListener('click', () => this.showBatchAddModal());
        document.getElementById('in-stock-btn').addEventListener('click', () => this.showStockModal('in_stock'));
        document.getElementById('out-stock-btn').addEventListener('click', () => this.showStockModal('out_stock'));
        document.getElementById('delete-btn').addEventListener('click', () => this.deleteSelectedItems());
        document.getElementById('export-btn').addEventListener('click', () => this.exportData());
        document.getElementById('import-btn').addEventListener('click', () => this.importData());

        // 模态框按钮
        document.getElementById('add-confirm').addEventListener('click', () => this.confirmAdd());
        document.getElementById('stock-confirm').addEventListener('click', () => this.confirmStock());

        // 全选复选框
        document.getElementById('consumables-select-all').addEventListener('change', (e) => {
            this.toggleSelectAll('consumables', e.target.checked);
        });
        document.getElementById('equipment-select-all').addEventListener('change', (e) => {
            this.toggleSelectAll('equipment', e.target.checked);
        });
    }

    switchTab(tabName) {
        // 更新导航栏
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

        // 更新标签页内容
        document.querySelectorAll('.tab-pane').forEach(pane => {
            pane.classList.remove('show', 'active');
        });
        document.getElementById(`${tabName}-tab`).classList.add('show', 'active');

        this.currentTab = tabName;
        this.selectedItems.clear();

        if (tabName === 'logs') {
            this.loadLogs();
        }
    }

    async loadData() {
        try {
            await Promise.all([
                this.loadConsumables(),
                this.loadEquipment()
            ]);
        } catch (error) {
            this.showToast('数据加载失败: ' + error.message, 'error');
        }
    }

    async loadConsumables() {
        const response = await fetch('/api/consumables');
        const result = await response.json();
        
        if (result.success) {
            this.renderConsumables(result.data);
        } else {
            throw new Error(result.error);
        }
    }

    async loadEquipment() {
        const response = await fetch('/api/equipment');
        const result = await response.json();
        
        if (result.success) {
            this.renderEquipment(result.data);
        } else {
            throw new Error(result.error);
        }
    }

    async loadLogs() {
        const response = await fetch('/api/logs');
        const result = await response.json();
        
        if (result.success) {
            this.renderLogs(result.data);
        } else {
            this.showToast('日志加载失败: ' + result.error, 'error');
        }
    }

    renderConsumables(data) {
        const tbody = document.querySelector('#consumables-table tbody');
        tbody.innerHTML = '';

        data.forEach(item => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><input type="checkbox" value="${item.id}" class="item-checkbox"></td>
                <td>${item.name}</td>
                <td>${item.specification || ''}</td>
                <td><span class="badge bg-primary">${item.quantity}</span></td>
                <td>${item.location || ''}</td>
                <td>
                    <button class="btn btn-sm btn-outline-primary me-1" onclick="app.showStockModal('in_stock', ${item.id})">
                        <i class="fas fa-arrow-down"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-warning me-1" onclick="app.showStockModal('out_stock', ${item.id})">
                        <i class="fas fa-arrow-up"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="app.deleteItem('consumables', ${item.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(row);
        });

        this.setupCheckboxListeners('consumables');
    }

    renderEquipment(data) {
        const tbody = document.querySelector('#equipment-table tbody');
        tbody.innerHTML = '';

        data.forEach(item => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><input type="checkbox" value="${item.id}" class="item-checkbox"></td>
                <td>${item.name}</td>
                <td>${item.specification || ''}</td>
                <td><span class="badge bg-info">${item.quantity}</span></td>
                <td>
                    <button class="btn btn-sm btn-outline-primary me-1" onclick="app.showStockModal('in_stock', ${item.id})">
                        <i class="fas fa-arrow-down"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-warning me-1" onclick="app.showStockModal('out_stock', ${item.id})">
                        <i class="fas fa-arrow-up"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-info me-1" onclick="app.showAssets(${item.id})">
                        <i class="fas fa-list"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="app.deleteItem('equipment', ${item.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(row);
        });

        this.setupCheckboxListeners('equipment');
    }

    renderLogs(data) {
        const tbody = document.querySelector('#logs-table tbody');
        tbody.innerHTML = '';

        data.forEach(log => {
            const row = document.createElement('tr');
            const operationType = log.operation_type === 'in_stock' ? '入库' : '出库';
            const operationClass = log.operation_type === 'in_stock' ? 'success' : 'warning';
            
            row.innerHTML = `
                <td><span class="badge bg-${operationClass}">${operationType}</span></td>
                <td>${log.item_name}</td>
                <td>${log.quantity || ''}</td>
                <td>${log.asset_code || ''}</td>
                <td>${log.operation_date || ''}</td>
                <td>${log.notes || ''}</td>
            `;
            tbody.appendChild(row);
        });
    }

    setupCheckboxListeners(tableType) {
        const checkboxes = document.querySelectorAll(`#${tableType}-table .item-checkbox`);
        checkboxes.forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                if (e.target.checked) {
                    this.selectedItems.add(e.target.value);
                } else {
                    this.selectedItems.delete(e.target.value);
                }
            });
        });
    }

    toggleSelectAll(tableType, checked) {
        const checkboxes = document.querySelectorAll(`#${tableType}-table .item-checkbox`);
        checkboxes.forEach(checkbox => {
            checkbox.checked = checked;
            if (checked) {
                this.selectedItems.add(checkbox.value);
            } else {
                this.selectedItems.delete(checkbox.value);
            }
        });
    }

    showAddModal() {
        const modal = new bootstrap.Modal(document.getElementById('add-modal'));
        const form = document.getElementById('add-form');
        const quantityGroup = document.getElementById('quantity-group');
        
        // 重置表单
        form.reset();
        
        // 根据当前标签页调整表单
        if (this.currentTab === 'equipment') {
            quantityGroup.style.display = 'none';
        } else {
            quantityGroup.style.display = 'block';
        }
        
        modal.show();
    }

    showStockModal(operation, itemId = null) {
        if (!itemId && this.selectedItems.size === 0) {
            this.showToast('请选择要操作的物品', 'warning');
            return;
        }

        const modal = new bootstrap.Modal(document.getElementById('stock-modal'));
        const title = document.getElementById('stock-modal-title');
        const form = document.getElementById('stock-form');
        const quantityGroup = document.getElementById('stock-quantity-group');
        const assetCodeGroup = document.getElementById('asset-code-group');

        // 设置标题
        const operationText = operation === 'in_stock' ? '入库' : '出库';
        const typeText = this.currentTab === 'consumables' ? '杂物耗材' : '设备';
        title.textContent = `${typeText}${operationText}`;

        // 重置表单
        form.reset();

        // 根据物品类型调整表单
        if (this.currentTab === 'equipment') {
            quantityGroup.style.display = 'none';
            assetCodeGroup.style.display = 'block';
        } else {
            quantityGroup.style.display = 'block';
            assetCodeGroup.style.display = 'none';
        }

        // 存储操作信息
        modal._operation = operation;
        modal._itemId = itemId;

        modal.show();
    }

    async confirmAdd() {
        const form = document.getElementById('add-form');
        const formData = new FormData(form);
        
        const data = {
            name: document.getElementById('add-name').value,
            specification: document.getElementById('add-specification').value,
            location: document.getElementById('add-location').value
        };

        if (this.currentTab === 'consumables') {
            data.quantity = parseInt(document.getElementById('add-quantity').value) || 0;
        }

        if (!data.name.trim()) {
            this.showToast('请输入物品名称', 'warning');
            return;
        }

        try {
            const endpoint = this.currentTab === 'consumables' ? '/api/consumables' : '/api/equipment';
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();
            
            if (result.success) {
                this.showToast(result.message, 'success');
                bootstrap.Modal.getInstance(document.getElementById('add-modal')).hide();
                this.loadData();
                this.updateStats();
            } else {
                this.showToast(result.error, 'error');
            }
        } catch (error) {
            this.showToast('操作失败: ' + error.message, 'error');
        }
    }

    async confirmStock() {
        const modal = bootstrap.Modal.getInstance(document.getElementById('stock-modal'));
        const operation = modal._operation;
        const itemId = modal._itemId;

        const data = {
            operation: operation,
            notes: document.getElementById('stock-notes').value
        };

        if (this.currentTab === 'consumables') {
            data.quantity = parseInt(document.getElementById('stock-quantity').value) || 1;
        } else {
            data.asset_code = document.getElementById('asset-code').value;
        }

        try {
            let endpoint, method;
            
            if (this.currentTab === 'consumables') {
                endpoint = `/api/consumables/${itemId}/stock`;
                method = 'POST';
            } else {
                if (operation === 'in_stock') {
                    endpoint = `/api/equipment/${itemId}/assets`;
                    method = 'POST';
                    data.location = data.notes; // 临时处理
                } else {
                    endpoint = `/api/equipment/${itemId}/assets/${data.asset_code}`;
                    method = 'DELETE';
                }
            }

            const response = await fetch(endpoint, {
                method: method,
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();
            
            if (result.success) {
                this.showToast(result.message, 'success');
                modal.hide();
                this.loadData();
                this.updateStats();
            } else {
                this.showToast(result.error, 'error');
            }
        } catch (error) {
            this.showToast('操作失败: ' + error.message, 'error');
        }
    }

    async updateStats() {
        try {
            const response = await fetch('/api/stats');
            const result = await response.json();
            
            if (result.success) {
                const stats = result.data;
                document.getElementById('stats-info').innerHTML = `
                    <i class="fas fa-box me-1"></i>${stats.consumables_count} 
                    <i class="fas fa-tools ms-2 me-1"></i>${stats.equipment_count}
                `;
            }
        } catch (error) {
            console.error('统计信息更新失败:', error);
        }
    }

    showToast(message, type = 'info') {
        const toast = document.getElementById('toast');
        const toastBody = document.getElementById('toast-body');
        
        toastBody.textContent = message;
        
        // 设置样式
        toast.className = 'toast';
        if (type === 'success') {
            toast.classList.add('text-bg-success');
        } else if (type === 'error') {
            toast.classList.add('text-bg-danger');
        } else if (type === 'warning') {
            toast.classList.add('text-bg-warning');
        } else {
            toast.classList.add('text-bg-info');
        }
        
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
    }

    exportData() {
        const dataStr = JSON.stringify({
            consumables: this.consumablesData,
            equipment: this.equipmentData
        }, null, 2);
        
        const dataBlob = new Blob([dataStr], {type: 'application/json'});
        const url = URL.createObjectURL(dataBlob);
        
        const link = document.createElement('a');
        link.href = url;
        link.download = `inventory_${new Date().toISOString().split('T')[0]}.json`;
        link.click();
        
        URL.revokeObjectURL(url);
        this.showToast('数据导出成功', 'success');
    }

    importData() {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json,.csv';
        
        input.onchange = (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    try {
                        const data = JSON.parse(e.target.result);
                        // 处理导入逻辑
                        this.showToast('数据导入成功', 'success');
                        this.loadData();
                    } catch (error) {
                        this.showToast('文件格式错误', 'error');
                    }
                };
                reader.readAsText(file);
            }
        };
        
        input.click();
    }

    checkPWAInstallation() {
        let deferredPrompt;
        
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            deferredPrompt = e;
            this.showInstallPrompt(deferredPrompt);
        });
    }

    showInstallPrompt(deferredPrompt) {
        const installPrompt = document.createElement('div');
        installPrompt.className = 'install-prompt show';
        installPrompt.innerHTML = `
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <strong>安装应用</strong>
                    <p class="mb-0 small">将库存管理系统添加到主屏幕，享受原生应用体验</p>
                </div>
                <div>
                    <button class="btn btn-primary btn-sm me-2" id="install-btn">安装</button>
                    <button class="btn btn-outline-secondary btn-sm" id="dismiss-btn">稍后</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(installPrompt);
        
        document.getElementById('install-btn').addEventListener('click', () => {
            deferredPrompt.prompt();
            deferredPrompt.userChoice.then((choiceResult) => {
                if (choiceResult.outcome === 'accepted') {
                    this.showToast('应用安装成功！', 'success');
                }
                installPrompt.remove();
            });
        });
        
        document.getElementById('dismiss-btn').addEventListener('click', () => {
            installPrompt.remove();
        });
        
        // 10秒后自动隐藏
        setTimeout(() => {
            if (installPrompt.parentNode) {
                installPrompt.remove();
            }
        }, 10000);
    }
}

// 初始化应用
const app = new InventoryApp();

// Service Worker 注册 (PWA支持)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/js/sw.js')
            .then((registration) => {
                console.log('SW registered: ', registration);
            })
            .catch((registrationError) => {
                console.log('SW registration failed: ', registrationError);
            });
    });
} 