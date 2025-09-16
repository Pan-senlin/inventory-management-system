@echo off
echo 🚀 现代化库存管理系统 - Heroku部署脚本
echo.

echo 第1步：检查Heroku CLI...
heroku --version
if %errorlevel% neq 0 (
    echo ❌ 错误：请先安装Heroku CLI
    echo 下载地址：https://devcenter.heroku.com/articles/heroku-cli
    pause
    exit /b 1
)

echo.
echo 第2步：登录Heroku...
heroku login

echo.
echo 第3步：创建Heroku应用...
set /p app_name="请输入应用名称（英文，如：my-inventory-app）: "
heroku create %app_name%

echo.
echo 第4步：设置环境变量...
heroku config:set FLASK_ENV=production
heroku config:set FLASK_APP=web_app.py

echo.
echo 第5步：部署应用...
git push heroku master

echo.
echo 第6步：打开应用...
heroku open

echo.
echo 🎉 部署完成！您的应用已经上线！
echo 📱 在手机浏览器中访问应用网址，然后"添加到主屏幕"即可获得APP体验！
pause 