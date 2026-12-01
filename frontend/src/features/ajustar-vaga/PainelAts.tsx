import type { AchadoAts, AnaliseAts } from "../../api/tipos";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Panel } from "../../shared/ui/Panel";
import { ROTULO_DESTINO } from "./destinos";
import estilos from "./Resultados.module.css";

/** Destinos com adição rápida: conquista pede um resultado e contexto é um parágrafo único, ficam no "Elucidar e melhorar". */
const PODE_ADICIONAR: AchadoAts["destino"][] = ["SKILL", "RESPONSABILIDADE"];

interface Props {
  analise: AnaliseAts | null;
  /** Nota da análise anterior: com ela o painel mostra a variação depois de cada melhoria. */
  notaAnterior: number | null;
  carregando: boolean;
  erro: boolean;
  /** "Cargo - Empresa" de cada experiência do currículo, na ordem, para nomear a experiência alvo. */
  rotulosDasExperiencias: string[];
  aoReavaliar: () => void;
  /** O currículo foi alterado depois da avaliação mostrada: a nota ainda não reflete essas alterações. */
  desatualizada?: boolean;
  /** Quando informada, cada ponto de skill ou de responsabilidade ganha o botão + de adição rápida (JOB-0050). */
  aoAdicionar?: (achado: AchadoAts) => void;
}

/** Nota do ATS sobre o currículo em edição e os achados que guiam as melhorias (JOB-0049). */
export function PainelAts({
  analise,
  notaAnterior,
  carregando,
  erro,
  rotulosDasExperiencias,
  aoReavaliar,
  desatualizada = false,
  aoAdicionar,
}: Props) {
  const nota = analise?.nota ?? null;
  const achados = analise?.achados ?? [];
  return (
    <Panel
      titulo="Aderência ao ATS"
      subtitulo="Calculada no momento da última avaliação. Edite à vontade e use Reavaliar para atualizar a nota."
      acoes={
        <Button onClick={aoReavaliar} disabled={carregando}>
          Reavaliar
        </Button>
      }
    >
      <div aria-live="polite">
        {carregando && <p className={estilos.texto}>Avaliando o currículo…</p>}
        {analise && <Nota nota={nota} inconclusiva={analise.inconclusiva ?? nota === null} />}
        {analise && nota !== null && notaAnterior !== null && (
          <Variacao nota={nota} notaAnterior={notaAnterior} />
        )}
      </div>
      {desatualizada && (
        <Aviso tom="alerta">
          Você alterou o currículo depois desta avaliação. Clique em Reavaliar para atualizar a
          nota.
        </Aviso>
      )}
      {erro && (
        <Aviso tom="erro">
          Não foi possível avaliar o currículo agora. Você pode continuar editando e reavaliar
          depois.
        </Aviso>
      )}
      {analise && (
        <Achados
          achados={achados}
          rotulosDasExperiencias={rotulosDasExperiencias}
          aoAdicionar={aoAdicionar}
        />
      )}
    </Panel>
  );
}

function Nota({ nota, inconclusiva }: { nota: number | null; inconclusiva: boolean }) {
  if (nota === null || inconclusiva) {
    return (
      <div className={estilos.nota}>
        <span className={estilos.notaValor}>—</span>
        <span className={estilos.legenda}>
          Análise inconclusiva: a vaga não trouxe requisitos explícitos suficientes para calcular a
          nota.
        </span>
      </div>
    );
  }
  return (
    <div className={estilos.nota}>
      <span className={estilos.notaValor}>{nota}</span>
      <span className={estilos.legenda}>de 100</span>
    </div>
  );
}

function Variacao({ nota, notaAnterior }: { nota: number; notaAnterior: number }) {
  const diferenca = nota - notaAnterior;
  return (
    <p className={estilos.texto}>
      Antes: {notaAnterior}{" "}
      {diferenca === 0 ? (
        <span>sem variação</span>
      ) : (
        <strong>{diferenca > 0 ? `+${diferenca}` : String(diferenca)}</strong>
      )}
    </p>
  );
}

function Achados({
  achados,
  rotulosDasExperiencias,
  aoAdicionar,
}: {
  achados: AchadoAts[];
  rotulosDasExperiencias: string[];
  aoAdicionar?: (achado: AchadoAts) => void;
}) {
  if (achados.length === 0) {
    return <p className={estilos.texto}>Nenhum ponto a elucidar para esta vaga.</p>;
  }
  return (
    <>
      <h3 className={estilos.subtitulo}>O que o ATS apontou</h3>
      <ul className={estilos.achados}>
        {achados.map((achado) => {
          const experiencia =
            achado.indice_experiencia == null
              ? null
              : rotulosDasExperiencias[achado.indice_experiencia];
          return (
            <li key={achado.requisito} aria-label={achado.requisito} className={estilos.achado}>
              <div className={estilos.achadoTexto}>
                <strong>{achado.requisito}</strong>
                <small>
                  <span
                    className={`${estilos.tipo} ${achado.lacuna_real ? estilos.tipoLacuna : estilos.tipoAjuste}`}
                  >
                    {achado.lacuna_real ? "Lacuna real" : "Ajuste de redação"}
                  </span>
                  {ROTULO_DESTINO[achado.destino]}
                  {experiencia && <> · {experiencia}</>}
                </small>
              </div>
              {aoAdicionar && PODE_ADICIONAR.includes(achado.destino) && (
                <button
                  type="button"
                  className={estilos.mais}
                  aria-label={`Adicionar ${achado.requisito} ao currículo`}
                  onClick={() => aoAdicionar(achado)}
                >
                  +
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </>
  );
}
