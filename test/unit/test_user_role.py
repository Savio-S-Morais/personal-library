from app.models.usuario import Usuario

def test_usuario_sem_role():
    usuario = Usuario("teste", "12345")
    
    assert usuario.role == "USER"
    assert usuario.is_admin is False
    
def test_usuario_admin():
    usuario = Usuario("admin", "admin", "ADMIN")
    
    assert usuario.role == "ADMIN"
    assert usuario.is_admin is True