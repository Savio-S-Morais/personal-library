
import pytest

from flask import Flask, Blueprint, g
from flask_login import LoginManager, UserMixin
from werkzeug.exceptions import Forbidden

from app.utils.decorators import admin_required


class UsuarioTeste(UserMixin):
    def __init__(self, role):
        self.id = "usuario_teste"
        self.role = role

    @property
    def is_admin(self):
        return self.role == "ADMIN"


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY="test-secret",
        TESTING=True
    )

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "test.login"
    
    @login_manager.user_loader
    def load_user(user_id):
       usuario = app.config.get("TEST_USER")
       if usuario is not None and usuario.id == user_id:
           return usuario
       return None

    bp = Blueprint("test", __name__)
    
    @bp.route("/login")
    def login():
        return "Página de login", 200

    @bp.route("/admin")
    @admin_required
    def admin_route():
        return "Acesso autorizado", 200
    

    app.register_blueprint(bp)

    # Permite simular usuários autenticados nos testes.
    @app.before_request
    def set_test_user():
        usuario = app.config.get("TEST_USER")

        if usuario is not None:
            g._login_user = usuario

    return app


def test_admin_pode_acessar_rota(app):
    app.config["TEST_USER"] = UsuarioTeste("ADMIN")

    response = app.test_client().get("/admin")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == "Acesso autorizado"


def test_usuario_comum_recebe_403(app):
    app.config["TEST_USER"] = UsuarioTeste("USER")

    response = app.test_client().get("/admin")

    assert response.status_code == 403


def test_visitante_e_redirecionado_para_login(app):
    response = app.test_client().get("/admin")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
