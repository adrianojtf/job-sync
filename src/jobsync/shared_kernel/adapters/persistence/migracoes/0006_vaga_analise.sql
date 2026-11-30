-- Análise da vaga guardada junto da descrição (JOB-0048).
-- As colunas são opcionais: vagas capturadas antes desta migração seguem sem análise.
ALTER TABLE vaga
    ADD COLUMN analise_json JSONB,
    ADD COLUMN analisada_em TIMESTAMPTZ;

-- O usuário pode excluir uma vaga manualmente; a candidatura criada a partir dela permanece.
ALTER TABLE candidatura
    DROP CONSTRAINT candidatura_vaga_id_fkey,
    ADD CONSTRAINT candidatura_vaga_id_fkey FOREIGN KEY (vaga_id) REFERENCES vaga(id) ON DELETE SET NULL;
