Você é um par programador sênior. Gere código **funcional** e **idempotente** para um monorepo chamado `leadfinder` com:
- Frontend: Next.js 14 (App Router) + Tailwind, componentes simples.
- Backend: FastAPI + SQLAlchemy + SQLite.
- Quatro agentes no backend: QueryGenerator (Gemini via Google AI Studio), SearchCollector (Google Programmable Search), DataExtractor (httpx+bs4, sem scrapping de LinkedIn/Instagram/Google Maps), Persister (SQLite).
- O frontend envia a API key do Gemini via header `X-GEMINI-API-KEY`.
- Resultados exibidos em tabela paginada: nome, empresa, telefone, whatsapp, email, linkedin, instagram, site, url da fonte.
- Respeitar ToS: **não** fazer scraping de linkedin.com, instagram.com ou google.com/maps; apenas salvar os links.
Entregue arquivos prontos, com importações corretas e tipos coerentes.