# LeadFinder Backend

## Pré-requisitos
- Python 3.11+
- Credenciais do Google Programmable Search (API Key + CX)
- API Key do Gemini (Google AI Studio)

## Setup local
1. `cd backend`
2. Crie o ambiente virtual  
   - PowerShell: `python -m venv .venv`  
   - Bash: `python -m venv .venv`
3. Ative o ambiente virtual  
   - PowerShell: `.\.venv\Scripts\Activate.ps1`  
   - Bash: `source .venv/bin/activate`
4. Instale dependências: `pip install -r requirements.txt`
5. Copie o arquivo de variáveis:  
   - PowerShell: `Copy-Item .env.example .env`  
   - Bash: `cp .env.example .env`
6. Edite `.env` e preencha `GOOGLE_CSE_API_KEY` e `GOOGLE_CSE_CX`
7. Rode a aplicação: `uvicorn server.main:app --reload`

## Teste rápido
Após subir o servidor, acesse `http://127.0.0.1:8000/api/health` para checar o status.
