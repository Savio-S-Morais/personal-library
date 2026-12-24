import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
from app.services.livro_service import adicionar_livro, obter_opcoes_selecao, limpar_cache_opcoes, obter_livro_por_id, atualizar_livro

class TestLivroService(unittest.TestCase):
    def setUp(self):
        from app import create_app
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['LOGIN_DISABLED'] = True
        self.client = self.app.test_client()
        limpar_cache_opcoes()
        
    def tearDown(self):
        limpar_cache_opcoes()        
    
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_obter_opcoes_selecao_autor(self, mock_verificar_planilha_de_trabalho):
        mock_sheet = MagicMock()
        mock_sheet.get_all_records.return_value = [
            {'id_autor': 1, 'nomeAutor': 'Eichiro Oda'},
            {'id_autor': 2, 'nomeAutor': 'Clarice Lispector'}
        ]
        mock_verificar_planilha_de_trabalho.return_value = mock_sheet
        
        opcoes = obter_opcoes_selecao("Autor")
        
        self.assertEqual(opcoes, ['Eichiro Oda', 'Clarice Lispector'])
        mock_verificar_planilha_de_trabalho.assert_called_with("Autor")
        
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_obter_opcoes_selecao_editora(self, mock_verificar_planilha_de_trabalho):
        mock_sheet = MagicMock()
        mock_sheet.get_all_records.return_value = [
            {'id_editora': 1, 'nomeEditora': 'Panini'},
            {'id_editora': 2, 'nomeEditora': 'DarkSide'}
        ]
        mock_verificar_planilha_de_trabalho.return_value = mock_sheet
        
        opcoes = obter_opcoes_selecao("Editora")
        
        self.assertEqual(opcoes, ['Panini', 'DarkSide'])
        mock_verificar_planilha_de_trabalho.assert_called_with("Editora")
        
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_obter_opcoes_selecao_acervo(self, mock_verificar_planilha_de_trabalho):
        mock_sheet = MagicMock()
        mock_sheet.get_all_records.return_value = [
            {'id_acervo': 1, 'nomeAcervo': 'Acervo Pessoal'},
            {'id_acervo': 2, 'nomeAcervo': 'Acervo Publico'}
        ]
        mock_verificar_planilha_de_trabalho.return_value = mock_sheet
        
        opcoes = obter_opcoes_selecao("Acervo")
        
        self.assertEqual(opcoes, ['Acervo Pessoal', 'Acervo Publico'])
        mock_verificar_planilha_de_trabalho.assert_called_with("Acervo")    
    
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_adicionar_livro_com_status_invalido(self, mock_verificar_planilha_de_trabalho)  :
        dados = {'status': 'Lido', 'anoPublicacao': '2026'}
        sucesso, mensagem = adicionar_livro(dados)
        self.assertFalse(sucesso)
        self.assertEqual(mensagem, "Status inválido")
        
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_adicionar_livro_ano_negativo(self, mock_verificar_planilha_de_trabalho):
        dados = {'anoPublicacao': '-1990', 'status': 'Disponível'}
        sucesso, mensagem = adicionar_livro(dados)
        self.assertFalse(sucesso)
        self.assertEqual(mensagem, "O ano não pode ser negativo")
    
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_adicionar_livro_ano_futuro(self, mock_verificar_planilha_de_trabalho):
        ano_atual = datetime.now().year
        dados = {'anoPublicacao': '5200', 'status': 'Disponível'}
        sucesso, mensagem = adicionar_livro(dados)
        self.assertFalse(sucesso)
        self.assertEqual(f"O ano não pode ser maior que {ano_atual}", mensagem)
        
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_adicionar_livro_sucesso(self, mock_verificar_planilha_de_trabalho):
        mock_sheet = MagicMock()
        dados_mock = [
            {'id_livro': 1, 'titulo': 'One Piece'}
        ]     
        mock_sheet.get_all_records.return_value = dados_mock
        mock_verificar_planilha_de_trabalho.return_value = mock_sheet
        
        dados = {
            'titulo': 'One Piece vol. 100', 'anoPublicacao': '2025', 'ISBN': '123',
            'status': 'Disponível', 'autor': 'Eichiro Oda', 'editora': 'Panini', 'acervo': 'Acervo Pessoal'
        }
        
        sucesso, novo_id = adicionar_livro(dados)
        
        self.assertTrue(sucesso)
        self.assertEqual(novo_id, 2)
        mock_sheet.append_row.assert_called()
        
    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_atualizar_livro_sucesso(self, mock_verificar):
        mock_sheet = MagicMock()
        mock_sheet.get_all_records.return_value = [
            {
                'id_livro': 1,
                'titulo': 'One Piece',
                'anoPublicacao': 1997,
                'ISBN': '123',
                'status': 'Disponível',
                'autor': 'Eiichiro Oda',
                'editora': 'Panini',
                'acervo': 'Pessoal'
            }
        ]

        mock_verificar.return_value = mock_sheet

        dados = {
            'titulo': 'One Piece - Volume 100',
            'anoPublicacao': '2025',
            'ISBN': '1234567890',
            'status': 'Em leitura',
            'autor': 'Eiichiro Oda',
            'editora': 'Panini',
            'acervo': 'Pessoal',
            'categorias': []
        }

        with patch(
            'app.services.livro_service.atualizar_vinculos_categorias',
            return_value=True
        ):
            sucesso, resultado = atualizar_livro(1, dados)

        self.assertTrue(sucesso)
        self.assertEqual(resultado, 1)

        mock_sheet.update.assert_called_once_with(
            range_name="A2:H2",
            values=[[
                1,
                'One Piece - Volume 100',
                2025,
                '1234567890',
                'Em leitura',
                'Eiichiro Oda',
                'Panini',
                'Pessoal'
            ]]
        )


    @patch('app.services.livro_service.verificar_planilha_de_trabalho')
    def test_atualizar_livro_inexistente(self, mock_verificar):
        mock_sheet = MagicMock()
        mock_sheet.get_all_records.return_value = []

        mock_verificar.return_value = mock_sheet

        dados = {
            'titulo': 'Livro inexistente',
            'anoPublicacao': '2025',
            'status': 'Disponível',
            'autor': 'Autor',
            'editora': 'Editora',
            'acervo': 'Pessoal',
            'categorias': []
        }

        sucesso, mensagem = atualizar_livro(99, dados)

        self.assertFalse(sucesso)
        self.assertEqual(mensagem, "Livro não encontrado")

        mock_sheet.update.assert_not_called()


    def test_atualizar_livro_com_status_invalido(self):
        dados = {
            'titulo': 'Livro',
            'anoPublicacao': '2025',
            'status': 'Lido',
            'autor': 'Autor',
            'editora': 'Editora',
            'acervo': 'Pessoal'
        }

        sucesso, mensagem = atualizar_livro(1, dados)

        self.assertFalse(sucesso)
        self.assertEqual(mensagem, "Status inválido")


    def test_atualizar_livro_com_ano_invalido(self):
        dados = {
            'titulo': 'Livro',
            'anoPublicacao': '-10',
            'status': 'Disponível',
            'autor': 'Autor',
            'editora': 'Editora',
            'acervo': 'Pessoal'
        }

        sucesso, mensagem = atualizar_livro(1, dados)

        self.assertFalse(sucesso)
        self.assertEqual(mensagem, "O ano não pode ser negativo")
