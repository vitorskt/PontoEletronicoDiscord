import discord
from discord import app_commands, SelectOption, Interaction, ui
from discord.ext import commands
from datetime import datetime, timezone

# ----------------------------------------
# FUNÇÕES AUXILIARES
# ----------------------------------------

def format_seconds(seconds):
    """Converte segundos em um formato Hh Mm Ss."""
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or hours > 0: 
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts: # Garante que apareça pelo menos 0s se for 0
        parts.append(f"{seconds}s")
    
    return " ".join(parts)

def get_voice_channels(guild: discord.Guild) -> list[str]:
        """Retorna uma lista dos nomes de todos os canais de voz do servidor."""
        
        # Filtra apenas os canais de voz (VoiceChannel) e extrai seus nomes
        voice_channels = [
            channel.name
            for channel in guild.channels 
            if isinstance(channel, discord.VoiceChannel)
        ]
        return voice_channels

# ----------------------------------------
# INTERFACE DO USUÁRIO (Views e Modals)
# ----------------------------------------

class ChannelSelectView(ui.View):
    """View que contém o Select Menu para a escolha dos canais."""
    def __init__(self, user_to_check: discord.Member, start_date: datetime, end_date: datetime, bot: commands.Bot, channel_options: list[SelectOption]):
        super().__init__(timeout=180) 
        self.user_to_check = user_to_check
        self.start_date = start_date
        self.end_date = end_date
        self.bot = bot

    # O self.select_channels agora usa a lista passada no __init__
        self.select_channels.options = channel_options
        
        # Define o max_values para o número total de canais disponíveis
        if channel_options:
            self.select_channels.max_values = len(channel_options)

    @ui.select(
        cls=ui.Select,
        placeholder="Selecione as calls para incluir no ponto...",
        min_values=1,
        # max_values será definido dinamicamente no __init__
    )
    async def select_channels(self, interaction: Interaction, select: ui.Select):
        channels = select.values
        
        # Envia uma resposta de "pensando" enquanto o DB processa
        await interaction.response.defer() 

        total_seconds = await self.bot.db_manager.get_total_time(
            self.user_to_check.id, self.start_date, self.end_date, channels
        )

        formatted_time = format_seconds(total_seconds)
        
        # Cria a embed de resultado
        embed = discord.Embed(
            title=f"✅ Ponto Eletrônico de {self.user_to_check.display_name}",
            color=discord.Color.green()
        )
        embed.add_field(name="Período", 
                        value=f"`{self.start_date.strftime('%d/%m/%Y')}` até `{self.end_date.strftime('%d/%m/%Y')}`", 
                        inline=False)
        embed.add_field(name="Calls Incluídas", value=", ".join(channels), inline=False)
        embed.add_field(name="**Total de Horas**", value=f"**{formatted_time}**", inline=True)
        embed.set_footer(text=f"Pesquisado por: {interaction.user.display_name}")

        await interaction.edit_original_response(content="", embed=embed, view=None)


class DateRangeModal(ui.Modal, title='Definir Período de Pesquisa'):
    """Modal para coletar o range de datas do usuário."""
    def __init__(self, user_to_check: discord.Member, bot: commands.Bot):
        super().__init__()
        self.user_to_check = user_to_check
        self.bot = bot
        
        self.start_date_input = ui.TextInput(label='Data de Início (DD/MM/AAAA)', required=True, placeholder='Ex: 00/00/0000', max_length=10)
        self.end_date_input = ui.TextInput(label='Data Final (DD/MM/AAAA)', required=True, placeholder='Ex: 00/00/0000', max_length=10)
        
        self.add_item(self.start_date_input)
        self.add_item(self.end_date_input)

    async def on_submit(self, interaction: Interaction):
        try:
            start_date_str = self.start_date_input.value
            end_date_str = self.end_date_input.value
            
            # Converte para datetime e garante o início/fim do dia com timezone UTC
            # (MySQL salva DATETIME sem timezone, mas é bom manter a lógica de tempo)
            start_date = datetime.strptime(start_date_str, '%d/%m/%Y').replace(hour=0, minute=0, second=0)
            end_date = datetime.strptime(end_date_str, '%d/%m/%Y').replace(hour=23, minute=59, second=59)

            # 1. Busca os nomes de todos os canais de voz do servidor
            voice_channel_names = get_voice_channels(interaction.guild) 
            
            # 2. Converte os nomes em objetos SelectOption para o menu
            select_options = [
                SelectOption(label=name, value=name) 
                for name in voice_channel_names
            ]
            
            if not select_options:
                await interaction.response.send_message("❌ Não há canais de voz para selecionar neste servidor.", ephemeral=True)
                return

            # 3. Envia o Select Menu, passando as opções dinâmicas
            await interaction.response.send_message(
                f"Defina as calls para o ponto de **{self.user_to_check.display_name}**. Em seguida, clique em 'Enviar' no menu de seleção.", 
                view=ChannelSelectView(
                    self.user_to_check, 
                    start_date, 
                    end_date, 
                    self.bot, 
                    select_options # <--- Passa as opções dinâmicas aqui
                ), 
                ephemeral=True
            )
        except ValueError:
            await interaction.response.send_message("❌ Formato de data inválido. Use DD/MM/AAAA.", ephemeral=True)


# ----------------------------------------
# COG PRINCIPAL
# ----------------------------------------

class PontoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        
    @app_commands.command(name="verificar_ponto", description="Verifica o ponto de voz de um usuário em um período, simulando a aba 'verificar ponto'.")
    @app_commands.describe(user_to_check="Usuário para verificar o ponto.")
    async def verificar_ponto(self, interaction: Interaction, user_to_check: discord.Member):
        
        # Garante que o comando só pode ser usado em um servidor
        if not interaction.guild:
            await interaction.response.send_message("Este comando só pode ser usado em um servidor.", ephemeral=True)
            return

        # Primeiro, mostra o Modal para inserir o range de datas
        modal = DateRangeModal(user_to_check, self.bot)
        await interaction.response.send_modal(modal)