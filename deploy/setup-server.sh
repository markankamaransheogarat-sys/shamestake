#!/usr/bin/env bash
# ==============================================================================
# ShameStake Automated Host Deployment Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "=========================================="
echo " Setting up ShameStake on host system"
echo " Project root: $PROJECT_ROOT"
echo "=========================================="

# 1. Check Python version
if ! command -v python3 &>/dev/null; then
    echo "Error: Python 3 is not installed. Please install python3, python3-venv and python3-pip."
    exit 1
fi

# 2. Setup backend virtual environment
echo "[1/4] Setting up Python virtual environment..."
if [ ! -d "$PROJECT_ROOT/backend/venv" ]; then
    python3 -m venv "$PROJECT_ROOT/backend/venv"
fi

"$PROJECT_ROOT/backend/venv/bin/pip" install --upgrade pip
"$PROJECT_ROOT/backend/venv/bin/pip" install -r "$PROJECT_ROOT/backend/requirements.txt"

# 3. Check for .env file
echo "[2/4] Verifying configuration..."
if [ ! -f "$PROJECT_ROOT/backend/.env" ]; then
    if [ -f "$PROJECT_ROOT/.env" ]; then
        cp "$PROJECT_ROOT/.env" "$PROJECT_ROOT/backend/.env"
        echo "Copied root .env to backend/.env"
    else
        echo "WARNING: backend/.env not found! Copying .env.example..."
        cp "$PROJECT_ROOT/backend/.env.example" "$PROJECT_ROOT/backend/.env"
        echo "Please edit $PROJECT_ROOT/backend/.env with your real tokens!"
    fi
fi

# 4. Generate TON hot wallet if missing
if [ ! -f "$PROJECT_ROOT/backend/ton_wallet_mnemonic.txt" ]; then
    echo "[3/4] Generating TON hot wallet mnemonic..."
    "$PROJECT_ROOT/backend/venv/bin/python" "$PROJECT_ROOT/backend/scripts/generate_wallet.py" || true
fi

# 5. Database migrations
echo "[4/4] Applying database migrations..."
if grep -q "postgresql" "$PROJECT_ROOT/backend/.env"; then
    (cd "$PROJECT_ROOT/backend" && "$PROJECT_ROOT/backend/venv/bin/alembic" upgrade head) || {
        echo "Notice: Alembic migration skipped or DB not reachable yet. Run manually with: alembic upgrade head"
    }
fi

echo "=========================================="
echo " Setup complete!"
echo " To run with systemd:"
echo "   sudo cp $SCRIPT_DIR/systemd/*.service /etc/systemd/system/"
echo "   sudo systemctl daemon-reload"
echo "   sudo systemctl enable --now shamestake-backend shamestake-frontend"
echo ""
echo " To run with Docker Compose:"
echo "   docker compose up -d --build"
echo "=========================================="
