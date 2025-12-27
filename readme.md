# 🤖 Ponto Eletrônico Discord Bot (Sistema de Logs de Voz)

Este projeto é um Bot para Discord que rastreia automaticamente o tempo que os membros passam em canais de voz específicos (calls), registrando as sessões em um banco de dados MySQL. Ele permite que administradores verifiquem o "ponto" de um usuário em um determinado período através de comandos de barra no Discord.

## ✨ Funcionalidades

* **Rastreamento Automático de Voz:** Inicia uma sessão quando o usuário entra em uma call e a encerra quando ele sai ou muda de canal.
* **Registro no MySQL:** Persiste todos os dados de ponto (`time_in`, `time_out`, `duration_seconds`) no banco de dados.
* **Comando de Verificação (`/verificar_ponto`):** Permite consultar o tempo total em calls de um membro em um período de datas específico.
* **Seleção Dinâmica de Canais:** Ao verificar o ponto, lista todos os canais de voz disponíveis no servidor para filtrar a pesquisa.

---

## ⚙️ Requisitos do Sistema

Para rodar este Bot, você precisará ter o seguinte instalado e configurado na sua máquina:

1. **Python 3.8+:** A linguagem de programação principal.
2. **MySQL Server:** O banco de dados para armazenar os logs.
3. **Discord Application:** Uma conta de Bot configurada no Portal do Desenvolvedor.

---

## 🚀 Guia de Configuração e Instalação

Siga estes passos para colocar o Bot no ar em sua máquina.

### 1. Preparação do Ambiente Python

Abra o terminal na pasta do seu projeto e siga os passos:

#### A. Criar Ambiente Virtual (Recomendado)

```bash
python -m venv venv

```

#### B. Ativar Ambiente

* **Windows:**
```bash
venv\Scripts\activate

```


* **macOS/Linux:**
```bash
source venv/bin/activate

```



#### C. Instalar Dependências

Instale todas as bibliotecas necessárias para o Bot se conectar ao Discord e ao MySQL:

```bash
pip install discord.py python-dotenv aiomysql cryptography

```

### 2. Configuração do MySQL

Você precisa criar um banco de dados e um usuário dedicado para o Bot.

#### A. Crie o Banco de Dados

Conecte-se ao seu MySQL (como `root` ou administrador) e execute:

```sql
CREATE DATABASE ponto_db;

```

#### B. Crie o Usuário do Bot

Crie um usuário e defina a senha (aqui usamos `bot_user` e `vitor1230` como exemplo, mas **recomenda-se mudar a senha**):

```sql
CREATE USER 'bot_user'@'localhost' IDENTIFIED BY 'vitor1230';
GRANT ALL PRIVILEGES ON ponto_db.* TO 'bot_user'@'localhost';
FLUSH PRIVILEGES;

```

### 3. Configuração do Bot no Discord

#### A. Obtenha o Token e o ID do Servidor

1. Vá para o [Portal do Desenvolvedor do Discord](https://www.google.com/search?q=https://discord.com/developers/applications).
2. **Copie o ID do Servidor (GUILD_ID):** Clique com o botão direito no seu servidor no Discord (com o modo desenvolvedor ativado) e copie o ID.
3. **Obtenha o Token (DISCORD_TOKEN):** Na aba **Bot**, clique em `Reset Token` e copie o novo token. **Nunca compartilhe este token!**
4. **Ative as Intents:** Na aba **Bot**, ative as três `Privileged Gateway Intents` (PRESENCE, SERVER MEMBERS, MESSAGE CONTENT).

#### B. Convite do Bot

1. Vá para a aba **OAuth2** > **URL Generator**.
2. Marque os **SCOPES**: `bot` e `applications.commands`.
3. Marque as **BOT PERMISSIONS** (Recomendado): `Administrator` (ou, no mínimo, `View Channels`, `Connect`, `Send Messages`).
4. Copie a URL gerada, cole no navegador e adicione o Bot ao seu servidor.

### 4. Configuração do Arquivo `.env`

Crie um arquivo chamado **`.env`** na pasta raiz do projeto (onde estão `bot.py` e `db_manager.py`) e preencha com suas credenciais **sem aspas**:

```env
# ----------------------------------------
# 1. CREDENCIAIS DO DISCORD
# ----------------------------------------
DISCORD_TOKEN=SEU_TOKEN_COPIADO_AQUI
GUILD_ID=SEU_ID_DO_SERVIDOR_AQUI

# ----------------------------------------
# 2. CREDENCIAIS DO MYSQL
# ----------------------------------------
MYSQL_HOST=localhost
MYSQL_USER=bot_user
MYSQL_PASSWORD=vitor1230 # Use a senha que você definiu!
MYSQL_DB=ponto_db

```

---

## ▶️ Como Rodar o Projeto

Com todas as configurações prontas, execute o Bot a partir do terminal (certifique-se de que o ambiente virtual está ativado):

```bash
python bot.py

```

Se tudo estiver correto:

1. Você verá as mensagens de **login bem-sucedido**.
2. A mensagem **"Conexão com MySQL estabelecida."** aparecerá.
3. Você verá a mensagem **"Comandos de barra sincronizados."**.

---

## 📋 Comandos Disponíveis

O Bot utiliza comandos de barra (`/` slash commands) no Discord:

| Comando | Descrição | Uso |
| --- | --- | --- |
| `/verificar_ponto` | Inicia o processo de verificação do ponto de um membro em um período de datas específico. | `/verificar_ponto` |

### Fluxo de Uso do `/verificar_ponto`

1. Digite `/verificar_ponto` no Discord.
2. Selecione o membro que deseja verificar.
3. O Bot solicitará o **período de datas** através de um Modal (Ex: `01/12/2025` a `31/12/2025`).
4. Após a data, o Bot exibirá um **Select Menu** com todos os canais de voz do servidor.
5. Selecione os canais que você deseja incluir na contagem e clique em "Enviar".
6. O Bot calculará o tempo total e exibirá o resultado.

---

## 💡 Observações de Debug

* Se o Bot não registrar o tempo, verifique se você vê as mensagens **"DEBUG ENTRADA"** e **"DEBUG SAÍDA"** no terminal quando entra/sai de uma call. Se elas não aparecerem, as **Intents** do Discord estão incorretas.
* Se o Bot falhar ao conectar o MySQL, verifique as credenciais no arquivo **`.env`** e as permissões do usuário `bot_user`.
* A primeira vez que você rodar o Bot, ele criará automaticamente as tabelas `active_sessions` e `voice_logs` no `ponto_db`.