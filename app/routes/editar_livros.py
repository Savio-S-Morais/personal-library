from flask import Blueprint, render_template, request, flash, redirect, url_for
from datetime import datetime
from app.services.livro_service import obter_todos_os_livros, obter_livro_por_id, atualizar_livro, obter_opcoes_selecao
from app.utils.decorators import admin_required

editar_livros_bp = Blueprint(
    "editar_livros",
    __name__,
    template_folder="templates"
)

@editar_livros_bp.route("/editar/livro/<int:id_livro>", methods=["GET", "POST"])
@admin_required
def editar_livro(id_livro):

    livro = obter_livro_por_id(id_livro)

    if not livro:
        flash("Livro não encontrado.", "danger")
        return redirect(url_for("main.home"))

    if request.method == "POST":

        dados = request.form.to_dict()

        # Recupera as categorias selecionadas.
        dados["categorias"] = request.form.getlist("categoria[]")
        # Remove o campo original para evitar duplicidade
        dados.pop("categoria[]", None)

        sucesso, mensagem = atualizar_livro(id_livro, dados)

        if sucesso:
            flash("Livro atualizado com sucesso!", "success")
            return redirect(url_for("main.home"))

        flash(mensagem, "danger")

        # Mantém os dados enviados caso ocorra algum erro.
        livro.update(dados)

    return render_template(
        "cadastrar/forms_livro.html",
        tipo="livro",
        modo_edicao=True,
        livro=livro,
        categorias_selecionadas=livro.get("categorias", []),
        autores=obter_opcoes_selecao("Autor"),
        editoras=obter_opcoes_selecao("Editora"),
        acervos=obter_opcoes_selecao("Acervo"),
        categorias=obter_opcoes_selecao("Categoria"),
        ano_atual=datetime.now().year
    )
