@echo off
REM Cədvəl üzrə Power BI proyektinin chatbot-unu işə salır
echo ======================================================
echo 🤖 Chatbot İşə Salınır (Power BI Düymə Metodu üçün)
echo ======================================================

set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

echo [1/3] Python mühiti yoxlanılır...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python tapılmadı! Zəhmət olmasa Python-u quraşdırın.
    pause
    exit /b
)

echo [2/3] Kitabxanalar yoxlanılır...
python -m pip install streamlit pandas plotly -q

echo [3/3] Streamlit serveri işə düşür və Brauzer açılır...
echo ------------------------------------------------------
echo Diqqət: Brauzer avtomatik açılacaq. 
echo Brauzer açıldıqdan sonra bu qara pəncərəni bağlamayın!
echo ------------------------------------------------------

REM Headless modunu söndürürük ki, avtomatik brauzer açsın
start "" http://127.0.0.1:8501
python -m streamlit run "05_AI_Chatbot.py" --server.port 8501 --server.address 127.0.0.1

if %errorlevel% neq 0 (
    echo.
    echo [XƏTA] Chatbot dayandı!
)

pause
