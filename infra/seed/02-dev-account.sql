-- Conta de desenvolvimento do Legends Idle (login: dev / senha: dev). Nunca usar em produção.
DELETE FROM `players`;
DELETE FROM `accounts`;
INSERT INTO `accounts` (`id`, `name`, `email`, `password`, `type`) VALUES (1, 'dev', 'dev@localhost', '34c6fceca75e456f25e7e99531e2425c6c1de443', 1);
INSERT INTO `players`
(`id`, `name`, `group_id`, `account_id`, `level`, `vocation`, `health`, `healthmax`, `experience`, `looktype`, `town_id`, `posx`, `posy`, `posz`, `conditions`, `cap`, `sex`) VALUES
(1, 'Aventureira', 1, 1, 1, 0, 150, 150, 0, 1, 1, 1012, 1009, 7, '', 400, 0);
