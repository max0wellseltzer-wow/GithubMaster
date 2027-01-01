@echo off
rem Double-click: installs Deck, turns it on for every new Claude session (any folder), puts a Deck icon on your
rem desktop, then opens Deck.
cd /d "%~dp0"
python -m pip install --user -e . || py -m pip install --user -e .
python -m deck install --everywhere || py -m deck install --everywhere
python -m deck shortcut || py -m deck shortcut
start "" pythonw -m deck app
