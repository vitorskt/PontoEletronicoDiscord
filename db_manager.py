import aiomysql
import os
import datetime
from dotenv import load_dotenv

# Carrega as variáveis de ambiente para uso no arquivo
load_dotenv() 

class DBManager:
    """Gerencia a conexão e as operações do banco de dados MySQL de forma assíncrona."""
    
    def __init__(self):
        # Configurações do MySQL
        self.host = os.getenv("MYSQL_HOST")
        self.user = os.getenv("MYSQL_USER")
        self.password = os.getenv("MYSQL_PASSWORD")
        self.db = os.getenv("MYSQL_DB")
        self.pool = None
        
    async def create_pool(self):
        """Cria e estabelece o pool de conexões com o MySQL."""
        print("Conectando ao MySQL...")
        try:
            # O pool gerencia múltiplas conexões eficientemente
            self.pool = await aiomysql.create_pool(
                host=self.host,
                user=self.user,
                password=self.password,
                db=self.db,
                autocommit=True, # Garante que as transações são salvas imediatamente
                loop=None # Usa o loop de eventos atual (padrão)
            )
            print("Conexão com MySQL estabelecida.")
            # Garante que as tabelas existem (opcional, mas recomendado)
            await self._ensure_tables_exist() 
        except Exception as e:
            print(f"ERRO DE CONEXÃO COM MYSQL: {e}")
            raise

    async def _ensure_tables_exist(self):
        """Garante que as tabelas active_sessions e voice_logs existem."""
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                # Tabela de Sessões Ativas (quem está online agora)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS active_sessions (
                        user_id BIGINT PRIMARY KEY,
                        username VARCHAR(255) NOT NULL,
                        channel_name VARCHAR(255) NOT NULL,
                        time_in DATETIME NOT NULL
                    )
                """)
                
                # Tabela de Logs (histórico de entradas e saídas)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS voice_logs (
                        log_id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        username VARCHAR(255) NOT NULL,
                        channel_name VARCHAR(255) NOT NULL,
                        time_in DATETIME NOT NULL,
                        time_out DATETIME NOT NULL,
                        duration_seconds INT NOT NULL
                    )
                """)
                # print("Tabelas verificadas e criadas.")
                

    async def start_session(self, user_id, username, channel_name):
        """Inicia uma nova sessão de voz para o usuário."""
        now = datetime.datetime.now()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                # Usa REPLACE INTO para atualizar se já existir (em caso de falha de encerramento)
                await cur.execute(
                    """
                    REPLACE INTO active_sessions (user_id, username, channel_name, time_in)
                    VALUES (%s, %s, %s, %s)
                    """, (user_id, username, channel_name, now)
                )

    async def end_session(self, user_id, username, channel_name, time_in):
        """Encerra a sessão ativa, calcula a duração e move para o log."""
        try:
            # Correção de Fuso Horário: Garante que time_in seja 'naive' para subtrações corretas
            if time_in.tzinfo is not None and time_in.tzinfo.utcoffset(time_in) is not None:
                time_in = time_in.replace(tzinfo=None)
                
            now = datetime.datetime.now()
            
            duration = now - time_in
            duration_seconds = int(duration.total_seconds())

            # Garante que só registramos durações válidas
            if duration_seconds > 0:
                async with self.pool.acquire() as conn:
                    async with conn.cursor() as cur:
                        # 1. Registra o log completo
                        await cur.execute(
                            """
                            INSERT INTO voice_logs (user_id, username, channel_name, time_in, time_out, duration_seconds)
                            VALUES (%s, %s, %s, %s, NOW(), %s)
                            """, (user_id, username, channel_name, time_in, duration_seconds)
                        )
                        
                        # 2. Remove da tabela temporária
                        await cur.execute(
                            "DELETE FROM active_sessions WHERE user_id = %s", (user_id,)
                        )
                        
                        print(f"DEBUG: Log salvo com sucesso para {username}. Duração: {duration_seconds}s")
            else:
                 # Limpa a sessão ativa, mesmo que a duração seja 0 ou negativa, para evitar erros futuros
                async with self.pool.acquire() as conn:
                    async with conn.cursor() as cur:
                        await cur.execute(
                            "DELETE FROM active_sessions WHERE user_id = %s", (user_id,)
                        )
                        print(f"ALERTA: Sessão ativa limpa. Duração inválida: {duration_seconds}s.")


        except Exception as e:
            print(f"ERRO FATAL NO LOG DE VOZ: Falha ao inserir/limpar no banco de dados: {e}")
            
    async def get_active_session(self, user_id):
        """Retorna a sessão ativa de um usuário, ou None."""
        async with self.pool.acquire() as conn:
            # Usar DictCursor para retornar o resultado como um dicionário (chave/valor)
            async with conn.cursor(aiomysql.DictCursor) as cur: 
                await cur.execute(
                    "SELECT * FROM active_sessions WHERE user_id = %s", (user_id,)
                )
                return await cur.fetchone()

    # 🚨 O MÉTODO FALTANTE QUE CAUSOU O ERRO 🚨
    async def get_total_time(self, user_id, start_date, end_date, channels):
        """Consulta o tempo total de um usuário no período e canais selecionados."""
        
        if not channels:
             return 0
             
        # Cria placeholders dinâmicos: (%s, %s, %s...) baseado no número de canais
        placeholders = ', '.join(['%s'] * len(channels))
        
        async with self.pool.acquire() as conn:
            # Usar DictCursor para retornar o resultado como um dicionário
            async with conn.cursor(aiomysql.DictCursor) as cur: 
                query = f"""
                    SELECT SUM(duration_seconds) AS total_seconds
                    FROM voice_logs
                    WHERE user_id = %s
                      AND time_in >= %s
                      AND time_out <= %s
                      AND channel_name IN ({placeholders})
                """
                # O array de argumentos deve seguir a ordem dos %s na query:
                # [user_id, start_date, end_date] + [canais selecionados...]
                args = [user_id, start_date, end_date] + channels
                
                await cur.execute(query, tuple(args))
                result = await cur.fetchone()
                
                if result and result['total_seconds'] is not None:
                    return int(result['total_seconds'])
                return 0