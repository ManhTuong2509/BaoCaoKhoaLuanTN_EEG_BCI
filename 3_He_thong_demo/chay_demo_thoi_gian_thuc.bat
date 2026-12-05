@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Demo THOI GIAN THUC: tin hieu EEG tho -> EEGNet+EA (CPU) -> may chu REST -> ung dung Android
start "May chu REST - cong 8000" python -m uvicorn may_chu:app --host 0.0.0.0 --port 8000
start "IoT mo phong - cong 8001" python -m uvicorn iot_mo_phong:app --host 0.0.0.0 --port 8001
start "Nguon EEG thoi gian thuc - cong 8002" python nguon_eeg.py --doi-tuong 3
timeout /t 6 >nul
start "" http://127.0.0.1:8002/
echo Da mo bang dieu khien tren trinh duyet. Mo ung dung Android tren may ao, roi bam "Luot tiep theo".
pause
