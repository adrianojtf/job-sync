import type { AvaliacaoCoerencia } from "../../api/tipos";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Panel } from "../../shared/ui/Panel";
import { secoesComChave, type ChaveDaSecao } from "./coerencia-por-secao";
import type { ErroDaCoerencia } from "./use-coerencia-do-rascunho";
import estilos from "./PainelCoerencia.module.css";

interface Props {
  avaliacao: AvaliacaoCoerencia | null;
  /** Score geral da avaliação anterior: com ele o painel mostra a variação. */
  scoreAnterior: number | null;
  carregando: boolean;
  erro: ErroDaCoerencia | null;
  /** Seções editadas depois da avaliação mostrada. */
  secoesDesatualizadas: ReadonlySet<ChaveDaSecao>;
  aoAvaliar: () => void;
  aoIrParaSecao: (chave: ChaveDaSecao) => void;
}

/** Score a partir do qual o nível é "Alta"; abaixo do limite de atenção (60) o nível é "Baixa". */
const LIMITE_ALTA = 80;
const LIMITE_MEDIA = 60;

function nivelDoScore(score: number): "Alta" | "Média" | "Baixa" {
  if (score >= LIMITE_ALTA) return "Alta";
  return score >= LIMITE_MEDIA ? "Média" : "Baixa";
}

/**
 * Coerência do rascunho com o perfil e a vaga (JOB-0052). É um aviso: o score baixo nunca impede
 * salvar nem gerar o PDF. O nível aparece sempre em texto, não só pela cor.
 */
export function PainelCoerencia({
  avaliacao,
  scoreAnterior,
  carregando,
  erro,
  secoesDesatualizadas,
  aoAvaliar,
  aoIrParaSecao,
}: Props) {
  const desatualizada = avaliacao !== null && secoesDesatualizadas.size > 0;
  return (
    <Panel
      titulo="Coerência do currículo"
      subtitulo="Mede se o texto é coerente com o seu perfil e com a vaga, sem verificação factual externa. A confirmação dos fatos é sua."
      acoes={
        <Button onClick={aoAvaliar} carregando={carregando}>
          {avaliacao ? "Reavaliar" : "Avaliar"}
        </Button>
      }
    >
      <div aria-live="polite">
        {carregando && <p className={estilos.texto}>Avaliando a coerência do currículo…</p>}
        {avaliacao && (
          <>
            <div className={estilos.nota}>
              <span className={estilos.notaValor}>{avaliacao.score_geral}</span>
              <span className={estilos.legenda}>de 100</span>
            </div>
            {scoreAnterior !== null && (
              <Variacao score={avaliacao.score_geral} scoreAnterior={scoreAnterior} />
            )}
          </>
        )}
      </div>
      {desatualizada && (
        <Aviso tom="alerta">
          Avaliação desatualizada: você alterou o currículo depois dela. Clique em Reavaliar para
          atualizar.
        </Aviso>
      )}
      {erro && <Aviso tom="erro">{MENSAGEM_DE_ERRO[erro]}</Aviso>}
      {avaliacao && (
        <Secoes
          avaliacao={avaliacao}
          secoesDesatualizadas={secoesDesatualizadas}
          aoIrParaSecao={aoIrParaSecao}
        />
      )}
    </Panel>
  );
}

const MENSAGEM_DE_ERRO: Record<ErroDaCoerencia, string> = {
  indisponivel:
    "O serviço de avaliação está indisponível agora. Você pode continuar editando e tentar de novo depois.",
  falha:
    "Não foi possível avaliar o currículo agora. Você pode continuar editando e tentar de novo depois.",
};

function Variacao({ score, scoreAnterior }: { score: number; scoreAnterior: number }) {
  const diferenca = score - scoreAnterior;
  return (
    <p className={estilos.texto}>
      Antes: {scoreAnterior}{" "}
      {diferenca === 0 ? (
        <span>sem variação</span>
      ) : (
        <strong>{diferenca > 0 ? `+${diferenca}` : String(diferenca)}</strong>
      )}
    </p>
  );
}

function Secoes({
  avaliacao,
  secoesDesatualizadas,
  aoIrParaSecao,
}: Pick<Props, "avaliacao" | "secoesDesatualizadas" | "aoIrParaSecao"> & {
  avaliacao: AvaliacaoCoerencia;
}) {
  return (
    <ul className={estilos.secoes}>
      {secoesComChave(avaliacao.secoes).map(({ secao, chave }) => {
        return (
          <li key={chave} className={estilos.secao}>
            <div className={estilos.linha}>
              {chave === "rascunho_inteiro" ? (
                <strong>{secao.rotulo}</strong>
              ) : (
                <button
                  type="button"
                  className={estilos.irParaSecao}
                  onClick={() => aoIrParaSecao(chave)}
                >
                  {secao.rotulo}
                </button>
              )}
              <span className={estilos.resultado}>
                {secao.score} · {nivelDoScore(secao.score)}
              </span>
            </div>
            {secao.sinalizada && (
              <p className={estilos.revisar}>
                <strong>Revisar esta seção</strong>
              </p>
            )}
            {secao.sinalizada && secao.acoes_sugeridas.length > 0 && (
              <ul className={estilos.acoes}>
                {secao.acoes_sugeridas.map((acao) => (
                  <li key={acao}>{acao}</li>
                ))}
              </ul>
            )}
            {secoesDesatualizadas.has(chave) && (
              <p className={estilos.desatualizada}>Esta seção mudou: nota desatualizada.</p>
            )}
          </li>
        );
      })}
    </ul>
  );
}
