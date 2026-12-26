<p align="center">
  <img src="assets/ouroboros.png" alt="Logo Ouroboros Manager" width="128" />
</p>

<h1 align="center">Ouroboros Manager</h1>

<p align="center">
  <strong>Aplicativo nativo de Windows feito para ser usado com o <a href="https://github.com/brunausenpai/ouroboros-loader">Ouroboros Loader</a> (PlayStation 2) — artes em HD, manuais PDF nativos do PS2 e pendrive OPL</strong>
</p>

<p align="center">
  🇧🇷 <strong>Português (Brasil)</strong> &nbsp;|&nbsp; 🇺🇸 <a href="README.md">English</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Plataforma-Windows%2010%2F11%20(x64)-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/PlayStation%202-OPL%20%2F%20Ouroboros-e02a36?style=flat-square" alt="PS2" />
  <img src="https://img.shields.io/badge/Idiomas-PT--BR%20%7C%20EN-3fcfc0?style=flat-square" alt="Idiomas" />
  <img src="https://img.shields.io/badge/Licen%C3%A7a-MIT-green?style=flat-square" alt="Licença MIT" />
</p>

<p align="center">
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_PT.mp4">
    <img src="docs/preview-pt.gif" alt="Vídeo Demonstrativo Ouroboros Manager (Português)" width="820" />
  </a><br />
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_PT.mp4"><strong>▶ Assistir Vídeo Demonstrativo Completo 1080p com Áudio (Português · MP4)</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/brunausenpai/ouroboros-manager/releases/download/v1.0.0/Ouroboros_Manager_Showcase_EN.mp4">🇺🇸 English (MP4)</a>
</p>

---

## Visão Geral

> [!IMPORTANT]
> **Feito para o [Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader) (PS2):** Este aplicativo foi desenvolvido especificamente para ser usado em conjunto com o **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** no PlayStation 2 — incluindo todas as artes da caixa 3D (`COV`, `COV2`, `LAB`, `ICO`), fundos em tela cheia (`BG`), clear logos (`LGO`), screenshots (`SCR`, `SCR2`) e manuais convertidos para o leitor nativo de PDF do Ouroboros (`_MANUAL.pdf`). Também mantém compatibilidade com a estrutura padrão de pastas do Open PS2 Loader (OPL).

O **Ouroboros Manager** é um aplicativo nativo de Windows criado para gerenciar bibliotecas de jogos de PlayStation 2 no **Ouroboros Loader**. Ele lê automaticamente seus jogos `.iso` e `.zso` (comprimidos em LZ4), baixa todas as artes em alta qualidade do **LaunchBox GamesDB**, busca manuais oficiais em PDF em **3 fontes** (com conversão automática para PDF JPEG nativo do PS2) e formata/configura pendrives USB com toda a estrutura de pastas em 1 clique.

<p align="center">
  <img src="docs/screenshots/library-pt.png" alt="Biblioteca Ouroboros Manager" width="880" />
</p>

---

## Recursos

- **Detecção de Pendrive USB & Formatador para PS2:** Detecta automaticamente pendrives e HDs USB conectados, mostra o status das pastas OPL e quantidade de jogos, avisa quando o pendrive está em NTFS e permite formatar pendrives removíveis para **exFAT** ou **FAT32** criando automaticamente todas as pastas OPL/Ouroboros (`DVD`, `CD`, `ART`, `CFG`, `VMC`, `THM`, `CHT`, `APPS`, `POPS`). Unidades internas/do sistema (como `C:\`) ficam bloqueadas contra formatação.
- **Leitor de Game ID em ISO e ZSO:** Extrai o Game ID exato de PS2 (`SLUS`, `SLES`, `SLPM`, `SLPS`, `SCUS`, `SCES`, etc.) direto dos arquivos `.iso` e `.zso`.
- **Artes do LaunchBox GamesDB (9 Slots Completos):**
  - `BG` (Fundo — com fallback automático para *Screenshot - Game Title* e *Screenshot - Gameplay* quando não há fanart)
  - `LGO` (Clear Logo)
  - `COV` (Capa Frente)
  - `COV2` (Capa Verso)
  - `LAB` (Lombada / Spine)
  - `ICO` (Arte do Disco)
  - `SCR` & `SCR2` (Screenshots 1 e 2 do jogo)
  - `MANUAL` (Manual PDF compatível com PS2)
- **Busca de Manuais PDF em 3 Fontes + Conversão Automática para PS2:**
  1. **VideoGameManual.com** (indexado localmente)
  2. **GamesDatabase.org** (fallback automático)
  3. **Internet Archive (`archive.org`)** (fallback automático)
  - Busca automaticamente por **títulos alternativos oficiais do mesmo jogo** no LaunchBox (com trava de sequência numérica para nunca baixar manual de outro jogo da série).
  - Converte automaticamente PDFs `JPXDecode` (JPEG 2000) e scans pesados em PDFs `DCTDecode` JPEG baseline (`768×1080`) nativos para o leitor de PDF do Ouroboros PS2.
- **Autocomplete PS2 em Tempo Real & Importação do PC:** Encontre qualquer jogo entre os **4.788 títulos de PS2** do catálogo LaunchBox ao digitar (`🔍 Trocar Título`), ou importe suas próprias imagens (`PNG`/`JPG`/`WEBP`/`BMP`) e manuais `.pdf` direto do computador (`📂 PC`).
- **Editor CFG Integrado & Organizador de Pastas OPL:** Edite os metadados em `CFG/{GAME_ID}.cfg` e organize/renomeie seus jogos facilmente.
- **Interface Bilíngue (Português & Inglês):** Botão instantâneo `🇧🇷 PT` / `🇺🇸 EN` no topo da interface.

<p align="center">
  <img src="docs/screenshots/drives-pt.png" alt="Tela de Discos e Pendrive USB" width="880" />
</p>

---

## Download e Como Usar (Windows)

### Opção 1 — Executável Portátil de Windows (Recomendado)
1. Baixe o arquivo `OuroborosManager-v1.0.0-win64.zip` na aba [**Releases**](https://github.com/brunausenpai/ouroboros-manager/releases).
2. Extraia a pasta em qualquer lugar do PC (não precisa instalar Python; o banco de jogos LaunchBox + VideoGameManual já vem pré-indexado em `data/`).
3. Abra o `OuroborosManager.exe`.
4. Selecione seu pendrive USB PS2, formate um novo pendrive para PS2 ou escolha uma pasta local/SMB com `DVD/` ou `CD/`.

### Opção 2 — Rodar pelo Código-Fonte (Python 3.10+)
```bash
git clone https://github.com/brunausenpai/ouroboros-manager.git
cd ouroboros-manager
pip install -r requirements.txt
python ouroboros_app.py
```
> Na primeira execução via código-fonte, clique em **⚙ Ferramentas → Atualizar Banco** para indexar o catálogo PS2 do LaunchBox e os manuais do VideoGameManual em `data/ouroboros_db.sqlite`.

### Compilar o `.exe` Nativo de Windows
```bash
pyinstaller --noconfirm OuroborosManager.spec
```

---

## Padrão de Mídias OPL / Ouroboros

Todos os arquivos baixados ou importados manualmente são convertidos, redimensionados (`PS2 Otimizado` ou `HD 720p`) e salvos em `<RAIZ_PS2>/ART/`:

| Slot | Nome do Arquivo | Formato |
| :--- | :--- | :--- |
| Fundo (BG) | `{GAME_ID}_BG.jpg` | JPEG (`640×480` PS2 / `1280×720` HD) |
| Clear Logo | `{GAME_ID}_LGO.png` | PNG com transparência |
| Capa Frente | `{GAME_ID}_COV.png` | PNG |
| Capa Verso | `{GAME_ID}_COV2.png` | PNG |
| Lombada (Spine) | `{GAME_ID}_LAB.png` | PNG |
| Arte do Disco | `{GAME_ID}_ICO.png` | PNG com transparência |
| Screenshot 1 | `{GAME_ID}_SCR.jpg` | JPEG (`320×240` PS2 / `640×480` HD) |
| Screenshot 2 | `{GAME_ID}_SCR2.jpg` | JPEG (`320×240` PS2 / `640×480` HD) |
| Manual PDF | `{GAME_ID}_MANUAL.pdf` | PDF JPEG baseline (`DCTDecode`) |

---

## Créditos e Agradecimentos

O Ouroboros Manager foi construído utilizando e se integrando aos seguintes projetos open-source e bancos de dados da comunidade:

- **[LaunchBox Games Database](https://gamesdb.launchbox-app.com/)** — Metadados, títulos alternativos e catálogo de artes de PlayStation 2.
- **[VideoGameManual.com](https://www.videogamemanual.com/PS2/)** — Acervo principal da comunidade de manuais de PlayStation 2 em PDF.
- **[GamesDatabase.org](https://www.gamesdatabase.org/)** — Fonte alternativa automática para manuais de PlayStation 2.
- **[Internet Archive (archive.org)](https://archive.org/)** — Acervo comunitário de preservação digital usado como fallback para manuais raros de PS2.
- **[Open PS2 Loader (OPL)](https://github.com/ps2homebrew/Open-PS2-Loader)** & **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** — Ecossistema de loader para PlayStation 2 e padrões de pastas `ART/` + `CFG/`.

> [!NOTE]
> **Desenvolvimento Assistido por IA:** Inteligência Artificial (IA) foi utilizada como ferramenta de apoio na criação, desenvolvimento, documentação e testes deste projeto.

---

## Licença

Este projeto é distribuído sob a **Licença MIT** — consulte o arquivo [LICENSE](LICENSE) para detalhes.
