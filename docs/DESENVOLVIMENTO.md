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

Sobe o MariaDB (banco `legends_idle`, com o esquema do motor) e o servidor de login HTTP
(`opentibiabr/login-server`, porta 8088). Conta de desenvolvimento: e-mail `dev@localhost`,
senha `dev`, com a personagem "Aventureira" na Clareira do Início.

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

O servidor está pronto quando aparece `Legends Idle server online!`. O jogo fica na porta 7172.
O login é pelo servidor HTTP na 8088: no protocolo 15.25 o cliente manda o nome do mundo antes
do pacote de login, e o login por socket na 7171 não funciona.

## 3b. Cliente

```bash
cd engine/client
export VCPKG_OVERLAY_PORTS=$PWD/../../tools/build/vcpkg-overlay-client
cmake --preset linux-release
cmake --build --preset linux-release
```

Os assets chegam em `engine/client/data/things/1525/` pelo `assetc.py` (passo 1). O cliente já
abre apontando para `http://127.0.0.1:8088/login`: basta entrar com `dev@localhost` / `dev`.

### Teste automático de login

Sem tela, com `Xvfb :99` rodando, copie um script de teste para `engine/client/legendsidlerc.lua`
(o cliente executa esse arquivo no início, se existir), rode `DISPLAY=:99 ./otclient` e apague o
script depois. O teste da F0 preenche o formulário, entra com a Aventureira, anda cinco passos e
tira uma captura em `~/.local/share/legendsidle/.legendsidle/`.

## 4. Scanner de originalidade

```bash
python3 tools/originality/scan.py          # nosso conteúdo; precisa dar 0 problemas
python3 tools/originality/scan.py --all    # inclui o motor e mostra o débito restante
```

Nomes bloqueados ficam em `tools/originality/blocklist.txt`. Débito aceito por enquanto, em `debt.txt`.
