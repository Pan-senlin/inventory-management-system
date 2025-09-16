# 🚄 Railway 部署指南（推荐！更简单）

Railway是一个现代化的部署平台，比Heroku更简单易用，完全免费！

## 🎯 为什么选择Railway？
- ✅ **完全免费**：无需信用卡
- ✅ **零配置**：自动检测Flask应用
- ✅ **GitHub集成**：代码推送自动部署
- ✅ **更快速度**：部署只需2分钟

## 📋 部署步骤

### 第1步：上传代码到GitHub
1. 访问 https://github.com
2. 点击 "New repository"
3. 仓库名称：`inventory-management-system`
4. 设为公开（Public）
5. 点击 "Create repository"

### 第2步：推送代码到GitHub
在当前文件夹运行以下命令：
```bash
git remote add origin https://github.com/你的用户名/inventory-management-system.git
git branch -M main
git push -u origin main
```

### 第3步：部署到Railway
1. 访问 https://railway.app
2. 点击 "Login with GitHub"
3. 授权Railway访问GitHub
4. 点击 "New Project"
5. 选择 "Deploy from GitHub repo"
6. 选择你刚创建的仓库
7. Railway会自动检测Flask应用并部署！

### 第4步：获取应用网址
- 部署完成后，Railway会提供一个网址
- 例如：`https://your-app.up.railway.app`

### 第5步：测试应用
1. **电脑访问**：直接打开网址
2. **手机安装APP**：
   - Chrome浏览器访问网址
   - 地址栏出现"安装"图标
   - 点击安装到主屏幕

## 🔄 更新应用
以后要更新应用，只需：
```bash
git add .
git commit -m "更新描述"
git push
```
Railway会自动重新部署！

## 📱 手机APP安装指南

### Android手机
1. 用Chrome浏览器访问应用网址
2. 地址栏右侧出现"安装"图标
3. 点击"安装"→"添加"
4. 应用出现在主屏幕上！

### iPhone
1. 用Safari浏览器访问应用网址
2. 点击分享按钮（方块+箭头）
3. 选择"添加到主屏幕"
4. 点击"添加"

## 🎉 完成！
现在您有了：
- 🌐 **网页版**：任何设备浏览器都能访问
- 📱 **手机APP**：像原生应用一样使用
- 🔄 **自动同步**：所有设备数据实时同步

## 💡 使用建议
- **办公室**：用网页版管理库存
- **仓库**：用手机APP扫码入库出库
- **领导**：随时随地查看库存报表

---

## 🆘 遇到问题？

### 常见问题解决
1. **部署失败**：检查`web_requirements.txt`文件是否存在
2. **访问404**：确认`web_app.py`文件名正确
3. **数据不显示**：第一次使用需要添加一些测试数据

### 联系支持
- 📧 邮箱：support@inventory.com
- 💬 QQ群：123456789

Railway比Heroku更简单，强烈推荐！🚀 