from datetime import datetime
from functools import lru_cache # Adiciona cache para evitar chamadas repetitivas à API
from app.services.api_planilhas import verificar_planilha_de_trabalho
from app.services.livro_categoria_service import vincular_livro_categoria, atualizar_vinculos_categorias
from app.services.capa_cache_service import carregar_cache, obter_aba_cache
from app.services.capa_service import obter_capa

@lru_cache(maxsize=128)
def obter_opcoes_selecao(aba_nome):
    # Busca dados e armazena em cache até que o cache seja limpo manualmente
    sheet = verificar_planilha_de_trabalho(aba_nome)
    registros = sheet.get_all_records()
    if not registros:
        return []
    
    # Pega a chave da segunda coluna dinamicamente
    coluna_nome = list(registros[0].keys())[1]
    return [r[coluna_nome] for r in registros]

def limpar_cache_opcoes():
    # Chame esta função quando adicionar um novo autor/editora/acervo
    obter_opcoes_selecao.cache_clear()
    
def validar_dados_livro(dados):
    status_permitidos = [
        "Disponível",
        "Em leitura",
        "Emprestado",
        "Desaparecido"
    ]

    if dados.get("status") not in status_permitidos:
        return False, "Status inválido"

    try:
        ano = int(dados.get("anoPublicacao"))
        ano_atual = datetime.now().year

        if ano < 0:
            return False, "O ano não pode ser negativo"

        if ano > ano_atual:
            return False, f"O ano não pode ser maior que {ano_atual}"

    except (ValueError, TypeError):
        return False, "O ano deve ser um número válido"

    campos_obrigatorios = [
        "titulo",
        "autor",
        "editora",
        "acervo"
    ]

    for campo in campos_obrigatorios:
        if not str(dados.get(campo, "")).strip():
            return False, f"O campo {campo} é obrigatório"

    return True, ano
    
def obter_livro_por_id(id_livro):
    sheet = verificar_planilha_de_trabalho("Livro")
    registros = sheet.get_all_records()

    livro_encontrado = None

    for livro in registros:
        if str(livro.get("id_livro", "")).strip() == str(id_livro).strip():
            livro_encontrado = livro
            break

    if not livro_encontrado:
        return None

    # Recupera as categorias vinculadas ao livro.
    sheet_categorias = verificar_planilha_de_trabalho("LivroCategoria")
    vinculos = sheet_categorias.get_all_records()

    livro_encontrado["categorias"] = [
        vinculo.get("id_categoria")
        for vinculo in vinculos
        if str(vinculo.get("id_livro", "")).strip() == str(id_livro).strip()
    ]

    return livro_encontrado


def adicionar_livro(dados):
    sheet = verificar_planilha_de_trabalho("Livro")
    registros = sheet.get_all_records()   
    
    status_permitidos = ["Disponível", "Em leitura", "Emprestado", "Desaparecido"]
    if dados['status'] not in status_permitidos:
        return False, "Status inválido"
    
    try:
        ano = int(dados['anoPublicacao'])
        ano_atual = datetime.now().year
        if ano < 0:
            return False, "O ano não pode ser negativo"
        if ano > ano_atual:
            return False, f"O ano não pode ser maior que {ano_atual}"
    except (ValueError, TypeError):
        return False, "O ano deve ser um número válido"  
    
     
    if not registros:
        novo_id = 1
    else:
        id = [int(r.get('id_livro', 0)) for r in registros if str(r.get('id_livro', 0)).isdigit()]
        novo_id = max(id) + 1 if id else 1
    
    novo_registro = [
        novo_id, dados['titulo'], ano, dados['ISBN'], dados['status'], dados['autor'], dados['editora'], dados['acervo']
    ]
    sheet.append_row(novo_registro)
    
    # Vincular categorias
    erros = []
    for id_categoria in dados.get("categorias", []):
        if not vincular_livro_categoria(novo_id, id_categoria):
            erros.append(id_categoria)

    if erros:
        return False, f"Erro ao vincular categorias: {', '.join(map(str, erros))}"
      
    return True, novo_id

def atualizar_livro(id_livro, dados):
    sucesso, resultado = validar_dados_livro(dados)

    if not sucesso:
        return False, resultado

    ano = resultado

    # Localiza o livro e sua linha na planilha
    sheet = verificar_planilha_de_trabalho("Livro")
    registros = sheet.get_all_records()

    numero_linha = None

    for linha, livro in enumerate(registros, start=2):
        if str(livro.get("id_livro", "")).strip() == str(id_livro).strip():
            numero_linha = linha
            break

    if numero_linha is None:
        return False, "Livro não encontrado"

    # Prepara o registro atualizado
    novo_registro = [
        int(id_livro),
        dados["titulo"].strip(),
        ano,
        dados.get("ISBN", "").strip(),
        dados["status"],
        dados["autor"],
        dados["editora"],
        dados["acervo"]
    ]

    try:
        sheet.update(
            range_name=f"A{numero_linha}:H{numero_linha}",
            values=[novo_registro]
        )

        categorias = dados.get("categorias", [])

        sucesso_categorias = atualizar_vinculos_categorias(
            id_livro,
            categorias
        )

        if not sucesso_categorias:
            return False, "Livro atualizado, mas houve erro ao atualizar as categorias"

        return True, id_livro

    except Exception as erro:
        print(f"Erro ao atualizar livro: {erro}")
        return False, "Não foi possível atualizar o livro"

def obter_todos_os_livros():
    aba_livro = verificar_planilha_de_trabalho("Livro")
    aba_LivroCategoria = verificar_planilha_de_trabalho("LivroCategoria")
    
    livros = aba_livro.get_all_records()
    vinculos = aba_LivroCategoria.get_all_records()
    
    aba_cache = obter_aba_cache()
    cache_capas = carregar_cache(aba_cache)
    
    if not livros:
        return []
    
    mapa_categorias = {}
    for v in vinculos:
        id_l = v.get('id_livro')
        id_c = v.get('id_categoria')
        if id_l:
            if id_l not in mapa_categorias:
                mapa_categorias[id_l] = []
            mapa_categorias[id_l].append(id_c)
            
    for livro in livros:
        id_livro = livro.get('id_livro')
        isbn = livro.get("ISBN", "")
        livro['categorias'] = mapa_categorias.get(id_livro, [])
        
        is_manga = any(
            str(categoria).strip().casefold() == "mangá"
            for categoria in livro["categorias"]
        )
        
        livro['url_capa'] = obter_capa(
            isbn,
            cache_capas,
            aba_cache,
            titulo=livro.get("titulo"),
            is_manga=is_manga
        )
                
    return livros

def obter_total_livros():
    sheet = verificar_planilha_de_trabalho("Livro")
    ids = sheet.col_values(1)
    
    return max(0, len(ids) - 1)