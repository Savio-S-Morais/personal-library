import os
from dotenv import load_dotenv
import unittest
from unittest.mock import patch, MagicMock
from app.services.livro_categoria_service import vincular_livro_categoria, atualizar_vinculos_categorias
from app.services import livro_categoria_service

class TestLivroCategoriaService(unittest.TestCase):
    def setUp(self):
        load_dotenv(".env.test", override=True)
        
        self.env = patch.dict(
            os.environ,
            {
                "GOOGLE_SHEETS_CREDENTIALS_PATH": os.environ.get('GOOGLE_SHEETS_CREDENTIALS_PATH'),
                "SPREADSHEET_ID": os.environ.get('SPREADSHEET_ID'),
                "SECRET_KEY": os.environ.get('SECRET_KEY')
            }
        )
        self.env.start()
        
        self.mock_verificar_planilha_de_trabalho = patch('app.services.livro_categoria_service.verificar_planilha_de_trabalho')
        self.mock_sheet = MagicMock()
        self.mock_verificar_planilha_de_trabalho.return_value = self.mock_sheet
        
    def tearDown(self):
        patch.stopall() 
        self.env.stop()   
    
    def test_vincular_livro_categoria(self):
        with patch.object(livro_categoria_service, 'verificar_planilha_de_trabalho') as mock_method:
            mock_method.return_value = self.mock_sheet
            id_livro = 10
            id_categoria = 5
            sucesso = vincular_livro_categoria(id_livro, id_categoria)
            self.assertTrue(sucesso)
            self.mock_sheet.append_row.assert_called()
        
        self.mock_sheet.append_row.assert_called_with([id_livro, id_categoria])
        
    def test_vincular_multiplas_categorias(self):
        with patch.object(livro_categoria_service, 'verificar_planilha_de_trabalho') as mock_method:                    
            mock_method.return_value = self.mock_sheet      
            id_livro = 10
            categorias = [1,2,3]
        
            for categoria in categorias:
                vincular_livro_categoria(id_livro, categoria)
            
        self.assertEqual(self.mock_sheet.append_row.call_count, 3)
        self.mock_sheet.append_row.assert_called_with([10,3])
        
    
    def test_atualizar_vinculos_existentes(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"},
                {"id_livro": 10, "id_categoria": "Fantasia"}
            ]

            sucesso = atualizar_vinculos_categorias(
                10, ["Suspense", "Ficção"]
            )

        self.assertTrue(sucesso)
        self.mock_sheet.batch_update.assert_called_once_with([
            {
                "range": "A2:B2",
                "values": [[10, "Suspense"]]
            },
            {
                "range": "A3:B3",
                "values": [[10, "Ficção"]]
            }
        ])
        self.mock_sheet.batch_clear.assert_not_called()
        self.mock_sheet.append_rows.assert_not_called()

    def test_adicionar_novas_categorias(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"}
            ]

            sucesso = atualizar_vinculos_categorias(
                10, ["Fantasia", "Suspense", "Ficção"]
            )

        self.assertTrue(sucesso)

        self.mock_sheet.batch_update.assert_called_once_with([
            {
                "range": "A2:B2",
                "values": [[10, "Fantasia"]]
            }
        ])

        self.mock_sheet.append_rows.assert_called_once_with([
            [10, "Suspense"],
            [10, "Ficção"]
        ])

        self.mock_sheet.batch_clear.assert_not_called()

    def test_remover_categorias_excedentes(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"},
                {"id_livro": 10, "id_categoria": "Fantasia"},
                {"id_livro": 10, "id_categoria": "Suspense"}
            ]

            sucesso = atualizar_vinculos_categorias(
                10, ["Ficção"]
            )

        self.assertTrue(sucesso)

        self.mock_sheet.batch_update.assert_called_once_with([
            {
                "range": "A2:B2",
                "values": [[10, "Ficção"]]
            }
        ])

        self.mock_sheet.batch_clear.assert_called_once_with([
            "A3:B3",
            "A4:B4"
        ])

        self.mock_sheet.append_rows.assert_not_called()

    def test_remover_todas_as_categorias(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"},
                {"id_livro": 10, "id_categoria": "Fantasia"}
            ]

            sucesso = atualizar_vinculos_categorias(10, [])

        self.assertTrue(sucesso)

        self.mock_sheet.batch_clear.assert_called_once_with([
            "A2:B2",
            "A3:B3"
        ])

        self.mock_sheet.batch_update.assert_not_called()
        self.mock_sheet.append_rows.assert_not_called()

    def test_adicionar_categorias_sem_vinculos_anteriores(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = []

            sucesso = atualizar_vinculos_categorias(
                10, ["Romance", "Fantasia"]
            )

        self.assertTrue(sucesso)

        self.mock_sheet.append_rows.assert_called_once_with([
            [10, "Romance"],
            [10, "Fantasia"]
        ])

        self.mock_sheet.batch_update.assert_not_called()
        self.mock_sheet.batch_clear.assert_not_called()

    def test_ignorar_categorias_repetidas(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = []

            sucesso = atualizar_vinculos_categorias(
                10, ["Romance", "Fantasia", "Romance"]
            )

        self.assertTrue(sucesso)

        self.mock_sheet.append_rows.assert_called_once_with([
            [10, "Romance"],
            [10, "Fantasia"]
        ])

    def test_ignorar_categorias_vazias(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = []

            sucesso = atualizar_vinculos_categorias(
                10, ["Romance", "", "   ", "Fantasia"]
            )

        self.assertTrue(sucesso)

        self.mock_sheet.append_rows.assert_called_once_with([
            [10, "Romance"],
            [10, "Fantasia"]
        ])

    def test_erro_ao_consultar_planilha(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            side_effect=Exception("Erro de conexão")
        ):
            sucesso = atualizar_vinculos_categorias(
                10, ["Romance"]
            )

        self.assertFalse(sucesso)

    def test_erro_ao_atualizar_vinculos(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"}
            ]

            self.mock_sheet.batch_update.side_effect = Exception(
                "Erro ao atualizar"
            )

            sucesso = atualizar_vinculos_categorias(
                10, ["Fantasia"]
            )

        self.assertFalse(sucesso)

    def test_erro_ao_remover_vinculos(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = [
                {"id_livro": 10, "id_categoria": "Romance"},
                {"id_livro": 10, "id_categoria": "Fantasia"}
            ]

            self.mock_sheet.batch_clear.side_effect = Exception(
                "Erro ao remover"
            )

            sucesso = atualizar_vinculos_categorias(
                10, ["Suspense"]
            )

        self.assertFalse(sucesso)

    def test_erro_ao_inserir_novos_vinculos(self):
        with patch.object(
            livro_categoria_service,
            'verificar_planilha_de_trabalho',
            return_value=self.mock_sheet
        ):
            self.mock_sheet.get_all_records.return_value = []

            self.mock_sheet.append_rows.side_effect = Exception(
                "Erro ao inserir"
            )

            sucesso = atualizar_vinculos_categorias(
                10, ["Romance"]
            )

        self.assertFalse(sucesso)
