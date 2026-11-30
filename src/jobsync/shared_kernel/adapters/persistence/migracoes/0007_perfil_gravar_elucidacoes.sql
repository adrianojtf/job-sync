-- Configuração do perfil: gravar nele o conteúdo novo aprovado na edição guiada por ATS (JOB-0049).
-- Perfis salvos antes desta migração ficam com a gravação ligada.
ALTER TABLE perfil_estruturado
    ADD COLUMN gravar_elucidacoes_no_perfil BOOLEAN NOT NULL DEFAULT TRUE;
