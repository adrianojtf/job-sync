import type { AnaliseAts } from "../../api/tipos";
import estilos from "./Resultados.module.css";

const CATEGORIAS: Record<string, string> = {
  TECNOLOGIA: "tecnologia",
  FERRAMENTA: "ferramenta",
  HABILIDADE: "habilidade",
  METODOLOGIA: "metodologia",
  OUTRA: "outra",
};

const AVISOS: Record<string, (requisito: string) => string> = {
  IDIOMA_NAO_COMPROVADO: (requisito) => `Idioma não comprovado no currículo: ${requisito}.`,
  IDIOMA_ABAIXO_DO_NIVEL: (requisito) =>
    `${requisito}: o nível informado está abaixo do exigido pela vaga.`,
  IDIOMA_SEM_NIVEL_CEFR: (requisito) =>
    `${requisito}: a vaga exige nível CEFR e o perfil não informa um. Informe o nível no perfil, se souber.`,
  VERSAO_NAO_CITADA: (requisito) =>
    `${requisito}: a vaga pede esta versão e o currículo não a cita. Cite só se você a usou.`,
  SOFT_SKILL_SEM_EVIDENCIA: (requisito) => `Sem evidência no currículo: ${requisito}.`,
  ANOS_NAO_CALCULAVEIS: () =>
    "Não foi possível calcular os anos de experiência: o currículo não traz períodos com datas.",
};

/** Nota ATS, requisitos não cobertos e sugestões (JOB-0005); sem nota, a análise é inconclusiva (JOB-0048). */
interface Props {
  analise: Pick<AnaliseAts, "nota" | "requisitos_faltantes" | "sugestoes"> &
    Partial<
      Pick<
        AnaliseAts,
        "inconclusiva" | "alertas" | "anos_calculados" | "ajustes_de_redacao" | "lacunas"
      >
    >;
  /** A candidatura em vaga externa não gera sugestões: a seção fica oculta. */
  mostrarSugestoes?: boolean;
}

export function AnaliseAtsResultado({ analise, mostrarSugestoes = true }: Props) {
  const requisitos = analise.requisitos_faltantes ?? [];
  const sugestoes = analise.sugestoes ?? [];
  const ajustes = analise.ajustes_de_redacao ?? [];
  const lacunas = analise.lacunas ?? [];
  const separadas = ajustes.length > 0 || lacunas.length > 0;
  const alertas = analise.alertas ?? [];
  const semNota = analise.nota == null;
  return (
    <div aria-live="polite">
      <div className={estilos.nota}>
        {semNota ? (
          <>
            <span className={estilos.notaValor}>—</span>
            <span className={estilos.legenda}>
              Análise inconclusiva: a vaga não trouxe requisitos explícitos suficientes para
              calcular a nota.
            </span>
          </>
        ) : (
          <>
            <span className={estilos.notaValor}>{analise.nota}</span>
            <span className={estilos.legenda}>
              de 100 · estimativa baseada nos requisitos explícitos da vaga
            </span>
          </>
        )}
      </div>
      {analise.anos_calculados != null && (
        <p className={estilos.texto}>
          Experiência em desenvolvimento calculada pelas datas:{" "}
          {analise.anos_calculados.toLocaleString("pt-BR")} anos.
        </p>
      )}

      <h3 className={estilos.subtitulo}>Requisitos não encontrados no currículo</h3>
      {requisitos.length === 0 ? (
        <p className={estilos.texto}>Todos os requisitos explícitos foram encontrados.</p>
      ) : (
        <ul className={estilos.requisitos}>
          {requisitos.map((requisito) => (
            <li key={requisito.nome} className={estilos.requisito}>
              <span>{requisito.nome}</span>
              <span className={estilos.categoria}>
                {CATEGORIAS[requisito.categoria] ?? requisito.categoria}
              </span>
            </li>
          ))}
        </ul>
      )}

      {alertas.length > 0 && (
        <>
          <h3 className={estilos.subtitulo}>Avisos</h3>
          <ul className={estilos.lista}>
            {alertas.map((alerta) => (
              <li key={`${alerta.tipo}-${alerta.requisito}`}>
                {(AVISOS[alerta.tipo] ?? (() => alerta.tipo))(alerta.requisito ?? "")}
              </li>
            ))}
          </ul>
        </>
      )}

      {mostrarSugestoes && (
        <>
          <h3 className={estilos.subtitulo}>Sugestões</h3>
          {separadas ? (
            <>
              <ListaDeSugestoes titulo="Ajustes de redação" itens={ajustes} />
              <ListaDeSugestoes titulo="Lacunas reais (nada a reescrever)" itens={lacunas} />
            </>
          ) : sugestoes.length === 0 ? (
            <p className={estilos.texto}>Nenhuma sugestão adicional.</p>
          ) : (
            <ul className={estilos.lista}>
              {sugestoes.map((sugestao) => (
                <li key={sugestao}>{sugestao}</li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

function ListaDeSugestoes({ titulo, itens }: { titulo: string; itens: string[] }) {
  if (itens.length === 0) return null;
  return (
    <>
      <h4 className={estilos.texto}>{titulo}</h4>
      <ul className={estilos.lista}>
        {itens.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </>
  );
}
