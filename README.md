# 🎯 ShameStake (СтыдСтейк)

<p align="center">
  <img src="https://raw.githubusercontent.com/markankamaransheogarat-sys/shamestake/main/frontend/dist/assets/favicon.svg" alt="ShameStake Logo" width="120" height="120" onerror="this.src='https://cdn-icons-png.flaticon.com/512/8282/8282710.png'" />
</p>

<p align="center">
  <strong>AI-Powered Commitment Contracts & Anti-Procrastination Platform with TON Staking and Public Shame Channels.</strong><br>
  <em>Put your money and reputation on the line. Beat procrastination through loss aversion, AI verification, and public accountability.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Aiogram-3.17-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white" alt="Aiogram 3" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/TON_Blockchain-v4r2-0098EA?style=for-the-badge&logo=ton&logoColor=white" alt="TON" />
  <img src="https://img.shields.io/badge/OpenAI-GPT--4o--Mini_Vision-412991?style=for-the-badge&logo=openai&logoColor=white" alt="GPT-4o Vision" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Docker_Compose-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
</p>

---

## ⚡ The Concept: Why ShameStake Works

Most goal-tracking apps fail because there are **zero consequences for failure**. Missing a streak on a habit tracker costs nothing.

**ShameStake leverages two fundamental human cognitive biases to guarantee execution:**
1. **Loss Aversion (Prospect Theory)**: Pain of losing $50 is psychologically twice as intense as the joy of gaining $50.
2. **Social Reputation / Public Shame**: Humans are hardwired to protect social standing in their community.

### 🎮 The Game Loop
```mermaid
flowchart TD
    A[🎯 User Sets Goal & Deadline] --> B[💰 Stake Telegram Stars / TON]
    B --> C[⏳ Active Commitment with APScheduler]
    C -->|Before Deadline| D[📸 User Sends Photo Proof to Bot]
    D --> E[👁️ GPT-4o-Mini Vision Verification]
    E -->|Proof Approved| F[🎉 100% Instant Refund & Win!]
    E -->|Proof Rejected| C
    C -->|Deadline Expired| G[💥 FORFEITURE & FAILURE]
    G --> H[💸 TON Stake Distributed: Charity / Rival]
    G --> I[🎨 AI Generates Satirical Shame Meme]
    I --> J[📢 Broadcast to Public Telegram Shame Channel]
```

---

## 🌟 Key Features

### 1. 📱 Telegram Mini App (TMA) Interface
- Built with React, Vite, and TailwindCSS, integrating seamlessly into Telegram desktop and mobile clients.
- Direct checkout via **Telegram Stars Invoices** (`Telegram.WebApp.openInvoice`).
- Native Haptic feedback, dynamic dark/light theme alignment, and real-time deadline counters.
- Fully localized in **Russian & English** (`ru`/`en`).

### 2. 👁️ Fail-Closed AI Vision Verification (`app/services/vision.py`)
- Powered by `gpt-4o-mini` (or `gpt-4o`) with OpenAI Structured JSON Schema.
- Evaluates real-world evidence against explicit user instructions (e.g. treadmill odometer, open IDE with git commit, closed book chapter).
- **Fail-Closed Architecture**: Any parsing failure, network timeout, or ambiguous image defaults to rejection, preventing fraudulent refunds.

### 3. 💎 TON Blockchain Hot Wallet & Payout Routing (`app/services/ton_wallet.py`)
- Native interaction with The Open Network via `tonsdk` v4r2 and `toncenter` API.
- Automated payout distribution when deadlines expire:
  - **Platform Share**: Configurable fee percentage retained by protocol.
  - **Charity Fund**: Automated transfer to verified charitable foundation wallets.
  - **Rival / Anti-Charity**: Deposit automatically sent to the user's declared nemesis or rival TON address for peak emotional motivation.

### 4. 📢 AI-Generated Public Wall of Shame (`app/services/image_gen.py`)
- When a deadline is missed, the system generates a satirical, dramatic meme poster illustrating the user's failure using OpenAI Image generation.
- The post is published directly to a public Telegram channel (`@your_shame_channel`) tagging the procrastinator's `@handle`.

### 5. ⏱️ Microsecond-Accurate Async Deadline Engine (`app/services/scheduler.py`)
- Powered by **APScheduler** integrated into the FastAPI event loop.
- Automatically handles bot restarts and graceful shutdowns without dropping active timers.

---

## 🏛️ System Architecture

```mermaid
graph TD
    subgraph Client ["Client Layer"]
        TG[Telegram Mobile / Desktop]
        TMA[Telegram Mini App (React + Vite)]
    end

    subgraph Gateway ["Reverse Proxy & Static"]
        Nginx[Nginx Web Server]
    end

    subgraph Backend ["FastAPI Application"]
        API[FastAPI REST Endpoints]
        Bot[Aiogram 3.x Telegram Bot]
        Sched[APScheduler Engine]
    end

    subgraph Services ["External & AI Integrations"]
        Vision[OpenAI GPT-4o-mini Vision]
        ImageGen[OpenAI Image / DALL-E]
        TON[TON Blockchain (Toncenter RPC)]
        TelegramAPI[Telegram Bot API / Stars]
    end

    subgraph Storage ["Persistence"]
        Postgres[(PostgreSQL 16 DB)]
    end

    TG <-->|Web App & Messages| Bot
    TG <--> TMA
    TMA -->|Static Bundle & API Proxy| Nginx
    Nginx --> API
    API <--> Postgres
    Bot <--> Postgres
    Bot --> TelegramAPI
    Sched --> Postgres
    Sched -->|Deadline Expiry| ImageGen
    Sched -->|Broadcast Shame| TelegramAPI
    Sched -->|Forfeit Transfer| TON
    Bot -->|Validate Proof| Vision
```

---

## 🛠️ Tech Stack & Dependencies

| Layer | Technologies | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | **Python 3.12**, **FastAPI**, **Uvicorn** | High-throughput asynchronous REST API |
| **Telegram Bot** | **Aiogram 3.17**, **AIOHTTP** | Modern Telegram Bot API 8.x framework with webhook/polling |
| **Frontend** | **React 18**, **TailwindCSS**, **Vite** | Lightweight, high-performance Telegram Mini App |
| **Database & ORM** | **PostgreSQL 16**, **SQLAlchemy 2.0 (Async)**, **Alembic** | Relational persistence with full migration history |
| **AI Vision & Gen** | **OpenAI Python SDK**, **GPT-4o-mini**, **ProxyAPI** | Multimodal proof verification & dynamic meme generation |
| **Web3 / Blockchain**| **tonsdk**, **HTTPX**, **Toncenter RPC** | TON v4r2 wallet management & payload encoding |
| **Task Scheduling** | **APScheduler 3.10** | Persistent asynchronous deadline timers |
| **DevOps / Infra** | **Docker**, **Docker Compose**, **systemd** | Containerized or native zero-downtime deployment |

---

## 🚀 Quick Start Guide

### Option 1: Docker Compose (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/markankamaransheogarat-sys/shamestake.git
   cd shamestake
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your BOT_TOKEN and OPENAI_API_KEY
   nano .env
   ```

3. **Generate a TON hot wallet:**
   ```bash
   python3 -m venv venv
   ./venv/bin/pip install tonsdk
   ./venv/bin/python backend/scripts/generate_wallet.py
   ```

4. **Launch the stack:**
   ```bash
   docker compose up -d --build
   ```

The Mini App is accessible at `http://localhost:8002`, and the API at `http://localhost:8003`.

---

### Option 2: Native Host Deployment (Ubuntu/Debian)

Run the automated server setup script:
```bash
chmod +x deploy/setup-server.sh
./deploy/setup-server.sh
```

To manage services via **systemd**:
```bash
sudo cp deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now shamestake-backend shamestake-frontend
```

---

## 📡 API Reference

### Health Check
- `GET /health` -> Returns `{"status": "ok"}`

### Commitments Router (`app/routers/commitments.py`)
- `POST /commitments/create`
  - Creates a new commitment and issues a Telegram Stars invoice link.
  - **Body (`CommitmentCreateRequest`)**:
    ```json
    {
      "title": "Run 5 kilometers before 8:00 AM",
      "verification_instruction": "Photo of running app screen showing 5km and today's date",
      "deposit_stars": 250,
      "deadline_at": "2026-10-18T05:00:00Z",
      "payout_destination_type": "CHARITY",
      "payout_destination_label": "Red Cross",
      "payout_destination_address": "EQ..."
    }
    ```
- `GET /commitments/mine`
  - Fetches the active user's commitment history with live verification states.

---

## 🔒 Security & Privacy

1. **Telegram WebApp Authentication**:
   - Every client request is authenticated via `security.py` validating the HMAC-SHA256 signature of `Telegram.WebApp.initData` using the bot token.
2. **Private Key Protection**:
   - TON wallet 24-word mnemonics are stored exclusively in `ton_wallet_mnemonic.txt` with restricted `0600` permissions and strictly excluded from Git tracking.
3. **Non-Root Execution**:
   - Docker containers run under unprivileged service users to prevent privilege escalation.

---

## 📄 License

Distributed under the **Apache-2.0 License**. See [LICENSE](LICENSE) for more details.

---

<p align="center">
  Crafted with passion for extreme productivity and decentralized accountability.
</p>
