# Desenvolvimento do Legends Idle

## Requisitos

- Linux (Ubuntu 24.04 testado) ou Windows 10/11 com Visual Studio 2022
- CMake, Ninja, um compilador C++20, Git, Python 3.11+
- Docker (para o banco MariaDB)
- [vcpkg](https://github.com/microsoft/vcpkg) em `VCPKG_ROOT`
- Python: `pip install grpcio-tools protobuf pyyaml pillow`

## 1. Arte e mapa

```bash
python3 tools/artgen/f0_basics.py      # desenha a arte da F0 em art/source
python3 tools/assetc/assetc.py         # gera art/build e content/core/items
python3 tools/assetc/test_assetc.py    # confere as folhas como o cliente lê
python3 tools/mapgen/f0_clareira.py    # gera content/world/clareira.otbm
```

## 2. Banco de dados

```bash
cd infra && docker compose up -d
```

Cria o banco `legends_idle` com o esquema do motor e a conta de desenvolvimento
`dev` / senha `dev`, com a personagem "Aventureira" na Clareira do Início.

## 3. Servidor

```bash
cd engine/server
cmake --preset linux-release
cmake --build --preset linux-release
```

Atrás de um proxy que bloqueia downloads de tarball do GitHub, use o script de download do
`tools/build`, que recria os arquivos via `git` e confere o SHA512 do vcpkg:

```bash
export VCPKG_OVERLAY_PORTS=$PWD/../../tools/build/vcpkg-overlay
export X_VCPKG_ASSET_SOURCES="x-script,$PWD/../../tools/build/vcpkg_fetch.sh {url} {sha512} {dst};x-block-origin"
```

### Chave RSA

O cliente traz a chave pública em `engine/client/modules/gamelib/const.lua` (`LEGENDS_RSA`).
A chave privada correspondente (`key.pem`) nunca vai para o repositório: peça ao responsável pelo projeto.
Para gerar um par novo: `openssl genrsa -traditional -out key.pem 1024`, e troque o módulo no cliente
(`openssl rsa -in key.pem -noout -modulus`, convertido para decimal).

### Rodar

```bash
mkdir -p run && cd run
ln -sfn ../content content
ln -sfn ../infra/server/config.lua config.lua
cp /caminho/da/key.pem key.pem
../engine/server/canary
```

O servidor está pronto quando aparece `Legends Idle server online!`.
Login na porta 7171, jogo na 7172.

## 4. Scanner de originalidade

```bash
python3 tools/originality/scan.py          # nosso conteúdo; precisa dar 0 problemas
python3 tools/originality/scan.py --all    # inclui o motor e mostra o débito restante
```

Nomes bloqueados ficam em `tools/originality/blocklist.txt`. Débito aceito por enquanto, em `debt.txt`.
