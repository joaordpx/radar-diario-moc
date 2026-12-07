-- Roda uma vez, quando o volume do Postgres é criado (docker-entrypoint-initdb.d).
-- Banco separado para os testes de integração: eles apagam tudo nele a cada teste.
CREATE DATABASE radar_test;
