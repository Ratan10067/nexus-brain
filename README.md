# 🧠 NexusBrain — Hybrid Edge-Cloud Autonomous Personal Agent

> **NexusBrain** is a production-grade personal Chief-of-Staff and Autonomous Intelligence Agent built on a **2-Tier Hybrid Compute Architecture**: combining an ultra-low latency local SLM (**Ollama 2–4B**) for <50ms private ingestion/intent classification with a frontier reasoning cloud model (**Gemini 2.0**) for multi-step planning, semantic memory recall, and tool execution.

---

## 🌟 Key Architecture & Capabilities

1. **⚡ Fast Local SLM Ingestion (<50ms, $0 API Cost)**:
   - Routes incoming thoughts, tasks, and commands into `NOTE`, `TASK`, `IDEA`, `BOOKMARK`, or `ACTION`.
   - Heuristic fallback ensures 100% uptime even when offline.

2. **🧠 Qdrant Semantic Vector Memory**:
   - Indexes all personal notes and ideas using `sentence-transformers/all-MiniLM-L6-v2` dense embeddings.
   - Sub-second semantic search and context injection during agent conversations.

3. **🤖 LangGraph State Machine & Tool Execution**:
   - **Calendar Tool**: Schedules appointments and meetings (`schedule_calendar_event`).
   - **Email Tool**: Formulates professional emails (`draft_email`).
   - **Task Tool**: Dynamic priority scheduling (`create_or_update_task`).
   - **🛡️ Human-in-the-Loop Safety**: Generates confirmation cards before executing external side effects.

4. **☀️ Daily Morning Executive Briefing**:
   - Aggregates upcoming calendar events, urgent tasks, and recent ideas into a publication-ready Morning Executive Briefing.

5. **💻 Next.js Command Center**:
   - Glassmorphic dark dashboard with Omni-Capture Bar, Task Matrix, Semantic Memory Explorer, and Copilot Chat.

---

## 🚀 Quick Start Guide

### 1. Start Backend (FastAPI + Async SQLite + Qdrant)
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
> 🌐 Backend API docs: **http://localhost:8000/docs**

### 2. Start Frontend (Next.js 15)
```bash
cd frontend
npm install
npm run dev
```
> 🌐 Web Dashboard: **http://localhost:3001**

---

## 📊 Tech Stack

- **Backend**: FastAPI, SQLAlchemy (Async), aiosqlite, Pydantic Settings
- **Agent Orchestration**: LangGraph, LangChain Core, Google Generative AI (Gemini 2.0)
- **Local SLM Layer**: Ollama (Qwen2.5 / Gemma 2–4B)
- **Vector DB & Embeddings**: Qdrant, Sentence-Transformers (`all-MiniLM-L6-v2`), PyTorch
- **Frontend**: Next.js 15, React 19, TypeScript, Vanilla CSS Glassmorphism
