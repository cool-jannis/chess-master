@echo off
rem Starts the hidden engine server (Stockfish 19); it opens Chess Master as its own app window and quits when the window closes
start "" pythonw "%~dp0server.py"
