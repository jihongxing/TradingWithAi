# =============================================================================
# 开发环境启动脚本 / Development Environment Startup Script
# =============================================================================
# 使用方法 / Usage: .\scripts\start_dev.ps1
# =============================================================================

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "🚀 启动 AI 量化投资平台开发环境..." -ForegroundColor Cyan

# 设置环境变量 / Set environment variables
$env:PYTHONPATH = $ProjectRoot
$env:API_BASE_URL = "http://127.0.0.1:8080"

# 检查 Docker 服务 / Check Docker services
Write-Host "📦 检查 Docker 服务..." -ForegroundColor Yellow
docker ps --filter "name=quant" --format "table {{.Names}}\t{{.Status}}"

# 启动 FastAPI 后端 / Start FastAPI backend
Write-Host "`n🔧 启动 FastAPI 后端 (端口 8080)..." -ForegroundColor Yellow
Start-Process -FilePath "$ProjectRoot\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "src.main:app", "--host", "127.0.0.1", "--port", "8080" `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Minimized

Start-Sleep -Seconds 3

# 启动 Streamlit 前端 / Start Streamlit frontend
Write-Host "🎨 启动 Streamlit 前端 (端口 8501)..." -ForegroundColor Yellow
Start-Process -FilePath "$ProjectRoot\.venv\Scripts\streamlit.exe" `
    -ArgumentList "run", "src/ui/streamlit/app.py", "--server.port", "8501", "--server.headless", "true" `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Minimized

Start-Sleep -Seconds 3

Write-Host "`n✅ 开发环境已启动!" -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "📊 Streamlit 前端: http://localhost:8501" -ForegroundColor White
Write-Host "🔌 FastAPI 后端:   http://127.0.0.1:8080" -ForegroundColor White
Write-Host "📚 API 文档:       http://127.0.0.1:8080/docs" -ForegroundColor White
Write-Host "🧪 MLflow:         http://localhost:5000" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray

# 打开浏览器 / Open browser
Start-Process "http://localhost:8501"
