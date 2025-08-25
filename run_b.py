import subprocess

# Open Brave in a new window with chess.com
subprocess.Popen([
    "open", "-na", "Brave Browser", "--args", "--new-window", "https://www.chess.com/play/online"
])
