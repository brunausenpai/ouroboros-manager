<p align="center">
  <img src="assets/ouroboros.png" alt="Logo Ouroboros Manager" width="128" />
</p>

<h1 align="center">Ouroboros Manager</h1>

<p align="center">
  <strong>Aplicativo nativo de Windows feito para ser usado com o <a href="https://github.com/brunausenpai/ouroboros-loader">Ouroboros Loader</a> (PlayStation 2 &amp; PlayStation 1 POPS) — artes em HD, manuais PDF nativos do PS2 e pendrive OPL</strong>
</p>

<p align="center">
  🇧🇷 <strong>Português (Brasil)</strong> &nbsp;|&nbsp; 🇺🇸 <a href="README.md">English</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Vers%C3%A3o-v1.1.0-e02a36?style=flat-square" alt="Versão v1.1.0" />
  <img src="https://img.shields.io/badge/Plataforma-Windows%2010%2F11%20(x64)-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/PlayStation-PS2%20%26%20PS1%20(POPS)-a78bfa?style=flat-square" alt="PS2 & PS1" />
  <img src="https://img.shields.io/badge/Idiomas-PT--BR%20%7C%20EN-3fcfc0?style=flat-square" alt="Idiomas" />
  <img src="https://img.shields.io/badge/Licen%C3%A7a-MIT-green?style=flat-square" alt="Licença MIT" />
</p>

<p align="center">
  <img src="docs/preview-pt.gif" alt="Demonstração Ouroboros Manager (Português)" width="820" />
</p>

---

## Visão Geral

> [!IMPORTANT]
> **Feito para o [Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader) (PS2 & PS1):** Este aplicativo foi desenvolvido especificamente para ser usado em conjunto com o **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** no PlayStation 2 — incluindo todas as artes da **caixa DVD 3D de PS2** e da **Jewel Case acrílica 1:1 de PS1** (`COV`, `COV2`, `LAB`, `ICO`), fundos em tela cheia (`BG`), clear logos (`LGO`), screenshots (`SCR`, `SCR2`) e manuais convertidos para o leitor nativo de PDF do Ouroboros (`_MANUAL.pdf`). Também mantém compatibilidade com a estrutura padrão de pastas do Open PS2 Loader (OPL) e POPStarter.

O **Ouroboros Manager** é um aplicativo nativo de Windows criado para gerenciar bibliotecas de jogos de PlayStation 2 e PlayStation 1 no **Ouroboros Loader**. Ele lê automaticamente seus jogos `.iso`/`.zso` de PS2 e `.VCD` (POPS) de PS1, baixa todas as artes em alta qualidade do **LaunchBox GamesDB**, busca manuais oficiais em PDF em **3 fontes** (com conversão automática para PDF JPEG nativo do PS2) e formata/configura pendrives USB com toda a estrutura de pastas em 1 clique.

<p align="center">
  <img src="docs/screenshots/library-pt.png" alt="Biblioteca Ouroboros Manager" width="880" />
</p>

---

## Novidades da Versão 1.1.0

- **Suporte Completo a PlayStation 1 (POPS / `.VCD`):**
  - Escaneia automaticamente `POPS/*.VCD` junto com `DVD/` e `CD/`, com abas de plataforma na lateral (**Todos / PS2 / PS1**) e badges visuais `PS1` / `PS2`.
  - Detecção universal do Game ID de PS1 direto dos arquivos `.VCD` do POPStarter (leitura ISO9660 de `SYSTEM.CNF` nos setores raw 2352 após o cabeçalho de 1 MiB, fallback de varredura em `0x109300` e suporte ao cache `POPS/pops_ids.cfg`).
  - Banco pré-indexado para as duas plataformas: **4.788 jogos de PS2 + 4.654 jogos de PS1** (`90.105` artes do LaunchBox) e **3.025 manuais PDF locais** (`1.739` PS2 + `1.286` PS1 do VideoGameManual.com).
  - Busca de manuais de PS1 em 3 fontes (**VideoGameManual PS1** → **GamesDatabase.org** → **Archive.org**), com limpeza automática de tags multi-disco (`Disc 1`, `CD 2`) e busca por títulos alternativos oficiais do mesmo jogo.
  - Proporção autêntica **Jewel Case 1:1 de PS1** nas capas (`256×256` PS2 / `512×512` HD para `COV`/`COV2`; `48×256` / `96×512` para `LAB`), pronta para a caixa quadrada 3D do Ouroboros Loader.
  - Organizador OPL agora cria `POPS/`, renomeia `.VCD` com prefixo de Game ID quando desejado e atualiza `POPS/pops_ids.cfg` automaticamente.
- **Melhorias de Performance, Qualidade e Usabilidade:**
  - **Escaneamento até 50× mais rápido** com cache em memória de Game IDs `(arquivo, tamanho, mtime)` e cache de `mtime` da pasta `ART/`.
  - **Recorte proporcional sem distorção (`ImageOps.fit`)** em `BG`, `SCR` e `SCR2`, evitando imagens widescreen esticadas em 4:3.
  - **Arrastar e Soltar (Drag & Drop)** de imagens (`PNG`/`JPG`/`WEBP`/`BMP`) e manuais `.pdf` direto em qualquer cartão de mídia.
  - **Filtros rápidos na lista** (`Todos`, `Faltando`, `Sem PDF` com contagem ao vivo) e **navegação por teclado** (`↑`/`↓` entre jogos, `Esc` para fechar modais).
  - **Download em Lote seletivo** (escolha quais slots baixar e filtre por `Todos`, `Somente PS2` ou `Somente PS1`), botão direto **`📂 Abrir ART/`** em Ferramentas e tradução 100% bilíngue (PT-BR / EN) em todos os modais.

---

## Recursos

- **Detecção de Pendrive USB & Formatador para PS2:** Detecta automaticamente pendrives e HDs USB conectados, mostra o status das pastas OPL/POPS e contagem de jogos PS2 + PS1, avisa quando o pendrive está em NTFS e permite formatar pendrives removíveis para **exFAT** ou **FAT32** criando automaticamente todas as pastas OPL/Ouroboros (`DVD`, `CD`, `POPS`, `ART`, `CFG`, `VMC`, `THM`, `CHT`, `APPS`). Unidades internas/do sistema (como `C:\`) ficam bloqueadas contra formatação.
- **Leitor Universal de Game ID (PS2 e PS1):** Extrai o Game ID exato (`SLUS`, `SLES`, `SLPM`, `SLPS`, `SCUS`, `SCES`, `SCKA`, `SLKA`, `PAPX`, `PBPX`, etc.) direto do `SYSTEM.CNF` ISO9660 em arquivos `.iso`/`.zso` de PS2 e `.VCD` de PS1.
- **Artes do LaunchBox GamesDB (9 Slots Completos · PNG Automático):**
  - `BG` (Fundo — recorte centralizado sem distorção, com fallback automático para *Screenshot - Game Title* e *Screenshot - Gameplay*)
  - `LGO` (Clear Logo)
  - `COV` (Capa Frente — DVD PS2 ou Jewel Case 1:1 PS1)
  - `COV2` (Capa Verso — DVD PS2 ou Jewel Case 1:1 PS1)
  - `LAB` (Lombada / Spine)
  - `ICO` (Arte do Disco)
  - `SCR` & `SCR2` (Screenshots 1 e 2 do jogo)
  - `MANUAL` (Manual PDF compatível com PS2)
  - Normaliza automaticamente artes fora do formato em `ART/` para `.png` para evitar conflitos no PS2.
- **Busca de Manuais PDF em 3 Fontes + Conversão Automática (PS2 e PS1):**
  1. **VideoGameManual.com** (`PS2` + `PS1` indexados localmente — `3.025` manuais)
  2. **GamesDatabase.org** (fallback automático para PS2 e PS1)
  3. **Internet Archive (`archive.org`)** (fallback automático para PS2 e PS1)
  - Busca automaticamente por **títulos alternativos oficiais do mesmo jogo** no LaunchBox (com trava de sequência numérica para nunca baixar manual de outro jogo da série).
  - Converte automaticamente PDFs `JPXDecode` (JPEG 2000) e scans pesados em PDFs `DCTDecode` JPEG baseline (`768×1080`) nativos para o leitor de PDF do Ouroboros PS2.
- **Autocomplete PS2 & PS1 em Tempo Real + Drag & Drop do PC:** Encontre qualquer jogo entre os **9.442 títulos de PlayStation** (`4.788` PS2 + `4.654` PS1) ao digitar (`🔍 Trocar Título`), ou arraste/importe suas próprias imagens (`PNG`/`JPG`/`WEBP`/`BMP`) e manuais `.pdf` direto do computador (`📂 PC`).
- **Editor CFG Integrado & Organizador OPL/POPS:** Edite os metadados em `CFG/{GAME_ID}.cfg` (`Media=PS1, Format=VCD` para PS1) e organize/renomeie seus jogos facilmente.
- **Interface Bilíngue (Português & Inglês):** Botão instantâneo `🇧🇷 PT` / `🇺🇸 EN` em todas as telas e modais.

<p align="center">
  <img src="docs/screenshots/drives-pt.png" alt="Tela de Discos e Pendrive USB" width="880" />
</p>

---

## Download e Como Usar (Windows)

### Opção 1 — Executável Portátil de Windows (Recomendado)
1. Baixe o arquivo `OuroborosManager-v1.1.0-win64.zip` na aba [**Releases**](https://github.com/brunausenpai/ouroboros-manager/releases).
2. Extraia a pasta em qualquer lugar do PC (não precisa instalar Python; o banco de jogos LaunchBox PS2+PS1 + VideoGameManual já vem pré-indexado em `data/`).
3. Abra o `OuroborosManager.exe`.
4. Selecione seu pendrive USB PS2, formate um novo pendrive para PS2 ou escolha uma pasta local/SMB com `DVD/`, `CD/` ou `POPS/`.

### Opção 2 — Rodar pelo Código-Fonte (Python 3.10+)
```bash
git clone https://github.com/brunausenpai/ouroboros-manager.git
cd ouroboros-manager
pip install -r requirements.txt
python ouroboros_app.py
```
> Na primeira execução via código-fonte, clique em **⚙ Ferramentas → Atualizar Banco** para indexar os catálogos PS2 e PS1 do LaunchBox e os manuais do VideoGameManual em `data/ouroboros_db.sqlite`.

### Compilar o `.exe` Nativo de Windows
```bash
pyinstaller --noconfirm OuroborosManager.spec
```

---

## Padrão de Mídias OPL / Ouroboros

Todos os arquivos baixados ou importados manualmente são convertidos para PNG (ou PDF nativo do PS2), redimensionados (`PS2 Otimizado` ou `HD 720p`) e salvos em `<RAIZ>/ART/`:

| Slot | Nome do Arquivo | Formato PS2 | Formato PS1 (Jewel Case 1:1) |
| :--- | :--- | :--- | :--- |
| Fundo (BG) | `{GAME_ID}_BG.png` | PNG (`640×480` / `1280×720`) | PNG (`640×480` / `1280×720`) |
| Clear Logo | `{GAME_ID}_LGO.png` | PNG com transparência | PNG com transparência |
| Capa Frente | `{GAME_ID}_COV.png` | PNG (`256×360` / `512×720`) | PNG (`256×256` / `512×512`) |
| Capa Verso | `{GAME_ID}_COV2.png` | PNG (`256×360` / `512×720`) | PNG (`256×256` / `512×512`) |
| Lombada (Spine) | `{GAME_ID}_LAB.png` | PNG (`48×360` / `96×720`) | PNG (`48×256` / `96×512`) |
| Arte do Disco | `{GAME_ID}_ICO.png` | PNG com transparência | PNG com transparência |
| Screenshot 1 | `{GAME_ID}_SCR.png` | PNG (`320×240` / `640×480`) | PNG (`320×240` / `640×480`) |
| Screenshot 2 | `{GAME_ID}_SCR2.png` | PNG (`320×240` / `640×480`) | PNG (`320×240` / `640×480`) |
| Manual PDF | `{GAME_ID}_MANUAL.pdf` | PDF JPEG baseline (`DCTDecode`) | PDF JPEG baseline (`DCTDecode`) |

---

## Créditos e Agradecimentos

O Ouroboros Manager foi construído utilizando e se integrando aos seguintes projetos open-source e bancos de dados da comunidade:

- **[LaunchBox Games Database](https://gamesdb.launchbox-app.com/)** — Metadados, títulos alternativos e catálogo de artes de PlayStation 2 e PlayStation 1.
- **[VideoGameManual.com](https://www.videogamemanual.com/)** — Acervo principal da comunidade de manuais de [PS2](https://www.videogamemanual.com/PS2/) e [PS1](https://www.videogamemanual.com/ps1/index.html) em PDF.
- **[GamesDatabase.org](https://www.gamesdatabase.org/)** — Fonte alternativa automática para manuais de PlayStation 2 e PlayStation 1.
- **[Internet Archive (archive.org)](https://archive.org/)** — Acervo comunitário de preservação digital usado como fallback para manuais raros de PS2 e PS1.
- **[Open PS2 Loader (OPL)](https://github.com/ps2homebrew/Open-PS2-Loader)** & **[Ouroboros Loader](https://github.com/brunausenpai/ouroboros-loader)** — Ecossistema de loader para PlayStation 2 e PS1 (POPS) e padrões de pastas `ART/` + `CFG/`.

> [!NOTE]
> **Desenvolvimento Assistido por IA:** Inteligência Artificial (IA) foi utilizada como ferramenta de apoio na criação, desenvolvimento, documentação e testes deste projeto.

---

## Licença

Este projeto é distribuído sob a **Licença MIT** — consulte o arquivo [LICENSE](LICENSE) para detalhes.
