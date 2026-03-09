from flask import Flask, request, jsonify, render_template, Response #pip install flask, eu importei os módulos necessários do Flask para criar a aplicação web, lidar com requisições, retornar respostas JSON, renderizar templates HTML e gerar respostas customizadas (como arquivos CSV).
from flask_cors import CORS #pip install flask-cors, eu importei para lidar com CORS e permitir chamadas do Live Server (porta 5500) para as rotas /api/*.
import brazilcep #pip install brazilcep, eu importei a biblioteca para facilitar as consultas de CEPs e tratamento de erros específicos.
from brazilcep import exceptions #eu importei as exceptions para lidar com erros específicos relacionados à consulta de CEPs, como CEP não encontrado ou formato inválido.
import csv #eu importei para gerar arquivos CSV a partir dos dados armazenados, permitindo exportação de relatórios estruturados.
import io #eu importei para criar um buffer de memória para o arquivo CSV gerado, facilitando a exportação sem a necessidade de criar arquivos temporários no disco.
from collections import Counter #eu importei para realizar contagens e análises estatísticas, como identificar o estado mais buscado e criar rankings de estados com base nas consultas realizadas.
import requests

app = Flask(__name__)
# Permite chamadas XHR do Live Server (porta 5500) para as rotas /api/*
CORS(app, resources={r"/api/*": {"origins": ["http://127.0.0.1:5500", "http://localhost:5500"]}})



# Persistência em Estrutura de Dados (Dicionário/Mapa)
# Formato: { 'cep': {'dados': {...}, 'consultas': int} }
db_consultas = {}
import copy
from datetime import datetime

# Histórico para desfazer (stack de snapshots)
HIST_MAX = 10
db_history = []  # cada item: {"timestamp": "...", "db": {...}}

def salvar_snapshot(acao: str):
    """Guarda uma cópia do db_consultas antes de alterações destrutivas."""
    db_history.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "acao": acao,
        "db": copy.deepcopy(db_consultas)
    })
    # limita o tamanho do histórico
    if len(db_history) > HIST_MAX:
        db_history.pop(0)


def geocode_address_string(q: str):
    """Consulta Nominatim (OpenStreetMap) para obter lat/lon a partir de uma string de endereço.
    Retorna {'lat': float, 'lon': float} ou None em caso de falha.
    Atenção: para uso em produção, respeitar a política de uso do Nominatim e cachear resultados.
    """
    try:
        url = 'https://nominatim.openstreetmap.org/search'
        headers = {
            'User-Agent': 'BrasilCEP-Dashboard/1.0 (dev)'
        }
        params = {'q': q, 'format': 'json', 'limit': 1}
        resp = requests.get(url, params=params, headers=headers, timeout=6)
        resp.raise_for_status()
        arr = resp.json()
        if not arr:
            return None
        return {'lat': float(arr[0]['lat']), 'lon': float(arr[0]['lon'])}
    except Exception:
        return None

@app.route('/')
def dashboard():
    """Renderiza o Dashboard Simples em HTML/CSS."""
    return render_template('index.html')

@app.route('/api/consulta/<cep>', methods=['GET'])
def consultar_cep(cep):
    """API Própria: Endpoint que retorna dados processados em JSON e alimenta a base."""
    # Normaliza o CEP para chave consistente (somente dígitos)
    import re
    cep_limpo = re.sub(r"\D", "", cep)

    # 1. Busca: Tenta encontrar no banco de dados local primeiro (Busca por hash do CEP limpo)
    if cep_limpo in db_consultas:
        db_consultas[cep_limpo]['consultas'] += 1
        return jsonify({"fonte": "cache_local", "dados": db_consultas[cep_limpo]['dados'], "coords": db_consultas[cep_limpo].get('coords')}), 200

    # 2. Busca Externa via BrazilCEP se não existir localmente
    try:
        endereco = brazilcep.get_address_from_cep(cep)

        # Armazena os dados no nosso dicionário usando CEP limpo como chave
        # O objeto `endereco` contém: district, cep, city, street, uf, complement
        db_consultas[cep_limpo] = {
            'dados': endereco,
            'consultas': 1
        }

        # Tenta geocodificar (Nominatim) e salvar coords em cache
        try:
            q = f"{endereco.get('street','')} {endereco.get('district','')} {endereco.get('city','')} {endereco.get('uf','')} Brasil"
            coords = geocode_address_string(q)
            if coords:
                db_consultas[cep_limpo]['coords'] = coords
        except Exception:
            coords = None

        return jsonify({"fonte": "brazilcep_api", "dados": endereco, "coords": db_consultas[cep_limpo].get('coords')}), 200

    except exceptions.CEPNotFound:
        return jsonify({"erro": "CEP não encontrado"}), 404
    except exceptions.InvalidCEP:
        return jsonify({"erro": "Formato de CEP inválido"}), 400
    except exceptions.BrazilCEPException as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/estatisticas', methods=['GET'])
def estatisticas():
    """Realiza cálculos estatísticos e análises avançadas."""
    if not db_consultas:
        return jsonify({"mensagem": "Nenhum dado para analisar ainda."}), 200

    total_consultas = sum(item['consultas'] for item in db_consultas.values())
    
    # Filtragem e Agrupamento por Estado (UF)
    ufs = [item['dados']['uf'] for item in db_consultas.values()]
    ranking_ufs = Counter(ufs)
    
    # Identificação de Máximos e Mínimos
    estado_mais_buscado = max(ranking_ufs, key=ranking_ufs.get) if ranking_ufs else None
    
    # Estatísticas
    media_consultas_por_cep = total_consultas / len(db_consultas)

    analise = {
        "total_ceps_unicos": len(db_consultas),
        "total_consultas_realizadas": total_consultas,
        "media_buscas_por_cep": round(media_consultas_por_cep, 2),
        "estado_mais_buscado": estado_mais_buscado,
        "ranking_estados": dict(ranking_ufs)
    }
    
    return jsonify(analise), 200

@app.route('/api/ceps', methods=['GET'])
def listar_ceps():
    """Retorna a lista de CEPs armazenados com seus dados e contadores."""
    items = []
    for cep_key, info in db_consultas.items():
        dados = info.get('dados', {}) or {}
        items.append({
            'cep_key': cep_key,
            'cep': dados.get('cep', cep_key),
            'street': dados.get('street') if isinstance(dados.get('street'), str) else dados.get('street'),
            'district': dados.get('district'),
            'city': dados.get('city'),
            'uf': dados.get('uf'),
            'consultas': info.get('consultas', 0),
            'coords': info.get('coords')
        })

    # Ordena por número de consultas (decrescente)
    items.sort(key=lambda x: x.get('consultas', 0), reverse=True)
    return jsonify({'items': items}), 200
@app.route('/api/geocode/<cep>', methods=['GET'])
def geocode_cep(cep):
    """Força a geocodificação para um CEP já existente na base e retorna coords (ou usa cache)."""
    cep_key = re.sub(r"\D", "", cep)
    if cep_key not in db_consultas:
        return jsonify({'erro': 'CEP não encontrado na base.'}), 404

    # Retorna coords em cache se existir
    if 'coords' in db_consultas[cep_key]:
        return jsonify(db_consultas[cep_key]['coords']), 200

    dados = db_consultas[cep_key].get('dados', {}) or {}
    q = f"{dados.get('street','')} {dados.get('district','')} {dados.get('city','')} {dados.get('uf','')} Brasil"
    coords = geocode_address_string(q)
    if not coords:
        return jsonify({'erro': 'Não foi possível geocodar este endereço.'}), 500

    db_consultas[cep_key]['coords'] = coords
    return jsonify(coords), 200
@app.route('/api/undo', methods=['POST'])
def undo():
    global db_consultas
    if not db_history:
        return jsonify({"mensagem": "Não há backup para recuperar."}), 200

    ultimo = db_history.pop()
    db_consultas = ultimo["db"]
    return jsonify({
        "mensagem": "Recuperação realizada com sucesso.",
        "restaurado_de": ultimo["timestamp"],
        "acao": ultimo["acao"]
    }), 200
@app.route('/api/reset', methods=['POST'])
def reset_geral():
    salvar_snapshot("reset_geral")
    db_consultas.clear()
    return jsonify({"mensagem": "Base resetada: todos os CEPs e contadores foram apagados."}), 200
    
import re

@app.route('/api/cep/<cep>', methods=['DELETE'])
def remover_cep(cep):
    cep_limpo = re.sub(r"\D", "", cep)
    if cep_limpo not in db_consultas:
        return jsonify({"erro": "CEP não encontrado na base."}), 404

    salvar_snapshot(f"remover_cep:{cep_limpo}")
    removido = db_consultas.pop(cep_limpo)
    return jsonify({"mensagem": "CEP removido com sucesso.", "cep": cep_limpo, "removido": removido}), 200

@app.route('/api/reset_rank', methods=['POST'])
def reset_rank():
    if not db_consultas:
        return jsonify({"mensagem": "Base vazia. Nada para resetar."}), 200

    salvar_snapshot("reset_rank")
    for cep, info in db_consultas.items():
        info["consultas"] = 0

    return jsonify({"mensagem": "Ranking/contadores resetados (consultas zeradas) sem apagar os CEPs."}), 200

@app.route('/api/exportar', methods=['GET'])
def exportar_csv():
    """Gera um Arquivo Exportado (CSV) com os dados estruturados."""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Cabeçalho
    writer.writerow(['CEP', 'Logradouro', 'Bairro', 'Cidade', 'UF', 'Total Consultas'])
    
    # Filtragem condicional opcional (ex: /api/exportar?uf=SP)
    uf_filtro = request.args.get('uf')
    
    for cep, info in db_consultas.items():
        dados = info['dados']
        if uf_filtro and dados['uf'].upper() != uf_filtro.upper():
            continue # Pula se não bater com o filtro
            
        writer.writerow([
            dados['cep'], dados['street'], dados['district'],
            dados['city'], dados['uf'], info['consultas']
        ])
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=relatorio_ceps.csv"}
    )
if __name__ == "__main__":
    app.run(debug=True, host = "127.0.0.1",port=5000)
