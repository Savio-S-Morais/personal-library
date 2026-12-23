from flask_login import UserMixin

class Usuario(UserMixin):
    def __init__(self, id, nome, role="USER"):
        self.id = id
        self.nome = nome
        self.role = role
        
    @property
    def is_admin(self):
        return self.role == "ADMIN"