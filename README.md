# Voice Interviewer & Auto Scorecard AI 🎙️

An AI-powered interview application that conducts voice-based interviews, scores responses in real-time, and generates professional PDF reports.

## 🚀 Features

-   **Voice-First Interface**: Talk naturally to the AI interviewer.
-   **Multi-Round Logic**: Supports Screening, Technical, and Problem Solving rounds.
-   **Resume Analysis**: Upload a PDF resume to get tailored questions.
-   **Auto-Scoring**: Real-time evaluation of Clarity, Technical Accuracy, and Confidence.
-   **Professional Reports**: Generates detailed PDF scorecards with strengths/weaknesses.

## 🛠️ Tech Stack

-   **Backend**: Python, FastAPI, SQLite
-   **Frontend**: Vanilla JS, HTML5, CSS3
-   **AI Engine**: Groq API (Llama 3 70B)
-   **Speech**: Web Speech API
-   **PDF Parsing**: `pypdf`

## 📦 Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/YOUR_USERNAME/REPO_NAME.git
    cd REPO_NAME
    ```

2.  Create a virtual environment:
    ```bash
    python -m venv venv
    venv\Scripts\activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Set up environment variables:
    -   Create a `.env` file.
    -   Add your API key: `GROQ_API_KEY=your_key_here`

5.  Run the server:
    ```bash
    python main.py
    ```

6.  Open browser at `http://localhost:8002`

## 📜 License
MIT
