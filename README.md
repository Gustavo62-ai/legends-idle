# Legends Idle

MMORPG 2D com mecânicas idle (caça automática, caça offline, saque e poções automáticos,
progressão offline, crafting e economia entre jogadores), construído sobre motores livres da
família OpenTibia: [Canary](https://github.com/opentibiabr/canary) no servidor e
[OTClient](https://github.com/mehah/otclient) no cliente.

Todo o conteúdo do jogo é original: arte, mapas, criaturas, nomes e sistemas.
Nenhum arquivo, sprite, mapa ou texto do Tibia (CipSoft) pode entrar neste repositório;
o scanner em `tools/originality/` roda no CI para garantir isso.

## Estrutura

| Pasta | O que tem |
| --- | --- |
| `engine/server` | Motor do servidor (Canary, GPL-2.0). Só mudanças de motor. |
| `engine/client` | Motor do cliente (OTClient, MIT). Só mudanças de motor. |
| `content/` | Datapack do jogo: mundo, criaturas, NPCs, scripts. `content/core` é o núcleo Lua. |
| `art/source` | Arte original, um objeto por pasta (`asset.yaml` + PNGs). |
| `art/build` | Saída do compilador de assets, lida pelo cliente e pelo servidor. |
| `tools/assetc` | Compilador de assets: gera `appearances.dat`, folhas de sprites e `items.xml`. |
| `tools/artgen` | Geradores procedurais de arte. |
| `tools/mapgen` | Escritor de mapas `.otbm` e geradores de mapa. |
| `tools/originality` | Scanner que barra conteúdo do Tibia. |
| `infra/` | Docker Compose do banco, configuração do servidor e dados de desenvolvimento. |
| `docs/` | Documentação do projeto. |

Detalhes de como compilar e rodar estão em [docs/DESENVOLVIMENTO.md](docs/DESENVOLVIMENTO.md).
A origem e as licenças do motor estão em [engine/UPSTREAM.md](engine/UPSTREAM.md).

## Licença

O código do servidor em `engine/server` e tudo o que o servidor carrega seguem a GPL-2.0 do Canary.
O código do cliente em `engine/client` segue a licença MIT do OTClient.
A arte em `art/` é propriedade do projeto Legends Idle.
