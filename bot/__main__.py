import sys
import asyncio
from .app import build_application, ensure_dirs, load_settings, APP_NAME

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

def main():
    ensure_dirs()
    settings = load_settings()
    app = build_application(settings)  # sync now
    print(f"{APP_NAME} started.")
    app.run_polling()  # blocks until Ctrl+C

if __name__ == "__main__":
    main()
