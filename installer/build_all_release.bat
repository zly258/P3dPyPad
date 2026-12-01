@echo off
chcp 65001 >nul
title P3dPyPad 全量一键打包（插件 + 工作台 + 脚本 + Skills + 化工元件库等级库）
set SCRIPT_DIR=%~dp0
pwsh -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%Publish-AllRelease.ps1" %*
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 一键打包失败，退出码: %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)
echo [完成] 全部发布包已输出到 installer\output\
