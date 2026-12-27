import os
import re
import requests
import time
from urllib.parse import quote
from app.services.capa_cache_service import obter_do_cache, salvar_cache, pode_tentar_novamente

GOOGLE_BOOKS_KEY = os.getenv("API_KEY")

def buscar_openlibrary(isbn):
    url = (
        f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg?default=false"
    )
    
    try:
        response = requests.head(
            url,
            timeout=5,
            allow_redirects=True
        )
        
        if response.status_code == 200:
            return url
        
    except requests.RequestException:
        pass
    
    return None

def buscar_google_books(isbn):
    url = (
        "https://www.googleapis.com/books/v1/volumes"
        f"?q=isbn:{isbn}&key={GOOGLE_BOOKS_KEY}"
    )
    
    for tentativa in range(3):
            
        try:
            response = requests.get(url, timeout=5)
            
            if response.status_code != 200:
                
                if response.status_code in [429,500,502,503,504]:
                    time.sleep(1)
                    return {
                        "status": "ERROR",
                        "url": None
                    }
                    
                return {
                    "status": "NOT_FOUND",
                    "url": None
                }
            
            data = response.json()
                
            if not data.get("items"):
                return None
            
            volume = data["items"][0]
            
            imagens = (
                volume
                .get("volumeInfo", {})
                .get("imageLinks", {})
            )

            capa = (
                imagens.get("extraLarge")
                or imagens.get("large")
                or imagens.get("medium")
                or imagens.get("thumbnail")
                or imagens.get("smallThumbnail")
            )

            if capa:
                return {
                   "status": "FOUND",
                   "url": capa.replace("http://", "https://")
                }

            return None
            
        except requests.RequestException:
            return None
    
def obter_capa(isbn, cache, aba_cache, titulo=None, is_manga=False):
    """
    Obtém a capa de um livro ou mangá.

    Ordem de busca:
    1. Cache
    2. OpenLibrary
    3. Google Books
    4. Manga Shelf (somente mangás)
    """

    imagem_padrao = "/static/img/sem_capa.jpg"

    isbn = str(isbn).strip() if isbn else ""

    # Mangás sem ISBN não utilizam cache nem APIs baseadas em ISBN.
    if not isbn:
        if is_manga:
            capa = buscar_manga_shelf(titulo)
            return capa or imagem_padrao

        return imagem_padrao

    # Verifica o cache antes de consultar as APIs.
    registro = obter_do_cache(cache, isbn)

    if registro:
        status = registro.get("status")

        if status == "FOUND":
            return registro["url_capa"]

        if status in ["NOT_FOUND", "ERROR"]:
            if not pode_tentar_novamente(registro):
                return registro["url_capa"]

    # Primeira tentativa: OpenLibrary.
    capa = buscar_openlibrary(isbn)

    if capa:
        salvar_cache(
            aba_cache,
            cache,
            isbn,
            capa,
            "OpenLibrary",
            "FOUND"
        )
        return capa

    # Segunda tentativa: Google Books.
    resultado_google = buscar_google_books(isbn)

    if resultado_google:
        if resultado_google["status"] == "FOUND":
            capa = resultado_google["url"]

            salvar_cache(
                aba_cache,
                cache,
                isbn,
                capa,
                "GoogleBooks",
                "FOUND"
            )
            return capa

        if resultado_google["status"] == "ERROR":
            salvar_cache(
                aba_cache,
                cache,
                isbn,
                imagem_padrao,
                "GoogleBooks",
                "ERROR"
            )
            return imagem_padrao

    # Terceira tentativa: Manga Shelf.
    if is_manga:
        capa = buscar_manga_shelf(titulo)

        if capa:
            salvar_cache(
                aba_cache,
                cache,
                isbn,
                capa,
                "MangaShelf",
                "FOUND"
            )
            return capa

    # Nenhuma fonte encontrou a capa.
    salvar_cache(
        aba_cache,
        cache,
        isbn,
        imagem_padrao,
        "NONE",
        "NOT_FOUND"
    )

    return imagem_padrao

def extrair_titulo_volume(titulo_com_volume):
    """
    Separa o título do mangá e o número do volume.

    Exemplo:
    'One piece 113' -> ('One piece', '113')
    """
    if not titulo_com_volume:
        return None

    titulo_com_volume = str(titulo_com_volume).strip()

    resultado = re.match(
        r"^(?P<titulo>.+?)\s+(?P<volume>\d+)$",
        titulo_com_volume
    )

    if not resultado:
        return None

    titulo = resultado.group("titulo").strip()
    volume = resultado.group("volume")

    if not titulo:
        return None

    return titulo, volume


def construir_url_manga_shelf(titulo_com_volume):
    """
    Constrói a URL da capa no Manga Shelf a partir do título
    e do número do volume.
    """
    dados = extrair_titulo_volume(titulo_com_volume)

    if not dados:
        return None

    titulo, volume = dados

    # Capitaliza cada palavra do título.
    titulo = titulo.title()

    # Substitui caracteres e espaços por hífens.
    titulo = re.sub(r"[?:/–\s]+", "-", titulo)

    # Evita hífens consecutivos ou nas extremidades.
    titulo = re.sub(r"-+", "-", titulo).strip("-")

    # Codifica caracteres especiais para utilização na URL.
    titulo = quote(titulo, safe="-_.!~*'()")

    return (
        "https://mangashelf.com.br/images/medium/"
        f"cover-{titulo}-{volume}.webp"
    )


def buscar_manga_shelf(titulo_com_volume):
    """
    Verifica se existe uma capa correspondente no Manga Shelf.

    Retorna a URL quando encontra a imagem ou None quando
    a imagem não existe ou ocorre um erro na requisição.
    """
    url = construir_url_manga_shelf(titulo_com_volume)

    if not url:
        return None

    try:
        response = requests.head(
            url,
            timeout=5,
            allow_redirects=True
        )

        if response.status_code == 200:
            return url

    except requests.RequestException:
        pass

    return None