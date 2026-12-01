@echo off
chcp 65001 >nul
title 高德个人 Key 定位后端 一键生成与安装

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 电脑未安装 Python 3，无法运行一键向导。
    echo 请安装 Python 3（安装时勾选 Add Python to PATH），
    echo 或者直接参考 README 中的“方式一：只有手机”用 MT/NP 管理器完成，3 分钟搞定。
    pause
    exit /b 1
)

python -B "%~dp0make_my_amap_apk.py" --wizard
echo.
pause
