# ♟ ChessFlow

**ChessFlow** is a Streamlit-based chess dashboard that combines gesture control, automation, and chess engine analysis into a single seamless workflow.  
It enables hands-free interaction, automates repetitive actions, and provides instant move suggestions powered by **Stockfish**.

---

## ✨ Features

- 🖥️ **Streamlit Dashboard**  
  Clean and intuitive UI inspired by modern chess platforms.

- ✋ **Gesture-Controlled Virtual Mouse**  
  Hand gesture recognition using **OpenCV** and **MediaPipe** for left/right clicks and screenshots.

- 🤖 **Automation with PyAutoGUI**  
  Automates common chess interactions to reduce manual effort.

- ♟️ **Chess Engine Analysis**  
  Uses **python-chess** and **Stockfish** to extract FEN from screenshots, analyze positions, and suggest best moves.

- 🔐 **User Authentication**  
  Secure login and password management implemented using **SQLite3**.
---

## 🚀 Installation & Setup  



# Create and activate a virtual environment (Python 3.11 recommended)
- python3.11 -m venv venv
- source venv/bin/activate   # Mac/Linux
- venv\Scripts\activate      # Windows

# Install dependencies
pip install -r requirements.txt

# Prepare the database
- mkdir -p data
- touch data/users.db
```bash
# Clone the repository
git clone https://github.com/dhruvv1101/ChessFlow.git
cd ChessFlow
