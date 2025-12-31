@echo off
echo Starting Physical AI and Humanoid Robotics RAG Chatbot...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH. Please install Python 3.8+.
    pause
    exit /b 1
)

REM Check if required packages are installed
echo Checking for required packages...
python -c "import streamlit, openai, chromadb, langchain" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Failed to install required packages.
        pause
        exit /b 1
    )
)

REM Start the Streamlit app
echo Starting the RAG Chatbot application...
streamlit run streamlit_app.py

pause