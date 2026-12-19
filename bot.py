import os
import json
from pathlib import Path
from datetime import datetime, timezone
from functools import wraps

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
GUILD_ID = os.getenv("GUILD_ID", "").strip()

DATA = Path("data")
DATA.mkdir(exist_ok=True)

RANKS = [
    "OWNER", "CO-OWNER", "HEAD ADMIN", "ADMIN", "MANAGER",
    "MODERATOR", "SUPPORT", "BILLING STAFF", "TECHNICAL STAFF",
    "NODE MANAGER", "VPS MANAGER", "SERVER MANAGER", "TRIAL STAFF",
    "PARTNER", "VIP MEMBER", "PREMIUM MEMBER", "FREE MEMBER",
    "MEMBER", "SUSPENDED", "BANNED"
]

# Starter permissions only. Review and replace with a database-backed
# permission engine before production deployment.
PERMS = {
    "OWNER": {"*"},
    "CO-OWNER": {"staff", "vps", "server", "ticket", "billing", "audit", "node", "plans", "user"},
    "HEAD ADMIN": {"staff", "vps", "server", "ticket", "audit", "user"},
    "ADMIN": {"staff", "vps", "server", "ticket", "user"},
    "MANAGER": {"staff", "server", "ticket", "user"},
    "VPS MANAGER": {"vps"},
    "NODE MANAGER": {"node"},
    "SERVER MANAGER": {"server"},
    "SUPPORT": {"ticket"},
    "BILLING STAFF": {"billing"},
    "TECHNICAL STAFF": {"server", "vps"},
    "MODERATOR": {"user", "ticket"},
    "TRIAL STAFF": {"ticket"},
    "PARTNER": set(),
    "VIP MEMBER": set(),
    "PREMIUM MEMBER": set(),
    "FREE MEMBER": set(),
    "MEMBER": set(),
    "SUSPENDED": set(),
    "BANNED": set(),
}

def load_data(name):
    path = DATA / f"{name}.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}

def save_data(name, value):
    path = DATA / f"{name}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2), encoding="utf-8")
    tmp.replace(path)

def now():
    return datetime.now(timezone.utc).isoformat()

def rank_of(user_id):
    if user_id == OWNER_ID and OWNER_ID:
        return "OWNER"
    return load_data("ranks").get(str(user_id), "MEMBER")

def has_perm(user_id, permission):
    rank = rank_of(user_id)
    return rank == "OWNER" or "*" in PERMS.get(rank, set()) or permission in PERMS.get(rank, set())

async def reply(interaction, message, ephemeral=True):
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=ephemeral)
    else:
        await interaction.response.send_message(message, ephemeral=ephemeral)

def audit(actor, action, details=""):
    logs = load_data("audit")
    logs.setdefault("events", []).append({
        "time": now(), "actor": str(actor), "action": action, "details": details[:500]
    })
    logs["events"] = logs["events"][-2000:]
    save_data("audit", logs)

def require(permission):
    def decorator(func):
        @wraps(func)
        async def wrapper(interaction, *args, **kwargs):
            if rank_of(interaction.user.id) in ("BANNED", "SUSPENDED"):
                return await reply(interaction, "Your account is restricted.")
            if not has_perm(interaction.user.id, permission):
                return await reply(interaction, "You do not have permission.")
            return await func(interaction, *args, **kwargs)
        return wrapper
    return decorator

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} | ID: {bot.user.id}")
    if not getattr(bot, "synced_once", False):
        try:
            if GUILD_ID.isdigit():
                guild = discord.Object(id=int(GUILD_ID))
                bot.tree.copy_global_to(guild=guild)
                await bot.tree.sync(guild=guild)
            else:
                await bot.tree.sync()
            bot.synced_once = True
            print("Slash commands synchronized.")
        except discord.HTTPException as exc:
            print(f"Command sync failed: {exc}")

@bot.tree.command(name="ping", description="Check bot latency")
async def ping(interaction: discord.Interaction):
    await reply(interaction, f"Pong! {round(bot.latency * 1000)} ms")

@bot.tree.command(name="help", description="Show PiratesNodes bot help")
async def help_cmd(interaction: discord.Interaction):
    await reply(interaction, (
        "**🏴‍☠️ PiratesNodes Bot**\n"
        "General: `/ping`, `/help`, `/commands`, `/owner`\n"
        "Accounts: `/rank`, `/staff`\n"
        "Inventory/requests: `/vps`, `/server`\n"
        "Support: `/ticket`\nBilling inquiry: `/billing`\n"
        "Administration: `/staffset`, `/audit`\n\n"
        "Provider provisioning, server controls, and payments require integrations."
    ))

@bot.tree.command(name="commands", description="List available commands")
async def commands_cmd(interaction: discord.Interaction):
    await reply(interaction, "`/ping` `/help` `/commands` `/owner` `/rank` `/staff` `/staffset` `/vps` `/server` `/ticket` `/billing` `/audit`")

@bot.tree.command(name="owner", description="Check the configured owner")
async def owner_cmd(interaction: discord.Interaction):
    await reply(interaction, f"Configured owner ID: `{OWNER_ID}`")

@bot.tree.command(name="rank", description="Check your or another member's rank")
@app_commands.describe(member="Member whose rank you want to check")
async def rank_cmd(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    await reply(interaction, f"{target.mention}: **{rank_of(target.id)}**")

@bot.tree.command(name="staff", description="List configured ranks")
async def staff_cmd(interaction: discord.Interaction):
    await reply(interaction, "Available ranks:\n" + "\n".join(f"• {rank}" for rank in RANKS))

@bot.tree.command(name="staffset", description="Assign a rank to a member")
@app_commands.describe(member="Target member", rank="Exact rank name")
@require("staff")
async def staffset(interaction: discord.Interaction, member: discord.Member, rank: str):
    if rank not in RANKS:
        return await reply(interaction, "Invalid rank. Use `/staff` to see ranks.")
    if member.id == OWNER_ID:
        return await reply(interaction, "The configured owner cannot be demoted.")
    privileged = RANKS[:13]
    if rank in privileged and interaction.user.id != OWNER_ID:
        return await reply(interaction, "Only the configured owner can assign this rank.")
    ranks = load_data("ranks")
    ranks[str(member.id)] = rank
    save_data("ranks", ranks)
    audit(interaction.user.id, "rank_change", f"{member.id} -> {rank}")
    await reply(interaction, f"Assigned **{rank}** to {member.mention}.")

@bot.tree.command(name="vps", description="Record or list VPS inventory")
@app_commands.describe(action="add or list", name="VPS label", host="Public IP or hostname", resources="Resource summary")
@require("vps")
async def vps_cmd(interaction: discord.Interaction, action: str, name: str = "", host: str = "", resources: str = ""):
    records = load_data("vps")
    records.setdefault("items", [])
    if action == "list":
        if not records["items"]:
            return await reply(interaction, "No VPS inventory records.")
        return await reply(interaction, "\n".join(
            f"**{x['name']}** — `{x['host']}` — {x['resources']}" for x in records["items"][-20:]
        ))
    if action != "add" or not name.strip() or not host.strip():
        return await reply(interaction, "Use action `add` with a name and host, or `list`.")
    records["items"].append({
        "name": name[:80], "host": host[:255], "resources": resources[:200],
        "created_at": now(), "created_by": str(interaction.user.id)
    })
    save_data("vps", records)
    audit(interaction.user.id, "vps_inventory_add", name)
    await reply(interaction, "VPS inventory record saved. No machine was provisioned.")

@bot.tree.command(name="server", description="Record Minecraft server requests")
@app_commands.describe(action="create-request or list", name="Server label", version="Minecraft version", plan="Requested plan")
@require("server")
async def server_cmd(interaction: discord.Interaction, action: str, name: str = "", version: str = "", plan: str = ""):
    records = load_data("servers")
    records.setdefault("items", [])
    if action == "list":
        if not records["items"]:
            return await reply(interaction, "No server requests recorded.")
        return await reply(interaction, "\n".join(
            f"**{x['name']}** — {x['version']} — {x['plan']} — {x['status']}" for x in records["items"][-20:]
        ))
    if action != "create-request" or not name.strip():
        return await reply(interaction, "Use `create-request` with a server name.")
    records["items"].append({
        "name": name[:80], "version": version[:40], "plan": plan[:80],
        "status": "PENDING", "owner_id": str(interaction.user.id), "created_at": now()
    })
    save_data("servers", records)
    audit(interaction.user.id, "server_request", name)
    await reply(interaction, "Server request recorded as PENDING. No server was started.")

@bot.tree.command(name="ticket", description="Create a support ticket record")
@app_commands.describe(subject="Short support request")
async def ticket_cmd(interaction: discord.Interaction, subject: str):
    tickets = load_data("tickets")
    tickets.setdefault("items", [])
    ticket_id = len(tickets["items"]) + 1
    tickets["items"].append({
        "id": ticket_id, "user_id": str(interaction.user.id),
        "subject": subject[:300], "status": "OPEN", "created_at": now()
    })
    save_data("tickets", tickets)
    audit(interaction.user.id, "ticket_create", str(ticket_id))
    await reply(interaction, f"Ticket #{ticket_id} recorded. Staff follow-up is not automated.")

@bot.tree.command(name="billing", description="Record a billing inquiry")
@app_commands.describe(reference="Invoice or payment reference")
async def billing_cmd(interaction: discord.Interaction, reference: str):
    requests = load_data("billing")
    requests.setdefault("items", [])
    requests["items"].append({
        "user_id": str(interaction.user.id), "reference": reference[:100],
        "status": "NEEDS_REVIEW", "created_at": now()
    })
    save_data("billing", requests)
    audit(interaction.user.id, "billing_inquiry", reference[:100])
    await reply(interaction, "Billing inquiry recorded for review. No payment was processed.")

@bot.tree.command(name="audit", description="View recent bot audit events")
@require("audit")
async def audit_cmd(interaction: discord.Interaction):
    events = load_data("audit").get("events", [])
    if not events:
        return await reply(interaction, "No audit events recorded.")
    await reply(interaction, "\n".join(
        f"`{e['time']}` **{e['action']}** by `{e['actor']}`: {e['details']}" for e in events[-10:]
    ))

if not TOKEN or TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
    raise SystemExit("Set DISCORD_BOT_TOKEN in .env before starting.")

bot.run(TOKEN)
