# PiratesNodes Discord Bot — Starter Bundle

This ZIP packages the supplied Python Discord bot as a runnable starter.

## Included
- `bot.py` — slash-command bot starter
- `.env.example` — environment-variable template
- `requirements.txt` — Python dependencies
- `STATUS.md` — honest implementation status
- `data/` — JSON data directory (created/used by the bot)

## Run on Windows
1. Install Python 3.11 or newer.
2. Extract this ZIP.
3. Open a terminal in this folder.
4. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
5. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
6. Copy `.env.example` to `.env` and fill in the values.
7. Run:
   ```powershell
   python bot.py
   ```

## Run on Linux/VPS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
python bot.py
```

Enable the `applications.commands` scope when inviting the bot. Keep the bot token private.
If a real token was ever posted in chat or a repository, regenerate it in the Discord Developer Portal before using the bot.

## Important limitations
This is **not** the complete PiratesNodes production platform. It uses local JSON files, not PostgreSQL/Prisma; it has no website, provider API adapter, VPS provisioning, Minecraft process controller, payment gateway, email system, or production-grade secrets/session system. Commands that record a VPS/server request explicitly do not provision machines or start servers. Review `STATUS.md` before deployment.
