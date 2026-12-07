@echo off
start "" "C:\Program Files\Microsoft SQL Server Management Studio 22\Release\Common7\IDE\SSMS.exe" -S localhost -d JukOFF -C -nosplash "%~dp0database\ssms_open.sql"
