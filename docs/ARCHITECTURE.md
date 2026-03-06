# Arquitetura do BrasilCEP Dashboard

Visão geral dos componentes e responsabilidades:

- `app.py` (backend)
  - Rotas HTTP para: consulta, estatísticas, exportação CSV, reset, reset_rank, undo, geocode e listagem de CEPs.
  - Mantém o armazenamento em memória `db_consultas` (dicionário). Possui um `db_history` para undo (snapshots em memória).
  - Integra com BrazilCEP para buscar dados de endereço e com Nominatim (via `requests`) para geocodificação (lat/lon) — resultados são cacheados em `db_consultas`.

- `templates/index.html` (frontend)
  - Template Jinja que monta a UI, usa Leaflet para mapas, Chart.js para gráficos e fetch() para chamar as APIs do backend.
  - Contém lógica JS para consultar CEP, carregar estatísticas, popular tabela de CEPs, e mostrar marcadores no mapa.

- `static/styles.css` (assets)
  - Estilos da UI. Pode ser separado em módulos se crescer (ex: `static/css/` e `static/js/`).

Fluxo de dados (resumido)
1. Usuário consulta CEP na UI → frontend faz `GET /api/consulta/<cep>`
2. Backend verifica cache (`db_consultas`), se ausente chama `brazilcep`, guarda resultado e tenta geocodificar via Nominatim; retorna dados (+ coords quando disponíveis)
3. Frontend atualiza KPIs, tabela e (se houver coords) mostra marcador no mapa

Pontos de atenção
- Persistência: hoje o cache é apenas em memória; para manter dados entre reinícios, usar SQLite, JSON ou outro armazenamento.
- Nominatim: respeitar rate limits; cachear resultados de geocodificação (implementado em memória).
- Segurança: Não exponha chaves nem dados sensíveis no frontend.
