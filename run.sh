#!/usr/bin/env bash
# روشتي - تشغيل سريع على لينكس/ماك.
#
# اللي بيعمله بالترتيب:
#   1. يتأكد إن Python 3.10+ موجود
#   2. يعمل .venv لو مش موجود
#   3. ينزّل requirements.txt
#   4. ينسخ .env.example لـ .env لو .env مش موجود
#   5. يشغّل السيرفر ويفتح المتصفح على العنوان
#
# الاستخدام:
#   ./run.sh                 # بورت 8000
#   PORT=8080 ./run.sh       # بورت تاني
#   PYTHON=python3.12 ./run.sh
#
# السيرفر بيفضل شغال لحد ما تدوس Ctrl+C.

set -euo pipefail

cd "$(dirname "$0")"

PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"
URL="http://${HOST}:${PORT}"
VENV_DIR=".venv"
VENV_PY="${VENV_DIR}/bin/python"
STAMP="${VENV_DIR}/.deps-stamp"

say() { printf '%s\n' "$*"; }
warn() { printf 'تحذير: %s\n' "$*" >&2; }
die() { printf 'خطأ: %s\n' "$*" >&2; exit 1; }

# ---------- ١. بايثون ----------

PYTHON_BIN="${PYTHON:-}"
if [ -z "$PYTHON_BIN" ]; then
  for candidate in python3.12 python3.11 python3.10 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      PYTHON_BIN="$candidate"
      break
    fi
  done
fi
[ -n "$PYTHON_BIN" ] || die "مفيش Python على الجهاز. نزّل 3.10 أو أحدث من https://www.python.org/downloads/"

if ! "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  die "بايثون اللي اتلقى ($("$PYTHON_BIN" -V 2>&1)) قديم. المطلوب 3.10 أو أحدث."
fi
say "بايثون: $("$PYTHON_BIN" -V 2>&1) ($PYTHON_BIN)"

# ---------- ٢. البيئة الافتراضية ----------

if [ ! -x "$VENV_PY" ]; then
  say "بنعمل بيئة افتراضية في ${VENV_DIR} ..."
  "$PYTHON_BIN" -m venv "$VENV_DIR" || die "إنشاء الـ venv فشل. على دبيان/أوبنتو جرّب: sudo apt install python3-venv"
fi

# ---------- ٣. المتطلبات ----------

REQ_HASH="$("$PYTHON_BIN" -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' requirements.txt)"
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$REQ_HASH" ]; then
  say "بننزّل المتطلبات من requirements.txt ..."
  if ! "$VENV_PY" -m pip install --disable-pip-version-check -q -r requirements.txt; then
    if "$VENV_PY" -c 'import fastapi, uvicorn, PIL, httpx, dotenv' >/dev/null 2>&1; then
      warn "تثبيت المتطلبات فشل (يمكن مفيش نت)، بس المكتبات موجودة خلاص - بنكمل."
    else
      die "تثبيت المتطلبات فشل. اتأكد من الاتصال بالنت وجرّب تاني."
    fi
  fi
  printf '%s' "$REQ_HASH" > "$STAMP"
else
  say "المتطلبات متسطبة خلاص (امسح ${STAMP} لو عايز تعيد التثبيت)."
fi

# ---------- ٤. ملف الإعدادات ----------

if [ ! -f ".env" ]; then
  cp .env.example .env
  say "اتعمل .env من .env.example (من غير أي مفتاح - MOCK_MODE=auto يعني قراءة تجريبية)."
else
  say ".env موجود، مش هلمسه."
fi

# ---------- ٥. السيرفر ----------

# كود الخروج 0 = البورت مشغول، 1 = فاضي
if "$VENV_PY" -c 'import socket,sys; s=socket.socket(); sys.exit(0 if s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 1)' "$PORT"; then
  die "البورت ${PORT} مشغول. اقفل اللي شغال عليه أو جرّب: PORT=8080 ./run.sh"
fi

say ""
say "بنشغّل السيرفر على ${URL} - سيب الشاشة دي مفتوحة، Ctrl+C بيوقف السيرفر."
"$VENV_PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT" &
SERVER_PID=$!

cleanup() {
  if kill -0 "$SERVER_PID" >/dev/null 2>&1; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if "$VENV_PY" scripts/wait_for_server.py "$URL" --timeout 60; then
  say "السيرفر جاهز. بنفتح المتصفح على ${URL}"
  if command -v open >/dev/null 2>&1; then
    open "$URL" >/dev/null 2>&1 || warn "معرفتش أفتح المتصفح، افتح ${URL} بنفسك."
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$URL" >/dev/null 2>&1 || warn "معرفتش أفتح المتصفح، افتح ${URL} بنفسك."
  else
    warn "مفيش أمر فتح متصفح هنا. افتح ${URL} بنفسك."
  fi
else
  warn "السيرفر مش بيرد على ${URL}/api/v1/health - شوف اللوج فوق."
fi

wait "$SERVER_PID"
