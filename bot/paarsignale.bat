@echo off
chcp 65001 >nul
cd /d "%~dp0"
title BENGX Paar-Bot (Gold gegen Silber)

echo.
echo   BENGX - Paar-Bot: Gold gegen Silber
echo   ===================================
echo   Schickt dir die Signale nach Telegram, sobald sie kommen.
echo   MetaTrader 5 muss offen und angemeldet sein.
echo   Dieses Fenster offen lassen. Zum Beenden: Strg+C oder Fenster schliessen.
echo.

if not exist ".env" (
  echo   Noch nicht eingerichtet.
  echo   Bitte zuerst einrichten.bat doppelklicken.
  echo.
  pause
  exit /b 1
)

py -3 --version >nul 2>nul && goto :mitpy
python --version >nul 2>nul && goto :mitpython
echo   Python fehlt. Bitte zuerst einrichten.bat doppelklicken.
goto :ende

:mitpy
py -3 -m bengx_bot paar
goto :ende

:mitpython
python -m bengx_bot paar
goto :ende

:ende
echo.
echo   Der Paar-Bot ist beendet.
pause
