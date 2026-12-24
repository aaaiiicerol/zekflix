# 🎬 ZekFlix

Seus filmes e séries locais em uma interface **estilo Netflix** com **player embutido** para Windows e Linux.

O ZekFlix lê a sua pasta de vídeos, busca capa, nota e descrição (no seu idioma) e mostra tudo em uma interface moderna e escura. Basta clicar e assistir direto dentro do aplicativo.

![Tela inicial do ZekFlix](docs/print.png)
![Modal de detalhes e episódios do ZekFlix](docs/print2.png)

## ✨ Funcionalidades

- **Player de vídeo 100% embutido** (Windows e Linux) com controles estilo Netflix: barra de progresso vermelha clicável, play/pause, voltar/avançar 10s, volume, seletor de **faixas de áudio**, seletor de **legendas**, tela cheia e **próximo episódio automático**
- **Continuar assistindo:** lembra onde você parou em cada filme ou episódio, exibe barra vermelha de progresso nos cards e fileira dedicada no topo da tela inicial
- **Interface moderna estilo Netflix:** Hero Banner com carrossel de destaques, capas arredondadas com nota ★ do IMDb, ícones vetoriais nítidos e animações suaves
- **Modal de detalhes e episódios em largura total:** episódios agrupados por **temporada**, com miniatura, progresso individual e clique único para assistir
- **Busca instantânea, filtros por gênero e ordenação** (Melhor nota, Mais recentes, Título A–Z) + atalhos de teclado (`Ctrl+F`, `Esc`, `Espaço`, `←/→`, `F`, `M`)
- **15 idiomas** (você escolhe na primeira abertura e pode trocar em Configurações → Idioma): inglês (original), português, espanhol, francês, alemão, italiano, russo, japonês, coreano, chinês, hindi, turco, holandês, polonês e indonésio
- **Cache local e downloads em paralelo:** consulta o OMDb só para títulos novos
- Fallback opcional para o player externo **mpv** para codecs exóticos (como 4K/HEVC)

## 📥 Instalação no Linux (AppImage)

1. Baixe o AppImage em **[Releases](../../releases/latest)**
2. Dê permissão de execução: botão direito → Propriedades → *Executar como programa*
   (ou `chmod +x ZekFlix-x86_64.AppImage`)
3. Abra o `ZekFlix-x86_64.AppImage`

> O player já vem embutido! Instalar o **mpv** é opcional (útil apenas como fallback para codecs muito específicos):
> - Fedora: `sudo dnf install mpv`
> - Ubuntu / Linux Mint: `sudo apt install mpv`
> - No Linux Mint / Ubuntu, se o AppImage não abrir: `sudo apt install libfuse2`

## 🪟 Instalação no Windows

Baixe em **[Releases](../../releases/latest)**:

| Arquivo | Para quem |
|---|---|
| `ZekFlix-Setup-x.y.z.exe` | **Instalador**: cria atalho no menu Iniciar (e na área de trabalho, se quiser) e desinstala pelo Painel de Controle |
| `ZekFlix-Portatil-x.y.z.zip` | **Portátil**: extraia em qualquer pasta ou pendrive e abra `ZekFlix.exe`. Configurações e cache ficam na pasta `data`, ao lado do programa |

O **player embutido** já funciona de fábrica e o **mpv** também vem incluído como opção de fallback.

> Como o programa não tem assinatura digital, o Windows pode mostrar o aviso "O Windows protegeu seu computador". Clique em **Mais informações → Executar assim mesmo**.

## 🌎 Idiomas

Na primeira abertura o ZekFlix pergunta o idioma. O OMDb fornece as descrições em **inglês (original)**; nos outros idiomas elas são traduzidas automaticamente uma única vez e guardadas no cache. Menus e mensagens estão escritos à mão em inglês, português e espanhol; nos demais idiomas são traduzidos automaticamente na primeira escolha (precisa de internet) e também ficam guardados.

## 🔑 Chave do OMDb (gratuita)

Na primeira abertura o ZekFlix pede uma chave do OMDb, usada para baixar capas e descrições:

1. Acesse https://www.omdbapi.com/apikey.aspx
2. Escolha **FREE**, informe seu e-mail e **confirme o e-mail** que eles enviam
3. Cole a chave no ZekFlix

A chave fica salva apenas no seu computador (`config.json`). Para trocar depois: **⚙ → Configurar chave do OMDb**.
O plano gratuito permite 1.000 consultas por dia.

## 📁 Como organizar suas pastas

Escolha uma pasta principal; dentro dela, **cada título tem a sua subpasta**:

```text
Minha Biblioteca/
├── Matrix (1999)/            ← 1 vídeo = filme
│   └── matrix.mkv
├── Breaking Bad/             ← vários vídeos = série
│   ├── Season 1/
│   │   ├── S01E01.mkv
│   │   └── S01E02.mkv
│   └── Season 2/
│       └── S02E01.mkv
└── Interestelar 2014/
    └── filme.mp4
```

Colocar o **ano** no nome da pasta ajuda a encontrar o título certo. Pastas `Extras` e `Sample` são ignoradas automaticamente.

## 🧰 Rodando pelo código-fonte

```bash
pip install -r requirements.txt
python3 zekflix.py
```

Ou com [uv](https://docs.astral.sh/uv/):

```bash
uv run --with PyQt6 --with certifi python zekflix.py
```

## 🛠️ Gerando o AppImage

```bash
bash build_appimage.sh
```

Ou crie uma tag (`git tag v2.0.0 && git push origin v2.0.0`) e o GitHub Actions compila e publica Windows (Instalador + Portátil) e Linux (AppImage) em **Releases** automaticamente.

## 🗑️ Dados do programa

- Linux: configurações e progresso em `~/.config/zekflix/` e cache/capas em `~/.cache/zekflix/`
- Windows (instalado): `%APPDATA%\ZekFlix` e `%LOCALAPPDATA%\ZekFlix`
- Windows (portátil): pasta `data` ao lado do `ZekFlix.exe`

## 📄 Licença

MIT. Veja o arquivo [LICENSE](LICENSE).

Este produto usa a API do OMDb mas não é endossado nem certificado por ela.
