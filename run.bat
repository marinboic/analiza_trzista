@echo off
echo STARTING ANALYSIS

IF EXIST .venv/Scripts/activate (
    CALL ".venv/Scripts/activate"
) ELSE (
    python -m venv .venv
    CALL ".venv/Scripts/activate"
    pip install -r requirements.txt
)

python main.py 
pause
