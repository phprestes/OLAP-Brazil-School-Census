// Gera apresentacao.pptx e, se o LibreOffice estiver instalado, apresentacao.pdf.
// Uso: npm install pptxgenjs react-icons react react-dom sharp && node gerar_slides.js
const path = require("path");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const Md = require("react-icons/md");

// Paleta do padrão digital de governo (gov.br): fundo branco, azul, verde e amarelo
const COR = {
  azul: "1351B4",
  azulEscuro: "071D41",
  azulClaro: "DBE8FB",
  fundoCard: "F3F6FB",
  verde: "168821",
  verdeClaro: "E3F5E1",
  amarelo: "FFCD07",
  amareloClaro: "FFF5C2",
  texto: "333333",
  cinza: "636363",
  linha: "CCCCCC",
  branco: "FFFFFF",
};

const THEME = {
  name: "Dados Abertos",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: COR.texto, lt1: COR.branco, dk2: COR.azulEscuro, lt2: COR.fundoCard,
    accent1: COR.azul, accent2: COR.verde, accent3: COR.amarelo,
    accent4: "155BCB", accent5: COR.cinza, accent6: "E52207",
    hlink: COR.azul, folHlink: "0C326F",
  },
};

const W = 13.333;
const M = 0.6;

// Atributos das dimensões, como no relatório
const DIM = {
  tempo: ["chaveTempo (PK)", "ano", "tipoAno", "fase"],
  escola: ["chaveEscola (PK)", "coEntidade", "nomeEscola", "zona", "dependencia", "esfera", "codMunicipio", "municipio", "uf", "regiao", "pais"],
  etapa: ["chaveEtapa (PK)", "etapaDetalhada", "nivel", "faixaEtariaReferencia"],
  infraestrutura: ["chaveInfraestrutura (PK)", "temBiblioteca", "temLabCiencias", "temLabInformatica", "temQuadra", "temInternet", "temBandaLarga", "…"],
  grupoAdequacao: ["chaveGrupoAdequacao (PK)", "grupo", "descricao"],
  faixaEtaria: ["chaveFaixaEtaria (PK)", "idade", "faixaEscolar", "etapaReferencia"],
  localizacao: ["chaveLocalizacao (PK)", "codMunicipio", "municipio", "uf", "regiao", "pais"],
};
const CHAVE = { tempo: "chaveTempo", escola: "chaveEscola", etapa: "chaveEtapa", infraestrutura: "chaveInfraestrutura", grupoAdequacao: "chaveGrupoAdequacao", faixaEtaria: "chaveFaixaEtaria", localizacao: "chaveLocalizacao" };

async function icone(nome, cor, tamanho = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Md[nome], { color: "#" + cor, size: tamanho }));
  const buf = await sharp(Buffer.from(svg)).resize(tamanho, tamanho).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

function defineLayouts(pres) {
  pres.defineSlideMaster({
    title: "CAPA",
    background: { color: COR.branco },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.9, w: 7.4, h: 0.5, fontSize: 14, bold: true, color: COR.azul, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: M, y: 1.5, w: 7.4, h: 2.4, fontSize: 40, bold: true, color: COR.azulEscuro, align: "left", valign: "top", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: M, y: 4.1, w: 7.4, h: 2.6, fontSize: 16, color: COR.texto, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTEUDO",
    background: { color: COR.branco },
    margin: [0.5, M, 0.8, M],
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.35, w: 9, h: 0.35, fontSize: 12, bold: true, color: COR.azul, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.7, w: W - 2 * M, h: 0.8, fontSize: 30, bold: true, color: COR.azulEscuro, align: "left", valign: "top", margin: 0 }, text: "" } },
      { text: { text: "Data Warehouse do Censo Escolar · SCC0245 · ICMC/USP", options: { x: M, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: COR.cinza, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: COR.cinza, align: "right" },
  });
}

function card(slide, x, y, w, h, cor = COR.fundoCard, nome = "card") {
  slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.12, fill: { color: cor }, line: { color: cor }, objectName: nome });
}

async function circuloIcone(slide, nome, x, y, d, fundo, corIcone) {
  slide.addShape("ellipse", { x, y, w: d, h: d, fill: { color: fundo }, line: { color: fundo }, objectName: "circulo " + nome });
  const pad = d * 0.22;
  slide.addImage({ data: await icone(nome, corIcone), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, altText: nome });
}

function texto(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, color: COR.texto, fontSize: 14, valign: "top" }, o));
}

function linha(slide, x1, y1, x2, y2, cor = COR.azulEscuro, largura = 1.25) {
  const o = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.01), h: Math.max(Math.abs(y2 - y1), 0.001), line: { color: cor, width: largura } };
  // a linha padrão vai do canto superior esquerdo ao inferior direito
  if ((x2 - x1) * (y2 - y1) < 0) o.flipV = true;
  slide.addShape("line", o);
}

// Desenha um esquema estrela na notação das aulas: dimensões brancas, fato verde, medidas em azul
function estrela(s, fato, esquerda, direita, medidas) {
  const rx = M, ry = 1.75, rw = 8.4, rh = 4.95;
  const fw = 2.6, dw = 2.25, lh = 0.18;
  const chaves = esquerda.concat(direita).map((d) => CHAVE[d]);
  const linhasFato = chaves.length + medidas.length;
  const fh = linhasFato * 0.2 + 0.35;
  const fx = rx + (rw - fw) / 2, fy = ry + 0.3 + (rh - 0.3 - fh) / 2;
  const caixas = [];
  const coluna = (lista, x) => {
    const alturas = lista.map((d) => DIM[d].length * lh + 0.2);
    const total = alturas.reduce((a, b) => a + b, 0) + 0.35 * lista.length + 0.3 * (lista.length - 1);
    let y = ry + (rh - total) / 2 + 0.35;
    lista.forEach((d, i) => { caixas.push({ d, x, y, h: alturas[i] }); y += alturas[i] + 0.35 + 0.3; });
  };
  coluna(esquerda, rx);
  coluna(direita, rx + rw - dw);
  // linhas antes das caixas, para ficarem atrás
  for (const c of caixas) {
    const esq = c.x < fx;
    const xd = esq ? c.x + dw : c.x;
    const yd = c.y + c.h / 2;
    const xf = esq ? fx : fx + fw;
    const yf = Math.min(Math.max(yd, fy + 0.25), fy + fh - 0.25);
    linha(s, xd, yd, xf, yf);
  }
  for (const c of caixas) {
    texto(s, c.d, { x: c.x, y: c.y - 0.3, w: dw, h: 0.26, fontSize: 11, italic: true, color: COR.azul, align: "center" });
    s.addText(DIM[c.d].join("\n"), { x: c.x, y: c.y, w: dw, h: c.h, fontSize: 10, color: COR.texto, align: "center", valign: "middle", fill: { color: COR.branco }, line: { color: COR.azulEscuro, width: 1 }, isTextBox: true, margin: 0.04, objectName: "dimensao " + c.d });
  }
  texto(s, fato, { x: fx, y: fy - 0.3, w: fw, h: 0.26, fontSize: 11, italic: true, color: COR.azul, align: "center" });
  const runs = chaves.map((k) => ({ text: k + " (PK, FK)", options: { breakLine: true } }))
    .concat(medidas.map((m, i) => ({ text: m, options: { bold: true, color: COR.azul, breakLine: i < medidas.length - 1 } })));
  s.addText(runs, { x: fx, y: fy, w: fw, h: fh, fontSize: 11, color: COR.texto, align: "center", valign: "middle", fill: { color: COR.verdeClaro }, line: { color: COR.verde, width: 1.25 }, isTextBox: true, margin: 0.05, objectName: "fato " + fato });
}

// Painel lateral das estrelas: grão, medidas, agregação, fonte e consultas
function painelEstrela(s, itens) {
  const x = 9.35, y = 1.75, w = W - M - x, h = 4.95;
  card(s, x, y, w, h);
  const runs = [];
  itens.forEach(([rotulo, valor], i) => {
    runs.push({ text: rotulo, options: { bold: true, color: COR.azulEscuro, fontSize: 13, breakLine: true } });
    runs.push({ text: valor, options: { fontSize: 13, color: COR.texto, breakLine: i < itens.length - 1, paraSpaceAfter: 9 } });
  });
  texto(s, runs, { x: x + 0.25, y: y + 0.25, w: w - 0.5, h: h - 0.5 });
}

// Gráfico de barras desenhado com formas, para mostrar decimais com vírgula em qualquer visualizador
function barras(s, x, y, w, h, rotulos, valores, max, cor, casas, titulo, referencia) {
  texto(s, titulo, { x, y, w, h: 0.35, fontSize: 14, bold: true, color: COR.azulEscuro });
  const top = y + 0.55, base = y + h - 0.4, alt = base - top;
  const n = valores.length, passo = w / n, bw = Math.min(0.9, passo * 0.55);
  if (referencia !== undefined) {
    const yr = base - (referencia / max) * alt;
    s.addShape("line", { x, y: yr, w, h: 0, line: { color: COR.cinza, width: 1, dashType: "dash" } });
    texto(s, referencia + "%", { x: x - 0.55, y: yr - 0.13, w: 0.5, h: 0.25, fontSize: 11, color: COR.cinza, align: "right" });
  }
  valores.forEach((v, i) => {
    const bh = Math.max((v / max) * alt, 0.02);
    const bx = x + i * passo + (passo - bw) / 2;
    s.addShape("rect", { x: bx, y: base - bh, w: bw, h: bh, fill: { color: cor }, line: { color: cor }, objectName: "barra " + rotulos[i] });
    texto(s, v.toFixed(casas).replace(".", ","), { x: bx - 0.3, y: base - bh - 0.3, w: bw + 0.6, h: 0.26, fontSize: 12, bold: true, align: "center" });
    texto(s, rotulos[i], { x: x + i * passo, y: base + 0.08, w: passo, h: 0.3, fontSize: 12, align: "center", color: COR.texto });
  });
  s.addShape("line", { x, y: base, w, h: 0, line: { color: COR.cinza, width: 1 } });
}

function tabela(s, cab, linhas, o) {
  const hdr = cab.map((t) => ({ text: t, options: { bold: true, color: COR.branco, fill: { color: COR.azul } } }));
  const corpo = linhas.map((l, i) => l.map((v, j) => ({ text: v, options: { bold: j === 0, color: j === 0 ? COR.azulEscuro : COR.texto, fill: { color: i % 2 ? COR.branco : COR.fundoCard } } })));
  s.addTable([hdr].concat(corpo), Object.assign({ fontFace: "Arial", border: { type: "solid", pt: 0.5, color: COR.linha }, valign: "middle", margin: [0.04, 0.1, 0.04, 0.1] }, o));
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Data Warehouse do Censo Escolar";
  pres.author = "Larissa Duarte, Laura Medeiros, Luysa Gonçalves, Pedro Prestes";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  defineLayouts(pres);
  const nova = (secao) => pres.addSlide({ masterName: "CONTEUDO", sectionTitle: secao });

  // ================================================================ PARTE 1 · problema e escopo
  let sec = "Problema e escopo";
  pres.addSection({ title: sec });

  // 1 capa
  let s = pres.addSlide({ masterName: "CAPA", sectionTitle: sec });
  s.addText("SCC0245 · PROCESSAMENTO ANALÍTICO DE DADOS · ICMC/USP", { placeholder: "kicker" });
  s.addText("Data Warehouse do Censo Escolar da Educação Básica", { placeholder: "title" });
  s.addText([
    { text: "Primeira entrega · Profa. Cristina Dutra de Aguiar", options: { color: COR.cinza, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Larissa Pires Moreira Rocha Duarte", options: { breakLine: true } },
    { text: "Laura Pazini Medeiros", options: { breakLine: true } },
    { text: "Luysa de Souza Gonçalves", options: { breakLine: true } },
    { text: "Pedro Henrique de Sousa Prestes", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "São Carlos, 29 de outubro de 2026", options: { color: COR.cinza } },
  ], { placeholder: "body" });
  const tiles = [
    { x: 8.7, y: 1.2, cor: COR.azul, ic: "MdSchool", ci: COR.branco },
    { x: 10.8, y: 1.2, cor: COR.amarelo, ic: "MdBarChart", ci: COR.azulEscuro },
    { x: 8.7, y: 3.3, cor: COR.verde, ic: "MdGroups", ci: COR.branco },
    { x: 10.8, y: 3.3, cor: COR.azulEscuro, ic: "MdMap", ci: COR.branco },
  ];
  const desenhaTiles = async (sl) => {
    for (const t of tiles) {
      sl.addShape("roundRect", { x: t.x, y: t.y, w: 1.9, h: 1.9, rectRadius: 0.2, fill: { color: t.cor }, line: { color: t.cor }, objectName: "tile" });
      sl.addImage({ data: await icone(t.ic, t.ci), x: t.x + 0.5, y: t.y + 0.5, w: 0.9, h: 0.9, altText: t.ic });
    }
  };
  await desenhaTiles(s);
  texto(s, "Dados públicos do INEP e do IBGE", { x: 8.7, y: 5.4, w: 4.0, h: 0.4, fontSize: 12, color: COR.cinza });
  s.addNotes("Parte 1 (0:20). Apresentar o grupo e o tema: um data warehouse do Censo Escolar, com foco em São Carlos e escopo configurável para qualquer município, estado ou o país.");

  // 2 problema
  s = nova(sec);
  s.addText("PARTE 1 · O PROBLEMA", { placeholder: "kicker" });
  s.addText("A informação existe, mas não conversa entre si", { placeholder: "title" });
  const pontos = [
    { ic: "MdSchool", t: "Um censo anual de todas as escolas", d: "O Censo Escolar do INEP cobre todas as escolas públicas e privadas do país, todo ano." },
    { ic: "MdLayers", t: "Espalhada em várias bases", d: "Matrícula, fluxo, aprendizagem e população ficam em arquivos, formatos e anos diferentes." },
    { ic: "MdPersonSearch", t: "Difícil de cruzar para decidir", d: "Um gestor municipal não consegue juntar, escola a escola, resultado, fluxo e professores." },
  ];
  for (let i = 0; i < pontos.length; i++) {
    const p = pontos[i], y = 1.85 + i * 1.6;
    await circuloIcone(s, p.ic, M, y, 0.8, COR.azul, COR.branco);
    texto(s, p.t, { x: M + 1.05, y: y, w: 6.0, h: 0.4, fontSize: 18, bold: true, color: COR.azulEscuro });
    texto(s, p.d, { x: M + 1.05, y: y + 0.45, w: 6.0, h: 0.8, fontSize: 15 });
  }
  card(s, 7.9, 1.85, 4.83, 4.7, COR.azulEscuro, "pergunta");
  texto(s, "UMA PERGUNTA REAL DE GESTÃO", { x: 8.25, y: 2.15, w: 4.2, h: 0.35, fontSize: 12, bold: true, color: COR.amarelo });
  texto(s, "Quais escolas têm IDEB baixo, abandono alto e muitas disciplinas dadas por professores sem formação adequada?", { x: 8.25, y: 2.7, w: 4.2, h: 2.4, fontSize: 20, bold: true, color: COR.branco });
  texto(s, "Responder exige cruzar três bases do INEP, escola por escola. É isso que o data warehouse resolve.", { x: 8.25, y: 5.2, w: 4.2, h: 1.1, fontSize: 13, color: COR.azulClaro });
  s.addNotes("Parte 1 (1:15). O Censo Escolar cobre todas as escolas, todo ano. Mas matrícula, fluxo, aprendizagem e população estão em bases diferentes, com formatos e anos diferentes. Um gestor não consegue cruzar isso escola a escola. Exemplo de pergunta real: quais escolas têm IDEB baixo, abandono alto e professores sem formação adequada? É o que o data warehouse responde.");

  // 3 decisões
  s = nova(sec);
  s.addText("PARTE 1 · MOTIVAÇÃO", { placeholder: "kicker" });
  s.addText("O modelo parte das decisões de gestão", { placeholder: "title" });
  const decisoes = [
    { ic: "MdChildCare", t: "Planejar vagas e turmas", d: "onde a matrícula é baixa para a população na idade da etapa", q: "Q1 · Q6" },
    { ic: "MdHandshake", t: "Repartir responsabilidades", d: "que parcela de cada etapa cada rede atende", q: "Q4" },
    { ic: "MdGroups", t: "Professores e salas", d: "turmas, vínculos docentes e turmas por sala", q: "Q3 · Q7" },
    { ic: "MdTrendingDown", t: "Corrigir o fluxo escolar", d: "onde o abandono e a distorção idade-série se concentram", q: "Q2" },
    { ic: "MdFactCheck", t: "Priorizar escolas", d: "IDEB baixo, fluxo ruim e formação docente inadequada", q: "Q5" },
    { ic: "MdConstruction", t: "Investir em infraestrutura", d: "resultado conforme biblioteca, laboratório, internet", q: "Q8" },
  ];
  for (let i = 0; i < decisoes.length; i++) {
    const d = decisoes[i], col = i % 3, lin = Math.floor(i / 3);
    const x = M + col * 4.12, y = 1.85 + lin * 2.45, w = 3.85, h = 2.2;
    card(s, x, y, w, h);
    await circuloIcone(s, d.ic, x + 0.3, y + 0.3, 0.75, COR.azul, COR.branco);
    texto(s, d.q, { x: x + w - 1.35, y: y + 0.4, w: 1.05, h: 0.4, fontSize: 13, bold: true, color: COR.verde, align: "right" });
    texto(s, d.t, { x: x + 0.3, y: y + 1.15, w: w - 0.6, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
    texto(s, d.d, { x: x + 0.3, y: y + 1.55, w: w - 0.6, h: 0.6, fontSize: 13, color: COR.cinza });
  }
  s.addNotes("Parte 1 (1:05). O modelo partiu das decisões, não dos dados: planejar vagas, repartir responsabilidades entre redes, dimensionar professores e salas, corrigir o fluxo escolar, priorizar escolas e orientar investimento em infraestrutura. Cada decisão vira uma consulta, da Q1 à Q8.");

  // 4 fontes e grão
  s = nova(sec);
  s.addText("PARTE 1 · DADOS", { placeholder: "kicker" });
  s.addText("Quatro fontes públicas e um grão comum", { placeholder: "title" });
  const fontes = [
    { f: "F1", ic: "MdSchool", n: "Censo Escolar (INEP)", d: "matrícula, turmas, docentes e infraestrutura" },
    { f: "F2", ic: "MdInsights", n: "Indicadores Educacionais (INEP)", d: "rendimento, distorção e formação docente" },
    { f: "F3", ic: "MdStars", n: "IDEB por escola (INEP)", d: "notas, aprovação e Ideb" },
    { f: "F4", ic: "MdMap", n: "IBGE", d: "população por idade e município" },
  ];
  for (let i = 0; i < fontes.length; i++) {
    const f = fontes[i], y = 1.85 + i * 1.18;
    card(s, M, y, 6.6, 1.0);
    await circuloIcone(s, f.ic, M + 0.2, y + 0.15, 0.7, i < 3 ? COR.azul : COR.verde, COR.branco);
    texto(s, f.f, { x: M + 1.1, y: y + 0.15, w: 0.6, h: 0.7, fontSize: 20, bold: true, color: i < 3 ? COR.azul : COR.verde, valign: "middle" });
    texto(s, f.n, { x: M + 1.75, y: y + 0.15, w: 4.7, h: 0.35, fontSize: 15, bold: true, color: COR.azulEscuro });
    texto(s, f.d, { x: M + 1.75, y: y + 0.52, w: 4.7, h: 0.35, fontSize: 13, color: COR.cinza });
  }
  card(s, 7.55, 1.85, 5.18, 4.55, COR.verdeClaro);
  texto(s, "GRÃO ADOTADO", { x: 7.85, y: 2.1, w: 4.6, h: 0.35, fontSize: 12, bold: true, color: COR.verde });
  texto(s, "escola × etapa × ano", { x: 7.85, y: 2.5, w: 4.6, h: 0.6, fontSize: 26, bold: true, color: COR.azulEscuro });
  texto(s, [
    { text: "Os dados públicos são por escola, não por aluno (LAI e LGPD).", options: { bullet: true, breakLine: true } },
    { text: "A série só existe nos arquivos a partir de 2023; a etapa existe em toda a série 2015–2025.", options: { bullet: true, breakLine: true } },
    { text: "As quatro fontes usam os mesmos códigos de escola e de município, o que permite integrá-las.", options: { bullet: true } },
  ], { x: 7.85, y: 3.3, w: 4.6, h: 3.0, fontSize: 14, paraSpaceAfter: 8 });
  s.addNotes("Parte 1 (1:00). Quatro fontes públicas: o Censo Escolar, os Indicadores Educacionais, o IDEB por escola e o IBGE. O enunciado pede duas. O grão é escola, etapa e ano: os dados públicos são por escola, não por aluno, e a série só existe a partir de 2023, enquanto a etapa existe em todo o período. As fontes compartilham os códigos de escola e município.");

  // 5 escopo como compromisso
  s = nova(sec);
  s.addText("PARTE 1 · ESCOPO", { placeholder: "kicker" });
  s.addText("Propomos mais do que o mínimo, de propósito", { placeholder: "title" });
  card(s, M, 1.85, 3.6, 2.15);
  texto(s, "MÍNIMO DO ENUNCIADO", { x: M + 0.3, y: 2.05, w: 3.0, h: 0.3, fontSize: 12, bold: true, color: COR.cinza });
  texto(s, "2 estrelas", { x: M + 0.3, y: 2.45, w: 3.0, h: 0.6, fontSize: 28, bold: true, color: COR.cinza });
  texto(s, "5 consultas", { x: M + 0.3, y: 3.1, w: 3.0, h: 0.6, fontSize: 28, bold: true, color: COR.cinza });
  card(s, M, 4.3, 3.6, 2.25, COR.azul);
  texto(s, "NOSSA PROPOSTA", { x: M + 0.3, y: 4.5, w: 3.0, h: 0.3, fontSize: 12, bold: true, color: COR.amarelo });
  texto(s, "7 estrelas", { x: M + 0.3, y: 4.9, w: 3.0, h: 0.6, fontSize: 28, bold: true, color: COR.branco });
  texto(s, "8 consultas", { x: M + 0.3, y: 5.55, w: 3.0, h: 0.6, fontSize: 28, bold: true, color: COR.branco });
  await circuloIcone(s, "MdWarningAmber", 4.55, 1.95, 0.65, COR.amarelo, COR.azulEscuro);
  texto(s, "Por quê: os dados públicos têm riscos", { x: 5.35, y: 2.0, w: 7.3, h: 0.55, fontSize: 18, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, [
    { text: "o layout muda entre anos: arquivo único até 2024, seis tabelas em 2025, nomes de colunas diferentes", options: { bullet: true, breakLine: true } },
    { text: "planilhas largas, com cabeçalho em várias linhas e valores especiais", options: { bullet: true, breakLine: true } },
    { text: "colunas que existem em alguns anos e não em outros", options: { bullet: true } },
  ], { x: 4.6, y: 2.7, w: 8.1, h: 1.6, fontSize: 14, paraSpaceAfter: 6 });
  card(s, 4.55, 4.3, 8.18, 2.25, COR.verdeClaro);
  texto(s, "Núcleo garantido primeiro", { x: 4.85, y: 4.5, w: 7.6, h: 0.4, fontSize: 18, bold: true, color: COR.verde });
  texto(s, "Estrelas 1, 2, 3 e 6 com as consultas Q1, Q2, Q3, Q4 e Q6 já cobrem tudo o que o enunciado exige, incluindo todas as operações. As demais estrelas e consultas ampliam a análise; se uma fonte travar, a entrega mínima continua de pé.", { x: 4.85, y: 5.0, w: 7.6, h: 1.4, fontSize: 14 });
  s.addNotes("Parte 1 (0:50). O enunciado pede duas estrelas e cinco consultas; propomos sete e oito, de propósito. Os dados públicos mudam de layout entre anos, vêm em planilhas largas e têm colunas que aparecem e somem. Por isso definimos um núcleo que entregamos primeiro: estrelas 1, 2, 3 e 6 e consultas Q1 a Q4 e Q6, que já cobrem todas as operações. As demais são uma margem: mesmo que alguma fonte dê problema, a entrega mínima continua garantida. Transição para a parte 2: as estrelas.");

  // ================================================================ PARTE 2 · estrelas 1 a 4
  sec = "Esquemas estrela";
  pres.addSection({ title: sec });

  // 6 processos
  s = nova(sec);
  s.addText("PARTE 2 · MODELAGEM", { placeholder: "kicker" });
  s.addText("Sete processos de negócio, sete tabelas de fatos", { placeholder: "title" });
  const processos = [
    { n: "1", t: "Matrícula", g: "escola × etapa × ano", ic: "MdPeople", p: "quanto se atende" },
    { n: "2", t: "Rendimento e distorção", g: "escola × etapa × ano letivo", ic: "MdTrendingDown", p: "com que eficiência" },
    { n: "3", t: "Turmas e docentes", g: "escola × etapa × ano", ic: "MdGroups", p: "com que capacidade" },
    { n: "4", t: "Desempenho (IDEB)", g: "escola × etapa × edição", ic: "MdStars", p: "com que qualidade" },
    { n: "5", t: "Formação docente", g: "escola × etapa × grupo × ano", ic: "MdBadge", p: "com que professores" },
    { n: "6", t: "População", g: "município × idade × 2022", ic: "MdChildCare", p: "quanto se deveria atender" },
    { n: "7", t: "Infraestrutura", g: "escola × ano", ic: "MdMeetingRoom", p: "com que condições físicas" },
  ];
  for (let i = 0; i < processos.length; i++) {
    const p = processos[i], col = i % 4, lin = Math.floor(i / 4);
    const x = M + col * 3.07, y = 1.85 + lin * 2.45, w = 2.85, h = 2.2;
    const destaque = [0, 1, 2, 5].includes(i);
    card(s, x, y, w, h, destaque ? COR.verdeClaro : COR.fundoCard);
    await circuloIcone(s, p.ic, x + 0.25, y + 0.25, 0.65, destaque ? COR.verde : COR.azul, COR.branco);
    texto(s, p.n, { x: x + w - 0.75, y: y + 0.3, w: 0.5, h: 0.5, fontSize: 22, bold: true, color: destaque ? COR.verde : COR.azul, align: "right" });
    texto(s, p.t, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.55, fontSize: 14, bold: true, color: COR.azulEscuro, valign: "bottom" });
    texto(s, p.g, { x: x + 0.25, y: y + 1.55, w: w - 0.5, h: 0.3, fontSize: 12 });
    texto(s, p.p, { x: x + 0.25, y: y + 1.85, w: w - 0.5, h: 0.3, fontSize: 12, italic: true, color: COR.cinza });
  }
  texto(s, [
    { text: "Em verde, o núcleo.", options: { bold: true, color: COR.verde, breakLine: true } },
    { text: "Para cada estrela: processo, grão, dimensões e fatos.", options: { color: COR.azulEscuro } },
  ], { x: M + 3 * 3.07, y: 4.45, w: 2.85, h: 2.1, fontSize: 15, valign: "middle" });
  s.addNotes("Parte 2 (0:45). Sete processos, cada um com uma tabela de fatos. Juntos respondem quanto se atende, quanto se deveria atender, com que capacidade, eficiência, qualidade e professores. Em verde, o núcleo que entregamos primeiro. Para cada estrela seguimos os quatro passos: processo, grão, dimensões e fatos.");

  // 7 a 13: uma estrela por slide
  const estrelas = [
    { n: 1, nome: "matrícula", fato: "matricula", esq: ["tempo", "etapa"], dir: ["escola"], med: ["qtMatriculas"], quem: "Parte 2", tempo: "0:55",
      painel: [["Grão", "escola × etapa × ano-censo"], ["Medida", "qtMatriculas: semiaditiva"], ["Agregação", "SOMA entre escolas, municípios e etapas; não entre anos, porque cada ano é um retrato"], ["Fonte", "F1 Censo Escolar"], ["Consultas", "Q1, Q4, Q6, Q7; peso de Q2 e Q5"]],
      fala: "Notação: dimensões em branco com a chave artificial; fato em verde, com as chaves estrangeiras que juntas formam a chave primária, e a medida em azul. Grão: escola, etapa e ano-censo. A matrícula é semiaditiva: soma entre escolas e etapas, mas não entre anos, porque cada Censo é um retrato do mesmo estoque de alunos. É a estrela mais usada: Q1, Q4, Q6, Q7 e peso das médias." },
    { n: 2, nome: "rendimento e distorção", fato: "rendimentoDistorcao", esq: ["tempo", "etapa"], dir: ["escola", "infraestrutura"], med: ["taxaAprovacao", "taxaReprovacao", "taxaAbandono", "taxaDistorcao"], quem: "Parte 2", tempo: "0:55",
      painel: [["Grão", "escola × etapa × ano letivo"], ["Medidas", "quatro taxas: não aditivas"], ["Agregação", "MÉDIA PONDERADA pelas matrículas da Estrela 1, na mesma escola, etapa e ano"], ["Fonte", "F2 Indicadores Educacionais"], ["Consultas", "Q2, Q5, Q8"]],
      fala: "Grão: escola, etapa e ano letivo; tempo aponta para o tipo 'letivo'. As quatro taxas não se somam: duas escolas com 10% de abandono não têm 20%. Para subir de nível usamos média ponderada pelas matrículas da estrela 1. A dimensão infraestrutura, uma bugiganga de indicadores booleanos, permite comparar o fluxo conforme as condições da escola (Q8)." },
    { n: 3, nome: "turmas e docentes", fato: "turmasDocentes", esq: ["tempo", "etapa"], dir: ["escola"], med: ["qtTurmas", "qtDocentes"], quem: "Parte 2", tempo: "0:55",
      painel: [["Grão", "escola × etapa × ano-censo"], ["Medidas", "qtTurmas e qtDocentes: semiaditivas"], ["Agregação", "SOMA entre escolas; docentes não somam entre etapas e contam vínculos professor-escola"], ["Fonte", "F1 Censo Escolar"], ["Consultas", "Q3, Q7; peso do AFD em Q5"]],
      fala: "Mesmas dimensões da matrícula, outro processo: a capacidade instalada. Turmas somam entre escolas e etapas. Docentes têm duas restrições: o mesmo professor atua em mais de uma etapa e em mais de uma escola, então a soma entre escolas conta vínculos, não pessoas, e não se soma entre etapas." },
    { n: 4, nome: "desempenho escolar (IDEB)", fato: "desempenhoEscolar", esq: ["tempo", "etapa"], dir: ["escola", "infraestrutura"], med: ["notaMatematica", "notaPortugues", "notaPadronizada", "indicadorRendimento", "ideb"], quem: "Parte 2", tempo: "0:55",
      painel: [["Grão", "escola × etapa × edição bienal"], ["Medidas", "notas, rendimento e Ideb: não aditivas"], ["Agregação", "MÉDIA PONDERADA pelas matrículas; o Ideb da escola é oficial, a média entre escolas é aproximação"], ["Fonte", "F3 IDEB por escola"], ["Consultas", "Q5, Q8"]],
      fala: "Grão: escola, etapa e edição do IDEB, que é bienal. As medidas são notas e índices, não aditivos. O Ideb de cada escola é o valor oficial do INEP; já a média entre escolas é só uma aproximação do Ideb de uma rede, porque o INEP calcula a rede com todos os alunos. Transição para a parte 3: as outras três estrelas." },
    { n: 5, nome: "formação docente", fato: "formacaoDocente", esq: ["tempo", "etapa"], dir: ["escola", "grupoAdequacao"], med: ["pcDocencias"], quem: "Parte 3", tempo: "0:50",
      painel: [["Grão", "escola × etapa × grupo de adequação × ano"], ["Medida", "pcDocencias: não aditiva"], ["Agregação", "MÉDIA PONDERADA pelas turmas da Estrela 3; os cinco grupos somam 100%"], ["Fonte", "F2 Indicadores (AFD)"], ["Consultas", "Q5"]],
      fala: "O indicador do INEP conta docências: cada professor em cada disciplina e turma. pcDocencias é o percentual dessas docências em cada um dos cinco grupos de adequação; o grupo 1 é a formação adequada. Os cinco somam 100% em cada escola e etapa. Para agregar, a média é ponderada pelas turmas, a melhor aproximação do número de docências." },
    { n: 6, nome: "população", fato: "populacao", esq: ["tempo", "faixaEtaria"], dir: ["localizacao"], med: ["qtPessoas"], quem: "Parte 3", tempo: "0:50",
      painel: [["Grão", "município × idade × ano do Censo Demográfico (2022)"], ["Medida", "qtPessoas: semiaditiva"], ["Agregação", "SOMA entre idades e municípios; não entre Censos, porque a população é um retrato"], ["Fonte", "F4 IBGE (SIDRA)"], ["Consultas", "Q6"]],
      fala: "Única estrela sem escola: a população está no município. A dimensão localização repete os níveis de escola a partir do município, com os mesmos valores, e a faixa etária tem a etapa de referência, que liga a população à etapa da matrícula. qtPessoas é semiaditiva: soma entre idades e municípios, mas somar dois Censos contaria as mesmas pessoas." },
    { n: 7, nome: "infraestrutura", fato: "infraestruturaEscola", esq: ["tempo"], dir: ["escola", "infraestrutura"], med: ["qtSalasUtilizadas", "qtEquipDvd", "qtEquipSom", "qtEquipTv", "qtEquipMultimidia"], quem: "Parte 3", tempo: "0:50",
      painel: [["Grão", "escola × ano-censo"], ["Medidas", "salas e equipamentos: semiaditivas"], ["Agregação", "SOMA entre escolas e municípios; não entre anos"], ["Fonte", "F1 Censo Escolar"], ["Consultas", "Q7; a dimensão infraestrutura também entra em Q8"]],
      fala: "Grão: escola e ano, sem etapa, porque salas e equipamentos são da escola inteira. As quantidades vão para o fato; os indicadores sim/não, como biblioteca e internet, vão para a dimensão bugiganga infraestrutura, compartilhada com rendimento e desempenho." },
  ];
  for (const e of estrelas) {
    if (e.n === 5) { sec = "Estrelas, dimensões e fatos"; pres.addSection({ title: sec }); }
    s = nova(sec);
    s.addText(`PARTE ${e.n <= 4 ? 2 : 3} · ESTRELA ${e.n} DE 7`, { placeholder: "kicker" });
    s.addText(`Estrela ${e.n}: ${e.nome}`, { placeholder: "title" });
    estrela(s, e.fato, e.esq, e.dir, e.med);
    painelEstrela(s, e.painel);
    s.addNotes(`${e.quem} (${e.tempo}). ${e.fala}`);
  }

  // 14 dimensões
  s = nova(sec);
  s.addText("PARTE 3 · TABELAS DE DIMENSÃO", { placeholder: "kicker" });
  s.addText("Sete dimensões, todas com chave artificial", { placeholder: "title" });
  tabela(s, ["Dimensão", "Atributos", "Hierarquia", "Estrelas"], [
    ["tempo", "ano, tipoAno, fase", "ano ≺ fase", "todas"],
    ["escola", "coEntidade, nomeEscola, zona, dependencia, esfera, codMunicipio, municipio, uf, regiao, pais", "escola ≺ município ≺ UF ≺ região ≺ país\nescola ≺ dependência ≺ esfera", "1, 2, 3, 4, 5, 7"],
    ["etapa", "etapaDetalhada, nivel, faixaEtariaReferencia", "etapa ≺ nível ≺ Educação Básica", "1, 2, 3, 4, 5"],
    ["infraestrutura", "temBiblioteca, temLabCiencias, temQuadra, temInternet, temBandaLarga, … (10 indicadores)", "nenhuma (bugiganga)", "2, 4, 7"],
    ["grupoAdequacao", "grupo, descricao", "nenhuma", "5"],
    ["faixaEtaria", "idade, faixaEscolar, etapaReferencia", "idade ≺ faixa escolar", "6"],
    ["localizacao", "codMunicipio, municipio, uf, regiao, pais", "município ≺ UF ≺ região ≺ país", "6"],
  ], { x: M, y: 1.75, w: W - 2 * M, colW: [1.9, 5.3, 3.73, 1.2], fontSize: 12, rowH: [0.4, 0.55, 0.8, 0.55, 0.65, 0.5, 0.5, 0.55] });
  texto(s, "a ≺ b: a é mais detalhado que b. Escola muda lentamente: uma mudança cadastral gera nova linha com nova chave.", { x: M, y: 6.45, w: W - 2 * M, h: 0.35, fontSize: 12, italic: true, color: COR.cinza });
  s.addNotes("Parte 3 (1:00). Sete dimensões, todas com chave artificial; o código da fonte vira atributo. Tempo, escola e etapa são compartilhadas por quase todas as estrelas. Hierarquias: escola até país e escola até esfera; etapa até Educação Básica; ano até fase; idade até faixa escolar. Infraestrutura é a dimensão bugiganga, com indicadores booleanos. Escola é uma dimensão que muda lentamente: mudanças cadastrais geram nova linha.");

  // 15 fatos
  s = nova(sec);
  s.addText("PARTE 3 · TABELAS DE FATOS", { placeholder: "kicker" });
  s.addText("Nenhuma medida é aditiva em todas as dimensões", { placeholder: "title" });
  tabela(s, ["Tabela de fatos", "Medidas", "Classe", "Função de agregação"], [
    ["matricula", "qtMatriculas", "semiaditiva", "SOMA, exceto no tempo"],
    ["rendimentoDistorcao", "4 taxas", "não aditiva", "média ponderada por matrículas"],
    ["turmasDocentes", "qtTurmas, qtDocentes", "semiaditiva", "SOMA, exceto no tempo; docentes não entre etapas"],
    ["desempenhoEscolar", "notas, rendimento, Ideb", "não aditiva", "média ponderada por matrículas"],
    ["formacaoDocente", "pcDocencias", "não aditiva", "média ponderada por turmas"],
    ["populacao", "qtPessoas", "semiaditiva", "SOMA, exceto no tempo"],
    ["infraestruturaEscola", "salas e equipamentos", "semiaditiva", "SOMA, exceto no tempo"],
  ], { x: M, y: 1.75, w: W - 2 * M, colW: [2.75, 2.7, 1.85, 4.83], fontSize: 13, rowH: 0.52 });
  texto(s, "Contagens são retratos no tempo: somar anos contaria o mesmo aluno, escola ou pessoa várias vezes. Taxas e notas são razões: a soma de duas taxas não é a taxa do conjunto.", { x: M, y: 6.05, w: W - 2 * M, h: 0.7, fontSize: 14, color: COR.azulEscuro });
  s.addNotes("Parte 3 (1:00). Nenhuma medida é aditiva em todas as dimensões. As contagens são semiaditivas: somam entre escolas e municípios, mas não entre anos, porque cada ano é um retrato. Taxas, notas e percentuais são não aditivos e usam média ponderada pelo denominador certo: matrículas, ou turmas no caso do AFD. Transição para a parte 4: como as estrelas se ligam e as consultas.");

  // ================================================================ PARTE 4 · constelação e consultas
  sec = "Constelação e consultas";
  pres.addSection({ title: sec });

  // 16 constelação
  s = nova(sec);
  s.addText("PARTE 4 · CONSTELAÇÃO", { placeholder: "kicker" });
  s.addText("Sete estrelas ligadas por dimensões conformadas", { placeholder: "title" });
  const dims = ["tempo", "escola", "etapa", "infraestrutura", "grupoAdequacao", "faixaEtaria", "localizacao"];
  const fatos = ["matricula", "rendimento Distorcao", "turmas Docentes", "desempenho Escolar", "formacao Docente", "populacao", "infraestrutura Escola"];
  const usa = { 0: [0, 1, 2, 3, 4, 5, 6], 1: [0, 1, 2, 3, 4, 6], 2: [0, 1, 2, 3, 4], 3: [1, 3, 6], 4: [4], 5: [5], 6: [5] };
  const dx = (i) => M + 0.1 + i * 1.75, bw = 1.6, yd = 1.95, yf = 5.35, bh = 0.62;
  const corDim = ["B8C7E0", "8FA9D9", "6F8FCC", COR.cinza, COR.cinza, COR.verde, COR.verde];
  for (const [di, fs] of Object.entries(usa)) for (const fi of fs) linha(s, dx(+di) + bw / 2, yd + bh, dx(fi) + bw / 2, yf, corDim[+di], 1);
  dims.forEach((d, i) => s.addText(d, { x: dx(i), y: yd, w: bw, h: bh, fontSize: 11, bold: true, color: COR.azulEscuro, align: "center", valign: "middle", fill: { color: COR.branco }, line: { color: COR.azulEscuro, width: 1 }, isTextBox: true, margin: 0.03, objectName: "dim " + d }));
  fatos.forEach((f, i) => s.addText(f.replace(" ", "\n"), { x: dx(i), y: yf, w: bw, h: bh + 0.15, fontSize: 11, bold: true, color: COR.azulEscuro, align: "center", valign: "middle", fill: { color: COR.verdeClaro }, line: { color: COR.verde, width: 1 }, isTextBox: true, margin: 0.03, objectName: "fato " + f }));
  texto(s, "dimensões", { x: M + 0.1, y: 1.6, w: 3, h: 0.3, fontSize: 11, italic: true, color: COR.cinza });
  texto(s, "tabelas de fatos · tempo em 7, escola em 6, etapa em 5, infraestrutura em 3", { x: M + 0.1, y: 6.2, w: 9, h: 0.3, fontSize: 11, italic: true, color: COR.cinza });
  s.addNotes("Parte 4 (0:50). As sete estrelas compartilham dimensões conformadas, com os mesmos atributos e valores: tempo em todas, escola em seis, etapa em cinco, infraestrutura em três. A população, de grão municipal, se liga pela localização, que repete os níveis de escola a partir do município, e pela faixa etária, ligada à etapa. Isso permite o drill-across.");

  // 17 mapa das consultas
  s = nova(sec);
  s.addText("PARTE 4 · CONSULTAS", { placeholder: "kicker" });
  s.addText("Oito consultas cobrindo as cinco operações", { placeholder: "title" });
  const ops = { "roll-up / drill-down": COR.azul, "slice and dice": COR.verde, "pivot": "B07D00", "drill-across": COR.azulEscuro };
  const consultas = [
    ["Q1", "roll-up / drill-down", "matrículas por etapa, do país até a escola", "1"],
    ["Q2", "roll-up / drill-down", "distorção e abandono por rede, comparados à UF e ao país", "2 (pesos 1)"],
    ["Q3", "slice and dice", "turmas e vínculos docentes por rede e etapa no município", "3"],
    ["Q4", "pivot", "parcela de cada etapa atendida por cada rede, ao longo dos anos", "1"],
    ["Q5", "drill-across", "escolas com IDEB baixo, fluxo ruim e formação docente inadequada", "2, 4, 5"],
    ["Q6", "drill-across", "taxa de escolarização bruta: matrícula ÷ população", "1, 6"],
    ["Q7", "drill-across", "turmas e alunos por sala; alunos por equipamento multimídia", "1, 3, 7"],
    ["Q8", "slice and dice", "IDEB e abandono conforme a infraestrutura da escola", "2, 4"],
  ];
  consultas.forEach((c, i) => {
    const col = i % 2, lin = Math.floor(i / 2);
    const x = M + col * 6.13, y = 1.85 + lin * 1.2, w = 5.9, h = 1.02;
    card(s, x, y, w, h);
    s.addText(c[0], { shape: "roundRect", rectRadius: 0.1, x: x + 0.2, y: y + 0.21, w: 0.75, h: 0.6, fill: { color: ops[c[1]] }, color: COR.branco, fontSize: 16, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "tag " + c[0] });
    texto(s, c[1], { x: x + 1.15, y: y + 0.12, w: 3.0, h: 0.32, fontSize: 12, bold: true, color: ops[c[1]] });
    texto(s, "estrelas " + c[3], { x: x + w - 1.85, y: y + 0.12, w: 1.65, h: 0.32, fontSize: 12, color: COR.cinza, align: "right" });
    texto(s, c[2], { x: x + 1.15, y: y + 0.47, w: w - 1.35, h: 0.45, fontSize: 13 });
  });
  s.addNotes("Parte 4 (0:25). Duas consultas de roll-up e drill-down, duas de slice and dice, uma de pivot e três de drill-across. O enunciado pede ao menos cinco; cada uma responde a uma decisão do slide 3.");

  // 18 Q1 e Q2
  s = nova(sec);
  s.addText("PARTE 4 · ROLL-UP E DRILL-DOWN", { placeholder: "kicker" });
  s.addText("Q1 e Q2: navegar pelas hierarquias", { placeholder: "title" });
  card(s, M, 1.75, 6.0, 4.95);
  texto(s, "Q1 · matrículas por etapa e território", { x: M + 0.3, y: 1.95, w: 5.4, h: 0.4, fontSize: 15, bold: true, color: COR.azulEscuro });
  const geo = ["país", "região", "UF", "município", "escola"];
  geo.forEach((g, i) => {
    const y = 2.55 + i * 0.68;
    s.addText(g, { shape: "roundRect", rectRadius: 0.1, x: M + 0.3, y, w: 1.6, h: 0.48, fill: { color: i === 3 ? COR.azul : COR.azulClaro }, color: i === 3 ? COR.branco : COR.azulEscuro, fontSize: 13, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "geo " + g });
    if (i < geo.length - 1) linha(s, M + 1.1, y + 0.48, M + 1.1, y + 0.68, COR.azul, 1.5);
  });
  texto(s, "drill-down ↓\nroll-up ↑", { x: M + 2.05, y: 3.6, w: 1.1, h: 0.7, fontSize: 12, bold: true, color: COR.azul });
  s.addText([{ text: "ensino fundamental", options: { breakLine: true } }, { text: "28.258", options: { bold: true, fontSize: 18 } }], { shape: "roundRect", rectRadius: 0.1, x: M + 3.3, y: 2.65, w: 2.4, h: 0.85, fill: { color: COR.azul }, color: COR.branco, fontSize: 12, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "nivel fundamental" });
  linha(s, M + 4.5, 3.5, M + 3.85, 4.05, COR.azul, 1.5);
  linha(s, M + 4.5, 3.5, M + 5.15, 4.05, COR.azul, 1.5);
  [["anos iniciais", "16.066", M + 3.3], ["anos finais", "12.192", M + 4.6]].forEach(([t, v, x]) =>
    s.addText([{ text: t, options: { breakLine: true } }, { text: v, options: { bold: true, fontSize: 16 } }], { shape: "roundRect", rectRadius: 0.1, x, y: 4.05, w: 1.15, h: 0.85, fill: { color: COR.azulClaro }, color: COR.azulEscuro, fontSize: 11, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "etapa " + t }));
  texto(s, "São Carlos, 2024: o drill-down na etapa abre o fundamental em anos iniciais e finais; na geografia, desce do município até cada escola.", { x: M + 3.3, y: 5.1, w: 2.5, h: 1.45, fontSize: 12, color: COR.cinza });
  card(s, 6.83, 1.75, 5.9, 4.95);
  texto(s, "Q2 · abandono por rede, com roll-up até a UF e o país", { x: 7.13, y: 1.95, w: 5.3, h: 0.7, fontSize: 15, bold: true, color: COR.azulEscuro });
  barras(s, 7.33, 2.8, 4.9, 3.3, ["Estadual", "Municipal", "Privada"], [0.87, 0.21, 0.0], 1.0, COR.azul, 2, "Abandono nos anos finais, São Carlos, 2023 (%)");
  texto(s, "Média ponderada pelas matrículas; a UF e o país vêm dos agregados de comparação.", { x: 7.13, y: 6.1, w: 5.3, h: 0.5, fontSize: 12, color: COR.cinza });
  s.addNotes("Parte 4 (0:50). Q1 percorre duas hierarquias: a geográfica, do país até a escola, e a de etapa. Em São Carlos, 2024, o fundamental tem 28.258 matrículas, que se abrem em 16.066 nos anos iniciais e 12.192 nos anos finais. Q2 faz roll-up da taxa de abandono da escola até o município, a UF e o país, sempre com média ponderada pelas matrículas: nos anos finais em 2023, 0,87% na rede estadual, 0,21% na municipal e zero na privada.");

  // 19 Q3, Q4, Q8
  s = nova(sec);
  s.addText("PARTE 4 · SLICE AND DICE E PIVOT", { placeholder: "kicker" });
  s.addText("Q3, Q8 e Q4: recortar e girar o cubo", { placeholder: "title" });
  card(s, M, 1.75, 5.5, 4.95);
  texto(s, "Q3 · slice and dice em turmas e docentes", { x: M + 0.3, y: 1.95, w: 5.0, h: 0.4, fontSize: 15, bold: true, color: COR.azulEscuro });
  const filtros = [["slice", "município = São Carlos · ano = 2024", COR.azul], ["dice", "etapa ∈ {anos finais, médio}", COR.verde], ["dice", "rede ∈ {estadual, municipal}", COR.verde]];
  filtros.forEach(([t, v, c], i) => {
    const y = 2.5 + i * 0.5;
    s.addText(t, { shape: "roundRect", rectRadius: 0.08, x: M + 0.3, y, w: 0.85, h: 0.38, fill: { color: c }, color: COR.branco, fontSize: 11, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "filtro " + i });
    texto(s, v, { x: M + 1.3, y, w: 4.0, h: 0.38, fontSize: 13, valign: "middle" });
  });
  tabela(s, ["rede", "etapa", "turmas", "vínculos"], [
    ["estadual", "anos finais", "260", "578"],
    ["estadual", "médio", "217", "525"],
    ["municipal", "anos finais", "30", "66"],
  ], { x: M + 0.3, y: 4.15, w: 4.9, colW: [1.35, 1.45, 1.0, 1.1], fontSize: 12, rowH: 0.36 });
  texto(s, "Q8 usa o mesmo operador sobre as estrelas 2 e 4, abrindo pelas combinações da bugiganga infraestrutura.", { x: M + 0.3, y: 5.75, w: 4.9, h: 0.8, fontSize: 12, color: COR.cinza });
  card(s, 6.33, 1.75, 6.4, 4.95);
  texto(s, "Q4 · pivot da matrícula por rede", { x: 6.63, y: 1.95, w: 5.8, h: 0.4, fontSize: 15, bold: true, color: COR.azulEscuro });
  tabela(s, ["etapa (2024)", "estadual", "municipal", "privada"], [
    ["creche", "37", "4.141", "2.096"],
    ["pré-escola", "23", "4.475", "1.098"],
    ["anos iniciais", "6.058", "5.760", "4.248"],
    ["anos finais", "8.112", "847", "3.233"],
    ["médio", "6.881", "0", "2.247"],
  ], { x: 6.63, y: 2.45, w: 5.8, colW: [1.6, 1.4, 1.4, 1.4], fontSize: 11, rowH: 0.3 });
  texto(s, "↓ pivot: redes nas linhas, anos nas colunas (anos finais)", { x: 6.63, y: 4.35, w: 5.8, h: 0.3, fontSize: 12, bold: true, color: "B07D00" });
  tabela(s, ["rede", "2015", "2020", "2022", "2023", "2024"], [
    ["estadual", "7.662", "8.400", "8.303", "8.123", "8.112"],
    ["municipal", "668", "811", "802", "809", "847"],
    ["privada", "3.140", "3.057", "3.143", "3.201", "3.233"],
  ], { x: 6.63, y: 4.75, w: 5.8, colW: [1.3, 0.9, 0.9, 0.9, 0.9, 0.9], fontSize: 11, rowH: 0.3 });
  texto(s, "Mesmos dados, outra perspectiva; a rede federal foi omitida.", { x: 6.63, y: 6.05, w: 5.8, h: 0.5, fontSize: 12, color: COR.cinza });
  s.addNotes("Parte 4 (0:50). Q3 é slice and dice: o slice fixa o município e o ano; o dice restringe etapas e redes. Em São Carlos, 2024, a rede estadual tem 260 turmas e 578 vínculos docentes nos anos finais. Q8 usa o mesmo operador abrindo pelas combinações da bugiganga. Q4 é pivot: a mesma informação, ora com etapas nas linhas e redes nas colunas, ora girada com redes nas linhas e anos nas colunas, para ver a evolução de cada rede.");

  // 20 drill-across
  s = nova(sec);
  s.addText("PARTE 4 · DRILL-ACROSS", { placeholder: "kicker" });
  s.addText("Q5, Q6 e Q7: comparar estrelas pela dimensão comum", { placeholder: "title" });
  const da = [
    { q: "Q5", est: ["2 rendimento", "4 desempenho", "5 formação"], via: "escola · etapa · ano", r: "lista de escolas a priorizar: 24 escolas de anos finais têm as quatro medidas em 2023" },
    { q: "Q6", est: ["1 matrícula ↑ município", "6 população"], via: "município · etapa ↔ faixa · 2022", r: "escolarização bruta: creche 57,3% e pré-escola 90,9%" },
    { q: "Q7", est: ["1 matrícula", "3 turmas", "7 infraestrutura"], via: "escola · ano", r: "turmas por sala e alunos por equipamento, por rede e município" },
  ];
  da.forEach((d, i) => {
    const y = 1.8 + i * 1.62;
    card(s, M, y, W - 2 * M, 1.42);
    s.addText(d.q, { shape: "roundRect", rectRadius: 0.1, x: M + 0.2, y: y + 0.41, w: 0.8, h: 0.6, fill: { color: COR.azulEscuro }, color: COR.branco, fontSize: 16, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "tag " + d.q });
    d.est.forEach((e, j) => s.addText(e, { x: M + 1.2, y: y + 0.15 + j * 0.39, w: 2.6, h: 0.33, fontSize: 11, bold: true, color: COR.azulEscuro, align: "center", valign: "middle", fill: { color: COR.verdeClaro }, line: { color: COR.verde, width: 1 }, isTextBox: true, margin: 0.02, objectName: d.q + " estrela " + j }));
    s.addText(d.via, { shape: "roundRect", rectRadius: 0.1, x: 4.4, y: y + 0.41, w: 3.1, h: 0.6, fill: { color: COR.azul }, color: COR.branco, fontSize: 12, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0.03, objectName: d.q + " via" });
    linha(s, M + 3.8, y + 0.71, 4.4, y + 0.71, COR.azul, 1.5);
    linha(s, 7.5, y + 0.71, 7.9, y + 0.71, COR.azul, 1.5);
    texto(s, d.r, { x: 8.0, y: y + 0.2, w: 4.55, h: 1.05, fontSize: 13, valign: "middle" });
  });
  texto(s, "Cada estrela é agregada ao nível comum antes da junção, para não multiplicar linhas; a junção usa os atributos conformados.", { x: M, y: 6.6, w: W - 2 * M, h: 0.35, fontSize: 12, italic: true, color: COR.cinza });
  s.addNotes("Parte 4 (0:50). Drill-across compara medidas de estrelas diferentes pela dimensão em comum. Q5 junta rendimento, desempenho e formação docente por escola, etapa e ano e gera a lista de escolas a priorizar. Q6 sobe a matrícula até o município e junta com a população pela etapa e faixa etária. Q7 junta matrícula, turmas e infraestrutura por escola e ano. Antes de juntar, cada estrela é agregada ao nível comum.");

  // 21 Q6 resultado
  s = nova(sec);
  s.addText("PARTE 4 · RESULTADO DE TESTE", { placeholder: "kicker" });
  s.addText("Q6: onde falta vaga em São Carlos", { placeholder: "title" });
  barras(s, M + 0.6, 1.85, 7.4, 4.6, ["Creche", "Pré-escola", "Anos iniciais", "Anos finais", "Médio"], [57.3, 90.9, 105.0, 106.0, 105.7], 120, COR.verde, 1, "Taxa de escolarização bruta por etapa, 2022 (%)", 100);
  card(s, 9.0, 1.85, 3.73, 4.6, COR.amareloClaro);
  texto(s, "Leitura", { x: 9.3, y: 2.1, w: 3.2, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
  texto(s, [
    { text: "Acima de 100% não é sobra de vaga: entram alunos com atraso e de outros municípios.", options: { bullet: true, breakLine: true } },
    { text: "A creche é a etapa com cobertura incompleta, e é meta do Plano Nacional de Educação.", options: { bullet: true } },
  ], { x: 9.3, y: 2.65, w: 3.2, h: 3.6, fontSize: 14, paraSpaceAfter: 10 });
  s.addNotes("Parte 4 (0:30). Resultado da Q6 com matrícula e população de 2022: creche 57,3%, pré-escola 90,9%, demais etapas acima de 100%. Acima de 100% não é sobra de vaga; a creche é onde falta cobertura, e é meta do PNE.");

  // 22 fechamento
  s = nova(sec);
  s.addText("PARTE 4 · FECHAMENTO", { placeholder: "kicker" });
  s.addText("Limites conhecidos e próximos passos", { placeholder: "title" });
  card(s, M, 1.85, 5.95, 4.7);
  await circuloIcone(s, "MdWarningAmber", M + 0.3, 2.1, 0.7, COR.amarelo, COR.azulEscuro);
  texto(s, "Limites", { x: M + 1.15, y: 2.15, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, [
    { text: "sem dado individual: não há trajetória de aluno", options: { bullet: true, breakLine: true } },
    { text: "população de um único ano (Censo 2022)", options: { bullet: true, breakLine: true } },
    { text: "Ideb de rede calculado no DW é aproximado", options: { bullet: true, breakLine: true } },
    { text: "docentes somados entre escolas contam vínculos", options: { bullet: true } },
  ], { x: M + 0.3, y: 3.0, w: 5.35, h: 3.3, fontSize: 15, paraSpaceAfter: 8 });
  card(s, 6.78, 1.85, 5.95, 4.7, COR.verdeClaro);
  await circuloIcone(s, "MdRocketLaunch", 7.08, 2.1, 0.7, COR.verde, COR.branco);
  texto(s, "Entrega 2", { x: 7.93, y: 2.15, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, [
    { text: "primeiro o núcleo: estrelas 1, 2, 3 e 6, consultas Q1 a Q4 e Q6", options: { bullet: true, breakLine: true } },
    { text: "depois as estrelas 4, 5 e 7 e as consultas Q5, Q7 e Q8", options: { bullet: true, breakLine: true } },
    { text: "pipeline em camadas com Spark; consultas em DuckDB", options: { bullet: true, breakLine: true } },
    { text: "conferência dos totais com o INEP", options: { bullet: true } },
  ], { x: 7.08, y: 3.0, w: 5.35, h: 3.3, fontSize: 15, paraSpaceAfter: 8 });
  s.addNotes("Parte 4 (0:15). Limites: sem dado individual, população de um só ano, Ideb de rede aproximado, docentes como vínculos. Na Entrega 2, primeiro o núcleo, que já cumpre o enunciado, depois o restante.");

  // 23 perguntas
  s = pres.addSlide({ masterName: "CAPA", sectionTitle: sec });
  s.addText("OBRIGADO", { placeholder: "kicker" });
  s.addText("Perguntas e discussão", { placeholder: "title" });
  s.addText([
    { text: "7 estrelas · 7 dimensões · 8 consultas · 4 fontes públicas", options: { bold: true, color: COR.azul, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Relatório e documentação no repositório do projeto", options: { color: COR.cinza } },
  ], { placeholder: "body" });
  await desenhaTiles(s);
  s.addNotes("Abrir para a banca. Perguntas prováveis e respostas curtas estão no roteiro.md.");

  const pptx = path.join(__dirname, "apresentacao.pptx");
  await pres.writeFile({ fileName: pptx });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(pptx, THEME);
  }
  console.log("gerado:", pptx);
  if (!process.env.SEM_PDF) {
    try {
      execFileSync(process.env.SOFFICE || "soffice", ["--headless", "--convert-to", "pdf", "--outdir", __dirname, pptx], { stdio: "ignore", timeout: 180000 });
      console.log("gerado:", path.join(__dirname, "apresentacao.pdf"));
    } catch (e) {
      console.log("PDF não gerado (LibreOffice ausente); exporte pelo PowerPoint.");
    }
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
