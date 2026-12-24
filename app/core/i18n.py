"""Internacionalização da interface (15 idiomas, com tradução automática em cache)."""
from __future__ import annotations

from PyQt6.QtWidgets import QInputDialog

from app.core.config import CONFIG_DIR, load_json, save_json
from app.services.translator import translate_lines

LANGS = {
    "en": "English (original)",
    "pt": "Português",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "it": "Italiano",
    "ru": "Русский",
    "ja": "日本語",
    "ko": "한국어",
    "zh-CN": "中文 (简体)",
    "hi": "हिन्दी",
    "tr": "Türkçe",
    "nl": "Nederlands",
    "pl": "Polski",
    "id": "Bahasa Indonesia",
}
HAND = ("en", "pt", "es")  # idiomas escritos à mão; os outros são traduzidos
LANG = "en"
UI_AUTO: dict[str, str] = {}
_qt_tr = None

# chave: (inglês, português, espanhol)
S = {
    "nav_home": ("Home", "Início", "Inicio"),
    "nav_movies": ("Movies", "Filmes", "Películas"),
    "nav_series": ("Series", "Séries", "Series"),
    "search": ("Search titles…", "Buscar títulos…", "Buscar títulos…"),
    "m_folder": ("Change library folder…", "Trocar pasta da biblioteca…", "Cambiar carpeta de la biblioteca…"),
    "m_key": ("Set OMDb key…", "Configurar chave do OMDb…", "Configurar clave de OMDb…"),
    "m_lang": ("Language…", "Idioma…", "Idioma…"),
    "m_rescan": ("Look for new content", "Procurar novos conteúdos", "Buscar contenido nuevo"),
    "m_clear": ("Clear cache and download everything again", "Limpar cache e baixar tudo de novo", "Borrar caché y descargar todo de nuevo"),
    "st_lib": ("{n} title(s) in the library  •  {path}", "{n} título(s) na biblioteca  •  {path}", "{n} título(s) en la biblioteca  •  {path}"),
    "st_scan": ("Scanning library folder…", "Escaneando pasta da biblioteca…", "Escaneando carpeta de la biblioteca…"),
    "st_fetch": ("Fetching information for {n} title(s) from OMDb…", "Buscando informações de {n} título(s) no OMDb…", "Buscando información de {n} título(s) en OMDb…"),
    "st_nokey": ("No OMDb key: open Settings > Set OMDb key to download covers and descriptions.", "Sem chave do OMDb: abra Configurações > Configurar chave para baixar capas e descrições.", "Sin clave de OMDb: abre Configuración > Configurar clave para descargar portadas y descripciones."),
    "tag_series": ("SERIES", "SÉRIE", "SERIE"),
    "tag_movie": ("MOVIE", "FILME", "PELÍCULA"),
    "watch": ("Watch", "Assistir", "Ver"),
    "continue_btn": ("Continue", "Continuar", "Continuar"),
    "more": ("More info", "Mais informações", "Más información"),
    "watch_ep": ("Watch episode", "Assistir episódio", "Ver episodio"),
    "episodes_heading": ("Episodes", "Episódios", "Episodios"),
    "season": ("Season {n}", "Temporada {n}", "Temporada {n}"),
    "ep_sub": ("Season {s} • Episode {e}", "Temporada {s} • Episódio {e}", "Temporada {s} • Episodio {e}"),
    "episodes_count": ("{n} episode(s)", "{n} episódio(s)", "{n} episodio(s)"),
    "seasons_count": ("{n} season(s)", "{n} temporada(s)", "{n} temporada(s)"),
    "watched": ("Watched", "Assistido", "Visto"),
    "row_continue": ("Continue watching", "Continuar assistindo", "Seguir viendo"),
    "back": ("Back", "Voltar", "Volver"),
    "next_ep": ("Next episode", "Próximo episódio", "Siguiente episodio"),
    "audio_tracks": ("Audio", "Áudio", "Audio"),
    "subtitle_tracks": ("Subtitles", "Legendas", "Subtítulos"),
    "off": ("Off", "Desativado", "Desactivado"),
    "track_n": ("Track {n}", "Faixa {n}", "Pista {n}"),
    "open_external": ("Open in external player", "Abrir no player externo", "Abrir en reproductor externo"),
    "codec_fallback": ("Format not supported by built-in player. Open in external player?", "Formato não suportado pelo player embutido. Abrir no player externo?", "Formato no compatible con el reproductor integrado. ¿Abrir en reproductor externo?"),
    "director": ("Director:", "Direção:", "Dirección:"),
    "cast": ("Cast:", "Elenco:", "Reparto:"),
    "no_plot": ("No description available.", "Sem descrição disponível.", "Sin descripción disponible."),
    "row_top": ("Top rated", "Mais bem avaliados", "Mejor valoradas"),
    "results": ("Results for “{q}”", "Resultados para “{q}”", "Resultados para “{q}”"),
    "empty_none": ("No titles found.", "Nenhum título encontrado.", "No se encontraron títulos."),
    "empty_lib": ("Your library is empty.", "Sua biblioteca está vazia.", "Tu biblioteca está vacía."),
    "kind_series": ("Series", "Série", "Serie"),
    "kind_movie": ("Movie", "Filme", "Película"),
    "genre_all": ("All genres", "Todos os gêneros", "Todos los géneros"),
    "sort_rating": ("Top rated", "Melhor nota", "Mejor nota"),
    "sort_year": ("Newest", "Mais recentes", "Más recientes"),
    "sort_az": ("Title A–Z", "Título A–Z", "Título A–Z"),
    "key_title": ("OMDb key", "Chave do OMDb", "Clave de OMDb"),
    "key_text": (
        "To download covers and descriptions, ZekFlix uses a FREE OMDb key. Get yours at https://www.omdbapi.com/apikey.aspx (choose FREE and confirm the email they send), then paste it below:",
        "Para baixar capas e descrições, o ZekFlix usa uma chave GRATUITA do OMDb. Pegue a sua em https://www.omdbapi.com/apikey.aspx (escolha FREE e confirme o e-mail que eles enviam) e cole abaixo:",
        "Para descargar portadas y descripciones, ZekFlix usa una clave GRATUITA de OMDb. Consigue la tuya en https://www.omdbapi.com/apikey.aspx (elige FREE y confirma el correo que te envían) y pégala abajo:",
    ),
    "err_key": ("Invalid OMDb key, or not activated yet (confirm the email OMDb sent you).", "Chave do OMDb inválida ou ainda não ativada (confirme o e-mail que o OMDb enviou).", "Clave de OMDb inválida o aún no activada (confirma el correo que te envió OMDb)."),
    "err_limit": ("The daily OMDb request limit was reached. Try again tomorrow.", "O limite diário de consultas do OMDb foi atingido. Tente novamente amanhã.", "Se alcanzó el límite diario de consultas de OMDb. Inténtalo de nuevo mañana."),
    "err_nokey": ("No OMDb key configured.", "Nenhuma chave do OMDb configurada.", "No hay ninguna clave de OMDb configurada."),
    "err_fetch1": ("Could not download information for {fails} title(s).", "Não consegui baixar as informações de {fails} título(s).", "No pude descargar la información de {fails} título(s)."),
    "reason": ("Reason:", "Motivo:", "Motivo:"),
    "err_fetch2": ("Check your internet connection and try again from Settings > Look for new content.", "Verifique a internet e tente de novo em Configurações > Procurar novos conteúdos.", "Revisa tu conexión a internet e inténtalo de nuevo en Configuración > Buscar contenido nuevo."),
    "hint_key": ("Use Settings > Set OMDb key to fix this.", "Use Configurações > Configurar chave do OMDb para corrigir.", "Usa Configuración > Configurar clave de OMDb para corregirlo."),
    "welcome_title": ("Welcome to ZekFlix", "Bem-vindo ao ZekFlix", "Bienvenido a ZekFlix"),
    "welcome_text": ("Choose the folder that contains the subfolders of your movies and series.", "Escolha a pasta que contém as subpastas dos seus filmes e séries.", "Elige la carpeta que contiene las subcarpetas de tus películas y series."),
    "folder_title": ("ZekFlix library folder", "Pasta da biblioteca ZekFlix", "Carpeta de la biblioteca de ZekFlix"),
    "clear_q": ("Delete the cache and download everything again?", "Apagar o cache e baixar tudo de novo?", "¿Borrar la caché y descargar todo de nuevo?"),
    "player_err": ("Could not open the player:", "Não consegui abrir o player:", "No pude abrir el reproductor:"),
    "player_hint": ("Install mpv: https://mpv.io/installation", "Instale o mpv: https://mpv.io/installation", "Instala mpv: https://mpv.io/installation"),
}

PLACEHOLDERS = {
    "{n}": "7001",
    "{path}": "7002",
    "{q}": "7003",
    "{fails}": "7004",
    "{last}": "7005",
    "https://www.omdbapi.com/apikey.aspx": "7006",
    "https://mpv.io/installation": "7007",
}


def get_lang() -> str:
    return LANG


def tx(key: str, **kw) -> str:
    row = S[key]
    txt = row[HAND.index(LANG)] if LANG in HAND else (UI_AUTO.get(key) or row[0])
    return txt.format(**kw) if kw else txt


def _protect(txt: str) -> str:
    for k, v in PLACEHOLDERS.items():
        txt = txt.replace(k, v)
    return txt


def _restore(txt: str) -> str:
    for k, v in PLACEHOLDERS.items():
        txt = txt.replace(v, k)
    return txt


def _auto_translate_ui(code: str) -> dict[str, str]:
    keys = list(S)
    src = [_protect(S[k][0]) for k in keys]
    out = translate_lines(src, code)
    return {k: _restore(v.strip()) for k, v in zip(keys, out)}


def set_language(code: str) -> None:
    """Define o idioma; para idiomas sem texto escrito à mão traduz o menu uma vez e guarda."""
    global LANG, UI_AUTO
    LANG = code if code in LANGS else "en"
    UI_AUTO = {}
    if LANG in HAND:
        return
    f = CONFIG_DIR / f"ui_{LANG}.json"
    data = load_json(f, None)
    if not data or set(data) != set(S):
        try:
            data = _auto_translate_ui(LANG)
            save_json(f, data)
        except Exception:
            data = {}  # sem internet: usa o inglês por enquanto
    UI_AUTO = data


def install_qt_translator(app, code: str) -> None:
    """Botões padrão do Qt (OK, Cancelar, Sim, Não) no idioma escolhido."""
    global _qt_tr
    try:
        from PyQt6.QtCore import QLibraryInfo, QTranslator

        if _qt_tr:
            app.removeTranslator(_qt_tr)
            _qt_tr = None
        path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        for name in (code.replace("-", "_"), code.split("-")[0]):
            tr = QTranslator()
            if tr.load(f"qtbase_{name}", path):
                app.installTranslator(tr)
                _qt_tr = tr
                break
    except Exception:
        pass


def ask_language(parent, current: str) -> str | None:
    names, codes = list(LANGS.values()), list(LANGS)
    item, ok = QInputDialog.getItem(
        parent,
        "Language / Idioma",
        "Choose your language / Escolha o idioma / Elige el idioma:",
        names,
        codes.index(current) if current in codes else 0,
        False,
    )
    return codes[names.index(item)] if ok else None
