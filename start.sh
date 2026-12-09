#!/usr/bin/env bash
set -e

# Khởi động FastAPI Backend nội bộ
uvicorn app.main:app --host 127.0.0.1 --port 8000 &

# Chờ Backend sẵn sàng tối đa 15s
for i in $(seq 1 15); do
    if curl -sf http://127.0.0.1:8000/docs >/dev/null 2>&1; then
        break
    fi
    sleep 1
done

# Khởi động Telegram Bot nếu có TELEGRAM_BOT_TOKEN
if [ -n "$TELEGRAM_BOT_TOKEN" ]; then
    python3 -m app.bot &
fi

# Khởi động Streamlit Frontend nội bộ
streamlit run ui/streamlit_app.py \
    --server.port=8501 \
    --server.address=127.0.0.1 \
    --server.headless=true \
    --server.enableCORS=false \
    --server.enableXsrfProtection=false &

# Khởi động Nginx ở foreground trên cổng 7860
exec nginx -g "daemon off;"
