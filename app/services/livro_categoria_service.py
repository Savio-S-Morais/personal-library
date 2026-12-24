from app.services.api_planilhas import verificar_planilha_de_trabalho

def vincular_livro_categoria(id_livro, id_categoria):
    try:
        sheet = verificar_planilha_de_trabalho("LivroCategoria")
        row = [id_livro, id_categoria]
        sheet.append_row(row)
        return True
    except Exception as e:
        print(f"Erro ao vincular categorias: {e}")
        return False
    
def atualizar_vinculos_categorias(id_livro, categorias):
    try:
        sheet = verificar_planilha_de_trabalho("LivroCategoria")
        registros = sheet.get_all_records()

        # Remove categorias repetidas, preservando a ordem.
        categorias = list(dict.fromkeys(
            str(categoria).strip()
            for categoria in categorias
            if str(categoria).strip()
        ))

        # Localiza os vínculos atuais do livro.
        vinculos = []

        for linha, registro in enumerate(registros, start=2):
            if str(registro.get("id_livro", "")).strip() == str(id_livro).strip():
                vinculos.append(linha)

        quantidade_existente = len(vinculos)
        quantidade_nova = len(categorias)

        quantidade_atualizar = min(
            quantidade_existente,
            quantidade_nova
        )

        # Atualiza os vínculos que serão mantidos.
        atualizacoes = []

        for i in range(quantidade_atualizar):
            linha = vinculos[i]

            atualizacoes.append({
                "range": f"A{linha}:B{linha}",
                "values": [[id_livro, categorias[i]]]
            })

        if atualizacoes:
            sheet.batch_update(atualizacoes)

        # Remove vínculos excedentes.
        linhas_remover = vinculos[quantidade_nova:]

        if linhas_remover:
            intervalos = [
                f"A{linha}:B{linha}"
                for linha in linhas_remover
            ]

            sheet.batch_clear(intervalos)

        # Insere categorias novas.
        categorias_novas = categorias[quantidade_existente:]

        if categorias_novas:
            novas_linhas = [
                [id_livro, categoria]
                for categoria in categorias_novas
            ]

            sheet.append_rows(novas_linhas)

        return True

    except Exception as erro:
        print(f"Erro ao atualizar vínculos das categorias: {erro}")
        return False