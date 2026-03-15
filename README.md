# I.M.P-Node

**I.M.P-Node** — *Information Management Personality Node* — is a retro-futurist desktop companion and modular AI shell with:
- multi-core personality routing
- CRT companion presentation
- NetMap / server routing
- local-first repository intelligence
- native GGUF model support
- RPG / progression / faction / familiar systems
- optional Hugging Face / GitHub repository ingestion

## Current package
This repository is prepared from the merged **Phase47 host** + **Phase64 donor** line and includes:
- EXE launcher build scaffolding
- native GGUF model folder support
- repository download / selection flow
- Astra primary-speaker lock
- internal shell clock
- expanded NetMap catalog

## Quick start
### Run from source
```powershell
python run_imp_node.py
```

### Build Windows EXE
```powershell
build_exe_launcher.bat
```

Expected output:
```powershell
dist\IMP-Node\IMP-Node.exe
```

## Project folders
- `models/` — place local `.gguf` files here
- `repos/` — downloaded / tracked repositories
- `characters/` — character cards and persona sources
- `core_dialogue_repository/` — dialogue packs and intents
- `systems/` — engine modules
- `assets/` — UI and presentation assets

## Native GGUF support
IMP-Node supports local GGUF loading through `llama-cpp-python` directly.

1. Put a `.gguf` file into `models/`
2. Open **Intelligence**
3. Refresh libraries
4. Select the GGUF model
5. Load native model

## GitHub publishing checklist
1. Create a new GitHub repository
2. Upload the contents of this folder
3. Keep `.gitignore` as included
4. Do **not** commit local GGUF files, downloaded repos, or secrets
5. Add release notes from `CHANGELOG_GITHUB.md`

## Recommended first commit
```powershell
git init
git add .
git commit -m "Initial Phase47+Phase64 merged GitHub-ready build"
```

## Notes
- Native GGUF requires `llama-cpp-python`
- EXE packaging uses PyInstaller
- Large model files should be distributed separately, not committed to GitHub
