import discord
from discord.ext import commands
import asyncio
import datetime
import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()
TOKEN = os.getenv("TOKEN")

PREFIXO = '!'
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIXO, intents=intents)

usuarios_permitidos = set()
cooldowns = {}
log_channel_id = None

# ==================== Funções de arquivo ====================
def carregar_permissoes():
    try:
        with open("permissoes.txt", "r") as f:
            for line in f:
                usuarios_permitidos.add(int(line.strip()))
    except FileNotFoundError:
        pass

def salvar_permissoes():
    with open("permissoes.txt", "w") as f:
        for user_id in usuarios_permitidos:
            f.write(f"{user_id}\n")

def carregar_log_channel():
    global log_channel_id
    try:
        with open("log_channel.txt", "r") as f:
            log_channel_id = int(f.read().strip())
    except FileNotFoundError:
        log_channel_id = None

def salvar_log_channel(channel_id):
    with open("log_channel.txt", "w") as f:
        f.write(str(channel_id))

# ==================== Logging ====================
def log_event(evento: str):
    timestamp = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    mensagem = f"[{timestamp}] {evento}"
    
    with open("logs.txt", "a", encoding="utf-8") as f:
        f.write(mensagem + "\n")
    
    if log_channel_id:
        channel = bot.get_channel(log_channel_id)
        if channel:
            asyncio.create_task(channel.send(f"[LOG] {evento}"))

# ==================== Comandos ====================

@bot.command()
async def permitir(ctx, membro: discord.Member):
    if ctx.author.guild_permissions.administrator:
        usuarios_permitidos.add(membro.id)
        salvar_permissoes()
        await ctx.send(f"{membro.mention} agora pode mover usuários.")
        log_event(f"{ctx.author} deu permissão para {membro}.")
    else:
        await ctx.send("Você não tem permissão para usar este comando.")

@bot.command()
async def revogar(ctx, membro: discord.Member):
    if ctx.author.guild_permissions.administrator:
        if membro.id in usuarios_permitidos:
            usuarios_permitidos.remove(membro.id)
            salvar_permissoes()
            await ctx.send(f"Permissão de {membro.mention} revogada.")
            log_event(f"{ctx.author} revogou a permissão de {membro}.")
        else:
            await ctx.send("Este usuário não tem permissão concedida.")
    else:
        await ctx.send("Você não tem permissão para usar este comando.")

@bot.command()
async def mover(ctx, membro: discord.Member, canal: discord.VoiceChannel):
    agora = datetime.datetime.now()

    if ctx.author.id not in usuarios_permitidos:
        await ctx.send("Você não tem permissão para mover usuários.")
        return

    if membro.voice is None:
        await ctx.send("O usuário não está em um canal de voz.")
        return

    ultimo_uso = cooldowns.get(ctx.author.id)
    if ultimo_uso and (agora - ultimo_uso).total_seconds() < 60:
        await ctx.send("Espere 1 minuto para usar esse comando novamente.")
        return

    try:
        await membro.move_to(canal)
        cooldowns[ctx.author.id] = agora
        await ctx.send(f"{membro.mention} foi movido para {canal.name}.")
        log_event(f"{ctx.author} moveu {membro} para {canal.name}")
    except discord.Forbidden:
        await ctx.send("Não tenho permissão para mover esse usuário.")
    except Exception as e:
        await ctx.send(f"Erro ao mover o usuário: {str(e)}")

@bot.command()
async def setlog(ctx, canal: discord.TextChannel):
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("Você não tem permissão para isso.")
        return
    global log_channel_id
    log_channel_id = canal.id
    salvar_log_channel(log_channel_id)
    await ctx.send(f"Canal de logs definido para: {canal.mention}")
    log_event(f"{ctx.author} definiu o canal de logs para {canal.name}")

@bot.command()
async def ajuda(ctx):
    comandos = """
**📌 Lista de Comandos Disponíveis:**

🔧 **Administração**
`!setlog #canal` — Define canal para logs (somente admins)
`!permitir @usuário` — Permite usuário mover outros (somente admins)
`!revogar @usuário` — Revoga permissão de mover (somente admins)

👥 **Gerenciar Voz**
`!mover @usuário #canal` — Move alguém de canal (com permissão)

🎮 **Diversão e Links**
`!savemine` — Link do backup do server de Minecraft
`!mods` — Link dos mods usados R.E.P.O e Lethal Company
`!saqueuquiria` — Frase engraçada

❓ **Informação**
`!ajuda` — Mostra esta lista
"""
    await ctx.reply(comandos)

@bot.command()
async def eoq(ctx):
    await ctx.reply('É do CS pro Rocket e do Rocket pro CS! kkkkkk xd')

@bot.command()
async def saqueuquiria(ctx):
    await ctx.reply('Prende Dirigi!')

@bot.command()
async def savemine(ctx):
    MINE = os.getenv("MINE")
    await ctx.send("**Backup do servidor de Minecraft:** " + MINE)

@bot.command()
async def mods(ctx):
    REPO = os.getenv("REPO")
    LETHAL = os.getenv("LETHAL")
    await ctx.reply(f"**R.E.P.O** {REPO}\n**Lethal Company** {LETHAL} ")

# ==================== Eventos ====================

@bot.event
async def on_ready():
    carregar_permissoes()
    carregar_log_channel()
    print(f'✅ Bot conectado como {bot.user}')
    log_event("Bot iniciado e conectado.")
    await bot.change_presence(activity=discord.Game(name="!ajuda para comandos"))

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("Você não tem permissão para isso.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Faltando argumento no comando.")
    elif isinstance(error, commands.CommandNotFound):
        await ctx.send("Comando não encontrado. Use `!ajuda`.")
    else:
        await ctx.send(f"Erro ao executar o comando: {str(error)}")
        raise error

# ==================== Iniciar Bot ====================
bot.run(TOKEN)
