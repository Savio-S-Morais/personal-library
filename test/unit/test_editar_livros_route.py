
import os
import unittest
from dotenv import load_dotenv
from unittest.mock import patch
from flask import g
from flask_login import UserMixin
from app import create_app

class UsuarioTeste(UserMixin):
    def __init__(self, role):
        self.id = "usuario_teste"
        self.role = role

    @property
    def is_admin(self):
        return self.role == "ADMIN"

class TestEditarLivrosRoutes(unittest.TestCase):

    def setUp(self):
        load_dotenv(".env.test", override=True)

        self.app = create_app()
        self.app.config["TESTING"] = True

        # Evita chamadas reais à API durante a renderização.
        self.patch_total = patch(
            "app.obter_total_livros",
            return_value=10
        )
        self.patch_opcoes = patch(
            "app.obter_opcoes_selecao",
            return_value=[]
        )

        self.patch_total.start()
        self.patch_opcoes.start()

        self.client = self.app.test_client()

        # Simula usuários autenticados nos testes.
        @self.app.before_request
        def set_test_user():
            usuario = self.app.config.get("TEST_USER")

            if usuario is not None:
                g._login_user = usuario

    def tearDown(self):
        self.patch_total.stop()
        self.patch_opcoes.stop()

    def autenticar_admin(self):
        self.app.config["TEST_USER"] = UsuarioTeste("ADMIN")

    def autenticar_usuario(self):
        self.app.config["TEST_USER"] = UsuarioTeste("USER")

    def obter_livro_mock(self):
        return {
            "id_livro": 10,
            "titulo": "One Piece",
            "anoPublicacao": 1997,
            "ISBN": "1234567890",
            "status": "Disponível",
            "autor": "Eiichiro Oda",
            "editora": "Panini",
            "acervo": "Pessoal",
            "categorias": ["Aventura", "Fantasia"]
        }

    def obter_opcoes_mock(self, aba):
        opcoes = {
            "Autor": ["Eiichiro Oda", "Clarice Lispector"],
            "Editora": ["Panini", "DarkSide"],
            "Acervo": ["Pessoal", "Comunitário"],
            "Categoria": ["Aventura", "Fantasia", "Suspense"]
        }

        return opcoes.get(aba, [])

    # GET

    @patch("app.routes.editar_livros.obter_livro_por_id")
    @patch("app.routes.editar_livros.obter_opcoes_selecao")
    def test_admin_acessa_formulario_edicao(
        self,
        mock_opcoes,
        mock_obter_livro
    ):
        self.autenticar_admin()

        mock_obter_livro.return_value = self.obter_livro_mock()
        mock_opcoes.side_effect = self.obter_opcoes_mock

        response = self.client.get("/editar/livro/10")

        self.assertEqual(response.status_code, 200)

        conteudo = response.get_data(as_text=True)

        self.assertIn("Editar Livro", conteudo)
        self.assertIn("One Piece", conteudo)
        self.assertIn("Eiichiro Oda", conteudo)

        mock_obter_livro.assert_called_once_with(10)

    @patch("app.routes.editar_livros.obter_livro_por_id")
    def test_livro_inexistente_redireciona_para_acervo(
        self,
        mock_obter_livro
    ):
        self.autenticar_admin()

        mock_obter_livro.return_value = None

        response = self.client.get("/editar/livro/999")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.headers["Location"],
            "/"
        )

    def test_usuario_comum_nao_acessa_edicao(self):
        self.autenticar_usuario()

        response = self.client.get("/editar/livro/10")

        self.assertEqual(response.status_code, 403)

    def test_visitante_e_redirecionado_para_login(self):
        response = self.client.get("/editar/livro/10")

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/login",
            response.headers["Location"]
        )

    # POST

    @patch("app.routes.editar_livros.atualizar_livro")
    @patch("app.routes.editar_livros.obter_livro_por_id")
    def test_admin_atualiza_livro_com_sucesso(
        self,
        mock_obter_livro,
        mock_atualizar_livro
    ):
        self.autenticar_admin()

        mock_obter_livro.return_value = self.obter_livro_mock()
        mock_atualizar_livro.return_value = (True, 10)

        dados = {
            "titulo": "One Piece - Volume 100",
            "anoPublicacao": "2025",
            "ISBN": "1234567890",
            "status": "Em leitura",
            "autor": "Eiichiro Oda",
            "editora": "Panini",
            "acervo": "Pessoal",
            "categoria[]": ["Aventura", "Fantasia"]
        }

        response = self.client.post(
            "/editar/livro/10",
            data=dados
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

        mock_atualizar_livro.assert_called_once_with(
            10,
            {
                "titulo": "One Piece - Volume 100",
                "anoPublicacao": "2025",
                "ISBN": "1234567890",
                "status": "Em leitura",
                "autor": "Eiichiro Oda",
                "editora": "Panini",
                "acervo": "Pessoal",
                "categorias": ["Aventura", "Fantasia"]
            }
        )

    @patch("app.routes.editar_livros.atualizar_livro")
    @patch("app.routes.editar_livros.obter_livro_por_id")
    @patch("app.routes.editar_livros.obter_opcoes_selecao")
    def test_admin_recebe_mensagem_quando_atualizacao_falha(
        self,
        mock_opcoes,
        mock_obter_livro,
        mock_atualizar_livro
    ):
        self.autenticar_admin()

        mock_obter_livro.return_value = self.obter_livro_mock()
        mock_opcoes.side_effect = self.obter_opcoes_mock

        mock_atualizar_livro.return_value = (
            False,
            "Status inválido"
        )

        dados = {
            "titulo": "One Piece",
            "anoPublicacao": "1997",
            "ISBN": "1234567890",
            "status": "Lido",
            "autor": "Eiichiro Oda",
            "editora": "Panini",
            "acervo": "Pessoal",
            "categoria[]": ["Aventura"]
        }

        response = self.client.post(
            "/editar/livro/10",
            data=dados
        )

        self.assertEqual(response.status_code, 200)

        conteudo = response.get_data(as_text=True)

        self.assertIn("Status inválido", conteudo)
        self.assertIn("One Piece", conteudo)

        mock_atualizar_livro.assert_called_once()

    @patch("app.routes.editar_livros.obter_livro_por_id")
    def test_admin_nao_atualiza_livro_inexistente(
        self,
        mock_obter_livro
    ):
        self.autenticar_admin()

        mock_obter_livro.return_value = None

        response = self.client.post(
            "/editar/livro/999",
            data={"titulo": "Livro inexistente"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_usuario_comum_nao_pode_atualizar_livro(self):
        self.autenticar_usuario()

        response = self.client.post(
            "/editar/livro/10",
            data={"titulo": "Tentativa de edição"}
        )

        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
