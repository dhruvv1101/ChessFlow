# ♟ ChessFlow

**ChessFlow** is a Streamlit-based chess dashboard that combines gesture control, automation, and engine analysis into one seamless experience.  
Control your chess workflow hands-free, automate repetitive tasks, and get instant move suggestions powered by Stockfish.

---

## ✨ Features
- 🖥️ **Streamlit Dashboard** — Modern, Chess.com-inspired UI for a clean experience.  
- ✋ **Gesture-Controlled Virtual Mouse** — Hand gestures (via OpenCV + MediaPipe) for left/right clicks and screenshots.  
- 🤖 **Automation with PyAutoGUI** — Automates most chess interactions independently.  
- ♟️ **Stockfish + python-chess** — Extracts FEN from screenshots, analyzes positions, and suggests next best moves.  
- 🔑 **User Login System** — Secure authentication and password management with SQLite3.  

---

## 🚀 Installation
python3.11 -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows
## Install dependencies
pip install -r requirements.txt
##Run the application

Launch the Streamlit dashboard:

streamlit run app.py


Start the gesture mouse automation:

python mouse.py
Clone the repository:
```bash
git clone [https://github.com/dhruvv1101/chessflow.git](https://github.com/dhruvv1101/ChessFlow.git)
cd chessflow

