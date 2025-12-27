import discord
from discord.ext import commands
from dotenv import load_dotenv # Importa o carregador de .env
import os
import asyncio

# --- 1. CARREGAMENTO IMEDIATO DO .ENV ---
# Isso garante que as credenciais estejam disponíveis imediatamente
load_dotenv() 

# Carrega as variáveis do .env
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")

# Importa os módulos que criamos
from db_manager import DBManager
from ponto_cog import PontoCog 

# Nota: A lista MONITORED_CHANNELS não é mais importada nem usada aqui.

class PontoBot(commands.Bot):
    """Classe principal do Bot de Ponto Eletrônico."""
    
    def __init__(self, db_manager: DBManager):
        # 🚨 Configuração das Intents (Essencial para voz e membros)
        intents = discord.Intents.all() # Usando .all() para máxima segurança no desenvolvimento
        intents.message_content = True 
        
        # Certifique-se que o TOKEN não é nulo antes de passar, se for o caso.
        super().__init__(command_prefix='!', intents=intents)
        self.db_manager = db_manager

    async def on_ready(self):
        """Executado quando o Bot está online."""
        print(f'Bot logado como: {self.user} (ID: {self.user.id})')
        await self.db_manager.create_pool() # Conecta ao DB

    async def setup_hook(self) -> None:
        """Chamado durante a inicialização para configurar cogs e sincronizar comandos."""
        await self.add_cog(PontoCog(self))
        
        # Sincroniza os comandos de barra
        if GUILD_ID:
            self.tree.copy_global_to(guild=discord.Object(id=int(GUILD_ID)))
            await self.tree.sync(guild=discord.Object(id=int(GUILD_ID)))
        else:
            await self.tree.sync()
        print("Comandos de barra sincronizados.")

    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        """Monitora as alterações de estado de voz para registrar o ponto."""
        
        if member.bot:
            return

        user_id = member.id
        username = member.display_name # Usar display_name é geralmente melhor
        
        # 🚨 Lógica Dinâmica: Verifica se o canal é realmente um VoiceChannel
        # Isso substitui a checagem por MONITORED_CHANNELS
        was_in_voice = isinstance(before.channel, discord.VoiceChannel) if before.channel else False
        is_in_voice = isinstance(after.channel, discord.VoiceChannel) if after.channel else False

        # --- Lógica de SAÍDA / MOVIMENTO (Encerra a sessão anterior) ---
        
        # Se estava em um canal de voz (was_in_voice)
        if was_in_voice:
            # E se saiu completamente (not is_in_voice) OU mudou de canal (id diferente)
            if not is_in_voice or (is_in_voice and before.channel.id != after.channel.id):
                
                session = await self.db_manager.get_active_session(user_id)
                
                if session:
                    # Encerra e registra no log
                    await self.db_manager.end_session(
                        user_id,
                        username,
                        session['channel_name'],
                        session['time_in'] 
                    )
                    print(f"DEBUG SAÍDA: Ponto finalizado para {username} em {session['channel_name']}")

        # --- Lógica de ENTRADA / MOVIMENTO (Inicia uma nova sessão) ---
        
        # Se entrou em um canal de voz (is_in_voice)
        if is_in_voice:
            # E se veio de fora (not was_in_voice) OU de outro canal
            if not was_in_voice or (was_in_voice and before.channel.id != after.channel.id):
                
                # Inicia a sessão
                await self.db_manager.start_session(
                    user_id,
                    username,
                    after.channel.name
                )
                print(f"DEBUG ENTRADA: Ponto iniciado para {username} em {after.channel.name}")


if __name__ == "__main__":
    db_manager = DBManager()
    
    # Verifica o Token antes de tentar rodar o bot
    if not TOKEN:
        print("ERRO CRÍTICO: Variável DISCORD_TOKEN não encontrada. Verifique o arquivo .env.")
    else:
        bot = PontoBot(db_manager)
        try:
            bot.run(TOKEN)
        except discord.LoginFailure:
            print("ERRO FATAL: Falha no login. Verifique se o DISCORD_TOKEN está correto no arquivo .env.")
        except Exception as e:
            # Captura outros erros, como os de conexão inicial do DB
            print(f"Ocorreu um erro: {e}")