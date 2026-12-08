-- Título profissional e contato do candidato no perfil (JOB-0053).
-- O tipo da experiência, os produtos, a origem das skills e o nível CEFR dos idiomas ficam nas colunas JSONB
-- já existentes; o repositório lê o formato antigo (skills em lista de textos, sem tipo nem CEFR).
-- Perfis salvos antes desta migração ficam sem título e sem contato.
ALTER TABLE perfil_estruturado
    ADD COLUMN titulo_profissional TEXT NOT NULL DEFAULT '',
    ADD COLUMN telefone TEXT NOT NULL DEFAULT '',
    ADD COLUMN cidade TEXT NOT NULL DEFAULT '',
    ADD COLUMN uf TEXT NOT NULL DEFAULT '';
