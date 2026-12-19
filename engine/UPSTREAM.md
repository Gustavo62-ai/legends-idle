# Origem do código do motor

| Pasta | Projeto | Licença | Commit importado | Data |
| --- | --- | --- | --- | --- |
| `engine/server` | [opentibiabr/canary](https://github.com/opentibiabr/canary) | GPL-2.0 | `3376109` | 2026-12-19 |
| `engine/client` | [mehah/otclient](https://github.com/mehah/otclient) | MIT | `c689da8` | 2026-12-11 |

Os dois foram importados como cópia (sem histórico) e alterados para o Legends Idle.
Os arquivos `LICENSE` originais ficam em cada pasta e não podem ser removidos.

## O que foi removido na importação

- `engine/server/data-canary/` e `engine/server/data-otservbr-global/`: mapas, monstros, NPCs e missões do Tibia.
- `engine/server/data/items/appearances.dat`: catálogo de objetos extraído do cliente oficial.
- `engine/server/key.pem`: chave RSA pública de exemplo.
- `engine/client/mods/game_bot/`: bot do lado do cliente (o idle do Legends Idle roda no servidor).
- `engine/client/mods/client_mods/mods.otmod`: `game_bot` saiu da lista `load-later`. A pasta `mods` tem um `.gitignore` com `*` no upstream; os arquivos dela entram aqui com `git add -f`.
- `engine/client/init.lua`: servidor padrão é o login HTTP local (`http://127.0.0.1:8088/login`).

## O que foi alterado

- Cliente: nome do aplicativo, chave RSA própria (`modules/gamelib/const.lua`), lista de servidores
  e download automático de assets de terceiros desligado (`init.lua`).
- Servidor: nenhum arquivo de código alterado ainda. O jogo roda com o núcleo de dados de `content/core`.

## Como trazer correções do upstream

1. Clonar o upstream no commit novo em uma pasta temporária.
2. `diff -r` contra o commit listado acima para ver só o que mudou lá.
3. Aplicar esse diff aqui, revisar com `tools/originality/scan.py --all` e atualizar esta tabela.
