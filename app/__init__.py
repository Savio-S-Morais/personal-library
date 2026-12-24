import os
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_login import LoginManager
from app.models.usuario import Usuario
from app.services.user_service import buscar_usuario_por_nome
from app.services.livro_service import obter_opcoes_selecao, obter_total_livros

def create_app():
    if os.getenv("FLASK_ENV") == "development":
        load_dotenv(".env.development")
    
    from .routes.main import main_bp
    from .routes.api import api_bp
    from .routes.cadastrar import cadastrar_bp
    from .routes.autorizacao import auth_bp
    from .routes.editar_livros import editar_livros_bp
    
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
    
    @app.context_processor
    def inject_acervos():        
        total = obter_total_livros()
        meta = 1000
        progresso = (total/meta) * 100
        
        return dict(
                acervos_lista=obter_opcoes_selecao("Acervo"),
                total=total,
                progresso=progresso
            )

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html"), 403
    
    @app.errorhandler(429)
    def api_error(error):
        return render_template("errors/500.html"), 429
    
    @app.errorhandler(500)
    def internal_server_error(error):
        return render_template("errors/500.html"), 500
        
    @login_manager.user_loader
    def load_user(username):
        user_data = buscar_usuario_por_nome(username)
        if user_data:
            return Usuario(
                    id=user_data['username'],
                    nome=user_data['username'],
                    role=user_data.get('role', 'USER').strip().upper()
                )
        return None
        
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(cadastrar_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(editar_livros_bp)

    return app