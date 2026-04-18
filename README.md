<img width="1899" height="968" alt="Screenshot 2026-04-17 133048" src="https://github.com/user-attachments/assets/39b3967b-1886-4e0c-9c2f-23c70204c743" />
<img width="1872" height="946" alt="Screenshot 2026-04-18 180717" src="https://github.com/user-attachments/assets/4c494aa5-043a-4ee6-9b2b-c6592b587e25" />
<img width="1883" height="916" alt="Screenshot 2026-04-18 180732" src="https://github.com/user-attachments/assets/6dc9c022-24da-4ad9-8f28-a9cec66c286b" />
# AuraDocs: Document Intelligence Platform

AuraDocs is a production-grade, full-stack Document Intelligence Platform built specifically for querying, indexing, and comparing books. Using a Retrieval-Augmented Generation (RAG) architecture, it offers deep semantic insights into text. 

## Features
- **Semantic Book Search:** Natural language search leveraging hybrid vectors (ChromaDB + BM25).
- **Intelligent Chat Interface:** Ask questions about specific books, generate accurate answers with source citations.
- **Explain Like I'm 10:** Simplified abstract explanations tailored for clarity.
- **Side-by-Side Contextual Comparison:** Ask the AI to compare themes of one book against another.
- **Clean Architecture Backend:** Django backend structured by robust service layers and decoupled logic.
- **Modern Next.js Frontend:** A highly aesthetic, responsive React UI styled with Tailwind CSS dark mode and Lucide React icons.

## Architecture 
- **Backend**: Django REST Framework + Celery (Tasks) + Redis (Caching/Broker) + MySQL (Metadata)
- **AI Core**: LangChain, sentence-transformers, ChromaDB vector store
- **Frontend**: Next.js 14 App Router, Axios, Tailwind CSS
- **LLM**: Agnostic logic seamlessly wraps OpenAI API or Local LM Studio bindings.

## Setup Instructions

### Backend Setup
1. Open PowerShell / Terminal in `backend/`
2. Create and activate a Virtual Environment:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate  # Windows
   ```
3. Install Dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. ## 🔐 Environment Variables

This project requires an API key to generate AI responses.

### Step 1: Create a `.env` file inside the `backend/` folder

### Step 2: Add your API key

OPENROUTER_API_KEY=your_api_key_here

### Step 3: Where to get the key?

You can get a free API key from:
https://openrouter.ai/

### ⚠️ Important Notes
- Do NOT commit your `.env` file to GitHub
- The `.env.example` file is provided as a reference
- The application will NOT work without adding your own API key
5. Run Migrations:
   ```bash
   python manage.py migrate
   ```
6. Start Server:
   ```bash
   python manage.py runserver 8000
   ```

*(Note: Ensure Redis is running if you wish to run Celery locally via `celery -A core worker -l info`)*

### Frontend Setup
1. Open up a second terminal in `frontend/`
2. Install Packages:
   ```bash
   npm install
   ```
3. Start Development Server:
   ```bash
   npm run dev
   ```
4. Navigate to `http://localhost:3000`

### Sample Queries
- "What is the primary motivation of the main character?"
- "Explain Like I'm 10 how the magical system works in this world."
- "Compare the governance models presented in this book vs 1984."

> 
