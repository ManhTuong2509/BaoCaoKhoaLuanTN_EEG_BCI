@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Mở hai máy chủ trong hai cửa sổ riêng (0.0.0.0 để máy ảo Android / điện thoại cùng Wi-Fi truy cập được)
start "May chu REST - cong 8000" python -m uvicorn may_chu:app --host 0.0.0.0 --port 8000
start "IoT mo phong - cong 8001" python -m uvicorn iot_mo_phong:app --host 0.0.0.0 --port 8001
timeout /t 3 >nul
echo Mo trinh duyet: http://127.0.0.1:8000/  hoac mo ung dung Android, roi nhan phim bat ky de bat dau phat lai...
pause >nul
python phat_lai.py --doi-tuong 3 --chu-ky 3 --so-luot 40
pause
