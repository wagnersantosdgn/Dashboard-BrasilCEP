# BrasilCEP — Painel local para consultas de CEP

Aplicação leve em Flask para consultar CEPs usando a biblioteca `brazilcep`, armazenar resultados em cache local, exibir estatísticas por UF, exportar registros em CSV e visualizar localizações no mapa (geocoding com Nominatim + mapa com Leaflet). Indicada para protótipos, demos e uso local.

## Principais recursos

- Consultas de CEP com cache local
- Estatísticas e ranking por Unidade Federativa (UF)
- Exportação de dados em CSV
- Ações administrativas: remover CEP, reset geral, reset de contadores e undo (histórico)
- Tabela interativa de CEPs com ações (remover, ver no mapa)
- Visualização de localizações no mapa (Leaflet) com geocoding via Nominatim
- Modo de demonstração para Live Server (simula backend via `localStorage`)

## Roteiro (fluxo de uso)

1. Inicie o servidor Flask:

```bash
python app.py
```

2. Abra o navegador em `http://127.0.0.1:5000/`.

3. Insira um CEP no campo apropriado (aceita dígitos com ou sem hífen) e clique em "Consultar". O sistema:

   - normaliza o CEP para dígitos,
   - consulta o serviço `brazilcep` quando necessário,
   - armazena o resultado em cache (`db_consultas`) e atualiza contadores e rankings.

4. Clique em "Ver no mapa" para centralizar a vista do Leaflet na coordenada encontrada (quando disponível).

5. Use "Exportar CSV" para baixar os registros consultados.

6. Utilize as ações administrativas (Reset / Reset de contadores / Undo) conforme necessário.

**Observação:** se estiver editando apenas o HTML com o VS Code Live Server (porta 5500), o frontend inclui um modo de demonstração que usa `localStorage` para simular o backend e permitir interações offline/visuais.

## Pré-requisitos

- Python 3.8+
- Conexão à internet para carregar bibliotecas via CDN (Chart.js, Leaflet) e para chamadas ao Nominatim, salvo se você fornecer recursos localmente.

## Instalação

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Windows (cmd)
.\.venv\Scripts\activate

pip install -r requirements.txt
```

## Como executar

```bash
python app.py
# abra http://127.0.0.1:5000/ no navegador
```

## Dica para desenvolvimento com Live Server (VS Code)

- Rodar o Flask garante que todas as funcionalidades (rotas, Jinja, API) estarão ativas.
- Se preferir apenas visualizar/editar o frontend, abra `index.html` na raiz com o Live Server; o frontend detecta a ausência do backend e ativa um modo demo baseado em `localStorage`.

## Geocoding e mapas — avisos

- O projeto utiliza a API pública do Nominatim para geocodificação. Respeite políticas de uso e limites de taxa (rate limits).
- Para uso em produção, considere:
  - utilizar um provedor com SLA (ex.: Mapbox, Google Maps) ou
  - hospedar sua própria instância de geocoding/tiles.

## Estrutura do repositório

- `app.py` — backend Flask e endpoints da API
- `templates/index.html` — frontend (Jinja)
- `index.html` — cópia estática do frontend (uso com Live Server)
- `static/` — arquivos estáticos (ex.: `styles.css`)
- `docs/` — documentação adicional (arquitetura, roteiro)
- `requirements.txt` — dependências

## Próximos passos recomendados

- Persistir `db_consultas` em disco (arquivo JSON ou SQLite) para manter o cache entre reinícios.
- Adicionar testes automatizados (unit/integration) para rotas e lógica principal.
- Incluir `LICENSE` (ex.: MIT) e templates de Issue/PR.
- Criar CI (GitHub Actions) e um `Dockerfile` para facilitar deploys e testes.

## Contribuindo

- Abra uma issue para discutir mudanças significativas antes de implementar.
- Pull requests com descrição clara e testes são bem-vindos.

## Visualização online do projeto

- https://dashboard-brasil-cep.vercel.app/
