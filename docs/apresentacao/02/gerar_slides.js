// Gera apresentacao.pptx e, se o LibreOffice estiver instalado, apresentacao.pdf.
// Os números das consultas vêm de resultados/*.csv (make consultas). Ficam fixos o volume e as
// conferências do pipeline (slide 17) e os nomes das escolas (NOMES): revisar a cada carga.
// Uso: npm install pptxgenjs react-icons react react-dom sharp && node gerar_slides.js
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const Md = require("react-icons/md");

const RESULTADOS = path.join(__dirname, "..", "..", "..", "resultados");

// Mesma identidade da 1ª apresentação (gov.br); nos gráficos, as cores do painel e do relatório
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
  destaque: "6A4CE2",
  contexto: "B4B4B4",
};
// cor e ordem fixas por rede, como no painel
const REDE = { Estadual: "257DE0", Municipal: "F47230", Privada: "00B894", Federal: "F2A600" };
const REDES = Object.keys(REDE);

const THEME = {
  name: "Dados Abertos",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: COR.texto, lt1: COR.branco, dk2: COR.azulEscuro, lt2: COR.fundoCard,
    accent1: COR.azul, accent2: COR.verde, accent3: COR.amarelo,
    accent4: COR.destaque, accent5: COR.cinza, accent6: "E52207",
    hlink: COR.azul, folHlink: "0C326F",
  },
};

const W = 13.333;
const M = 0.6;
const Y0 = 2.05; // início do conteúdo, abaixo de títulos de até duas linhas

// dados
function ler(nome) {
  const [cab, ...linhas] = fs.readFileSync(path.join(RESULTADOS, nome + ".csv"), "utf8").trim().split("\n");
  const cols = cab.split(",");
  return linhas.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i], v])));
}

function num(v, casas = 0) {
  return Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
}

function mediana(vs) {
  const s = [...vs].sort((a, b) => a - b), m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

const q1a = ler("Q1a"), q1b = ler("Q1b"), q2 = ler("Q2"), q3 = ler("Q3"), q4 = ler("Q4a");
const q5 = ler("Q5"), q6 = ler("Q6"), q7 = ler("Q7"), q8 = ler("Q8");
const creche = q6.find((r) => r.etapadetalhada === "Creche");
const pre = q6.find((r) => r.etapadetalhada === "Pré-escola");
const faltaPre = +pre.pessoas - +pre.matriculas;
const medIdeb = mediana(q5.map((r) => +r.ideb)), medAband = mediana(q5.map((r) => +r.taxaabandono));
const prior = q5.filter((r) => +r.ideb < medIdeb && +r.taxaabandono > medAband);
const dalila = q5.find((r) => r.nomeescola.startsWith("DALILA"));
const dist = (nivel, rede, ano) => q2.find((r) => r.nivel === nivel && r.dependencia === rede && r.ano === String(ano));
const anoFinal = Math.max(...q2.map((r) => +r.ano));
const distMun = +dist("Município", "Municipal", anoFinal).distorcao, distUf = +dist("UF", "Municipal", anoFinal).distorcao;
const anosQ2 = [...new Set(q2.map((r) => +r.ano))].sort();
let desde = anoFinal;
for (const a of [...anosQ2].reverse()) {
  const m = dist("Município", "Municipal", a), u = dist("UF", "Municipal", a);
  if (!m || !u || +m.distorcao <= +u.distorcao) break;
  desde = a;
}

// peças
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
      { placeholder: { options: { name: "title", type: "title", x: M, y: 1.5, w: 7.4, h: 2.0, fontSize: 40, bold: true, color: COR.azulEscuro, align: "left", valign: "top", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: M, y: 3.6, w: 7.4, h: 3.3, fontSize: 16, color: COR.texto, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTEUDO",
    background: { color: COR.branco },
    margin: [0.5, M, 0.8, M],
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.35, w: 9, h: 0.35, fontSize: 12, bold: true, color: COR.azul, margin: 0 }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.72, w: W - 2 * M, h: 1.15, fontSize: 26, bold: true, color: COR.azulEscuro, align: "left", valign: "top", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: COR.cinza, align: "right" },
  });
}

function texto(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, color: COR.texto, fontSize: 14, valign: "top" }, o));
}

function card(slide, x, y, w, h, cor = COR.fundoCard, nome = "card") {
  slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.12, fill: { color: cor }, line: { color: cor }, objectName: nome });
}

async function circuloIcone(slide, nome, x, y, d, fundo, corIcone) {
  slide.addShape("ellipse", { x, y, w: d, h: d, fill: { color: fundo }, line: { color: fundo }, objectName: "circulo " + nome });
  const pad = d * 0.22;
  slide.addImage({ data: await icone(nome, corIcone), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, altText: nome });
}

function linha(slide, x1, y1, x2, y2, cor, largura = 1.25, tracejado) {
  const o = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.001), h: Math.max(Math.abs(y2 - y1), 0.001), line: { color: cor, width: largura } };
  if (tracejado) o.line.dashType = "dash";
  // a linha padrão vai do canto superior esquerdo ao inferior direito
  if ((x2 - x1) * (y2 - y1) < 0) o.flipV = true;
  slide.addShape("line", o);
}

function fonte(slide, t) {
  texto(slide, t, { x: M, y: 7.0, w: 10.5, h: 0.3, fontSize: 10, color: COR.cinza });
}

function legenda(slide, x, y, redes) {
  redes.forEach((r, i) => {
    const xi = x + i * 1.75;
    slide.addShape("rect", { x: xi, y: y + 0.05, w: 0.22, h: 0.22, fill: { color: REDE[r] }, line: { color: REDE[r] }, objectName: "legenda " + r });
    texto(slide, r, { x: xi + 0.32, y, w: 1.35, h: 0.32, fontSize: 13, valign: "middle" });
  });
}

// Barras horizontais desenhadas com formas, para os decimais saírem com vírgula em qualquer visualizador
function barrasH(s, { x, y, rotW, barW, alt = 0.36, passo = 0.5, linhas, escala, ref }) {
  const x0 = x + rotW + 0.15;
  linhas.forEach((l, i) => {
    const yi = y + i * passo;
    texto(s, l.rot, { x, y: yi, w: rotW, h: alt, fontSize: 14, align: "right", valign: "middle" });
    s.addShape("rect", { x: x0, y: yi, w: Math.max(0.03, (l.v / escala) * barW), h: alt, fill: { color: l.cor }, line: { color: l.cor }, objectName: "barra " + l.rot });
    const runs = [{ text: l.txt, options: { bold: true } }];
    if (l.extra) runs.push({ text: "  " + l.extra, options: { color: COR.cinza } });
    texto(s, runs, { x: x0 + barW + 0.15, y: yi, w: 3.2, h: alt, fontSize: 14, valign: "middle" });
  });
  if (ref) {
    const xr = x0 + (ref.v / escala) * barW, fim = y + linhas.length * passo - (passo - alt);
    linha(s, xr, y - 0.15, xr, fim + 0.1, COR.azulEscuro, 1.25, true);
    texto(s, ref.rot, { x: xr - 2.5, y: y - 0.5, w: 5, h: 0.3, fontSize: 12, align: "center", color: COR.azulEscuro });
  }
  return y + linhas.length * passo;
}

// slides
async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Educação básica em São Carlos: o que os dados do Censo Escolar mostram";
  pres.author = "Larissa Duarte, Laura Medeiros, Luysa Gonçalves, Pedro Prestes";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  defineLayouts(pres);
  const nova = (secao) => pres.addSlide({ masterName: "CONTEUDO", sectionTitle: secao });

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

  // bloco 1: abertura
  let sec = "Abertura";
  pres.addSection({ title: sec });

  // 1 capa
  let s = pres.addSlide({ masterName: "CAPA", sectionTitle: sec });
  s.addText("SCC0245 · PROCESSAMENTO ANALÍTICO DE DADOS · ICMC/USP", { placeholder: "kicker" });
  s.addText("O que os dados da educação dizem a São Carlos", { placeholder: "title" });
  s.addText([
    { text: "Dados públicos, reunidos num só lugar, para decidir vagas, professores e escolas", options: { color: COR.azul, bold: true, breakLine: true } },
    { text: "Segunda entrega · Profa. Cristina Dutra de Aguiar", options: { color: COR.cinza, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Larissa Pires Moreira Rocha Duarte · 15522358", options: { breakLine: true } },
    { text: "Laura Pazini Medeiros · 15468452", options: { breakLine: true } },
    { text: "Luysa de Souza Gonçalves · 15474077", options: { breakLine: true } },
    { text: "Pedro Henrique de Sousa Prestes · 15507819", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "São Carlos, 2 de dezembro de 2026", options: { color: COR.cinza } },
  ], { placeholder: "body" });
  await desenhaTiles(s);
  texto(s, "Dados públicos do INEP e do IBGE", { x: 8.7, y: 5.4, w: 4.0, h: 0.4, fontSize: 12, color: COR.cinza });
  s.addNotes("Bloco 1 de 4 (cerca de 3 min, slides 1 a 5). Apresentar o grupo e o tema. Público: secretaria municipal de educação e conselho municipal. Falar sem jargão: o que interessa é o que as análises permitem decidir.");

  // 2 problema
  s = nova(sec);
  s.addText("O PROBLEMA", { placeholder: "kicker" });
  s.addText("Onde faltam vagas? Que escolas apoiar primeiro? As respostas estão em dados públicos, mas espalhadas em quatro fontes", { placeholder: "title" });
  const numeros = [
    { v: `${Math.round(+pre.taxa_escolarizacao_bruta)}%`, d: "matrículas de pré-escola em relação às crianças de 4 e 5 anos, numa etapa obrigatória", f: "Censo Escolar × Censo Demográfico" },
    { v: `${Math.round(+creche.taxa_escolarizacao_bruta)}%`, d: "matrículas de creche em relação às crianças de 0 a 3 anos", f: "Censo Escolar × Censo Demográfico" },
    { v: String(prior.length), d: "escolas do 6º ao 9º ano com nota baixa no IDEB e muitos alunos deixando a escola", f: "IDEB × indicadores educacionais" },
  ];
  numeros.forEach((n, i) => {
    const x = M + i * 4.12, w = 3.85;
    card(s, x, Y0 + 0.2, w, 3.4);
    texto(s, n.v, { x: x + 0.35, y: Y0 + 0.45, w: w - 0.7, h: 1.2, fontSize: 64, bold: true, color: COR.azul });
    texto(s, n.d, { x: x + 0.35, y: Y0 + 1.75, w: w - 0.7, h: 1.0, fontSize: 16, color: COR.azulEscuro });
    texto(s, n.f, { x: x + 0.35, y: Y0 + 2.95, w: w - 0.7, h: 0.4, fontSize: 12, color: COR.cinza });
  });
  texto(s, "Cada número exige juntar duas ou três bases públicas, com formatos e calendários diferentes. Foi isso que automatizamos.", { x: M, y: 6.0, w: W - 2 * M, h: 0.6, fontSize: 16, bold: true, color: COR.azulEscuro });
  fonte(s, `Fonte: INEP e IBGE, ${creche.ano} (vagas) e ${q5[0].ano} (escolas)`);
  s.addNotes("Abrir com três números de São Carlos que nenhuma base pública mostra sozinha: é preciso juntar o Censo Escolar com a população do IBGE, e o IDEB com o abandono. Hoje isso exige planilhas enormes (cerca de 400 colunas por ano) e muito trabalho manual. Nós automatizamos essa junção.");

  // 3 o que construímos
  s = nova(sec);
  s.addText("O QUE CONSTRUÍMOS", { placeholder: "kicker" });
  s.addText("Uma base única que junta as fontes públicas e responde perguntas de gestão em segundos", { placeholder: "title" });
  const partes = [
    { ic: "MdCloudDownload", t: "Reúne", d: "baixa os arquivos públicos do INEP e do IBGE e junta tudo numa base só, organizada por escola, etapa, cidade e ano" },
    { ic: "MdVerified", t: "Confere", d: "compara os totais com os números oficiais publicados, para que a base seja confiável" },
    { ic: "MdInsights", t: "Responde", d: "cada pergunta vira uma análise pronta, com gráfico e tabela, para qualquer cidade de SP e qualquer ano de 2022 a 2025" },
  ];
  for (let i = 0; i < partes.length; i++) {
    const p = partes[i], x = M + i * 4.12, w = 3.85;
    card(s, x, Y0, w, 3.3);
    await circuloIcone(s, p.ic, x + 0.3, Y0 + 0.3, 0.8, COR.azul, COR.branco);
    texto(s, p.t, { x: x + 0.3, y: Y0 + 1.3, w: w - 0.6, h: 0.5, fontSize: 22, bold: true, color: COR.azulEscuro });
    texto(s, p.d, { x: x + 0.3, y: Y0 + 1.85, w: w - 0.6, h: 1.3, fontSize: 15 });
  }
  card(s, M, 5.65, W - 2 * M, 0.85, COR.amareloClaro, "termo");
  texto(s, [{ text: "No jargão da área, essa base se chama data warehouse ", options: { bold: true } }, { text: "(armazém de dados): um lugar só, organizado para análise, separado dos sistemas do dia a dia." }], { x: M + 0.3, y: 5.65, w: W - 2 * M - 0.6, h: 0.85, fontSize: 15, color: COR.azulEscuro, valign: "middle" });
  fonte(s, "Carga atual: todo o estado de São Paulo, de 2022 a 2025");
  s.addNotes("Explicar o que foi construído em três verbos: reúne, confere, responde. O termo técnico aparece uma vez, na faixa amarela, para a banca; para o público, é uma base única e confiável.");

  // 4 perguntas
  s = nova(sec);
  s.addText("AS PERGUNTAS", { placeholder: "kicker" });
  s.addText("Seis perguntas de quem decide guiam o trabalho", { placeholder: "title" });
  const perguntas = [
    { ic: "MdChildCare", p: "P1", t: "Onde faltam vagas?", d: "planejar a oferta por etapa", q: "Q1 · Q6" },
    { ic: "MdHandshake", p: "P2", t: "Quem atende cada etapa?", d: "repartir responsabilidades entre redes", q: "Q4" },
    { ic: "MdGroups", p: "P3", t: "Há professores e salas para as turmas?", d: "dimensionar professores e salas", q: "Q3 · Q7" },
    { ic: "MdTrendingDown", p: "P4", t: "Onde o fluxo escolar falha?", d: "focar a correção de fluxo", q: "Q2" },
    { ic: "MdFactCheck", p: "P5", t: "Que escolas apoiar primeiro?", d: "priorizar escolas", q: "Q5" },
    { ic: "MdConstruction", p: "P6", t: "A infraestrutura acompanha os resultados?", d: "orientar investimento", q: "Q7 · Q8" },
  ];
  for (let i = 0; i < perguntas.length; i++) {
    const d = perguntas[i], col = i % 3, lin = Math.floor(i / 3);
    const x = M + col * 4.12, y = Y0 + lin * 2.45, w = 3.85, h = 2.3;
    card(s, x, y, w, h);
    await circuloIcone(s, d.ic, x + 0.3, y + 0.3, 0.75, COR.azul, COR.branco);
    texto(s, d.p, { x: x + 1.2, y: y + 0.42, w: 0.8, h: 0.5, fontSize: 18, bold: true, color: COR.azul, valign: "middle" });
    texto(s, d.q, { x: x + w - 1.45, y: y + 0.42, w: 1.15, h: 0.5, fontSize: 12, color: COR.cinza, align: "right", valign: "middle" });
    texto(s, d.t, { x: x + 0.3, y: y + 1.1, w: w - 0.6, h: 0.6, fontSize: 16, bold: true, color: COR.azulEscuro });
    texto(s, "Decisão: " + d.d, { x: x + 0.3, y: y + 1.78, w: w - 0.6, h: 0.45, fontSize: 13, color: COR.cinza });
  }
  fonte(s, "A seguir, uma resposta por pergunta, com dados de São Carlos");
  s.addNotes("Cada pergunta corresponde a uma decisão de gestão. A apresentação responde uma por uma, sempre com o mesmo formato: a conclusão no título e o gráfico que a sustenta. Para a banca: as etiquetas no canto são as consultas (Q1 a Q8).");

  // 5 fontes
  s = nova(sec);
  s.addText("OS DADOS", { placeholder: "kicker" });
  s.addText("Quatro fontes públicas e gratuitas, reunidas numa base única", { placeholder: "title" });
  const fontes = [
    { ic: "MdSchool", n: "Censo Escolar", o: "INEP, todo ano", d: "alunos, turmas, professores, salas e equipamentos de cada escola" },
    { ic: "MdTrendingDown", n: "Indicadores educacionais", o: "INEP, todo ano", d: "abandono, atraso escolar e formação dos professores" },
    { ic: "MdBarChart", n: "IDEB", o: "INEP, a cada dois anos", d: "nota de 0 a 10 de cada escola, que combina aprovação e prova" },
    { ic: "MdGroups", n: "Censo Demográfico 2022", o: "IBGE", d: "população por idade em cada município" },
  ];
  for (let i = 0; i < fontes.length; i++) {
    const f = fontes[i], x = M + i * 3.08, w = 2.85, h = 3.3;
    card(s, x, Y0, w, h);
    await circuloIcone(s, f.ic, x + 0.3, Y0 + 0.3, 0.7, COR.azul, COR.branco);
    texto(s, f.n, { x: x + 0.3, y: Y0 + 1.15, w: w - 0.6, h: 0.65, fontSize: 17, bold: true, color: COR.azulEscuro });
    texto(s, f.o, { x: x + 0.3, y: Y0 + 1.8, w: w - 0.6, h: 0.35, fontSize: 13, bold: true, color: COR.verde });
    texto(s, f.d, { x: x + 0.3, y: Y0 + 2.2, w: w - 0.6, h: 1.0, fontSize: 14 });
  }
  card(s, M, 5.75, W - 2 * M, 0.75, COR.amareloClaro, "faixa");
  texto(s, "Carga atual: todo o estado de São Paulo, de 2022 a 2025 · exemplos em São Carlos", { x: M + 0.3, y: 5.75, w: W - 2 * M - 0.6, h: 0.75, fontSize: 16, bold: true, color: COR.azulEscuro, valign: "middle" });
  fonte(s, "Fonte: INEP (microdados e indicadores) · IBGE (SIDRA, tabela 9514)");
  s.addNotes("Destacar só o essencial: o que cada fonte traz. São todas públicas e gratuitas. Carregamos todo o estado de São Paulo, de 2022 a 2025; os exemplos são de São Carlos.");

  // bloco 2: resultados
  sec = "Resultados";
  pres.addSection({ title: sec });

  // 6 Q1 retrato
  const total = +q1b.find((r) => !r.nivel).matriculas;
  const etapas = q1b.filter((r) => r.etapadetalhada);
  const fund = etapas.filter((r) => r.nivel === "Ensino fundamental").reduce((a, r) => a + +r.matriculas, 0);
  const sp = q1a.filter((r) => r.territorio === "SP").reduce((a, r) => a + +r.matriculas, 0);
  s = nova(sec);
  s.addText("RETRATO · QUANTOS ALUNOS E EM QUE ETAPA", { placeholder: "kicker" });
  s.addText(`Em ${q1b[0].ano}, São Carlos tem ${num(total)} matrículas na educação básica; ${Math.round((100 * fund) / total)}% estão no ensino fundamental`, { placeholder: "title" });
  barrasH(s, {
    x: M, y: Y0 + 0.2, rotW: 2.2, barW: 7.0, escala: Math.max(...etapas.map((r) => +r.matriculas)), passo: 0.56, alt: 0.4,
    linhas: etapas.map((r) => ({ rot: r.etapadetalhada, v: +r.matriculas, txt: num(r.matriculas), cor: r.nivel === "Ensino fundamental" ? COR.destaque : COR.contexto })),
  });
  texto(s, `Em destaque, o ensino fundamental (anos iniciais e finais). EJA: educação de jovens e adultos. O município reúne ${num((100 * total) / sp, 1)}% das ${num(sp / 1e6, 1)} milhões de matrículas do estado.`, { x: M, y: 6.2, w: W - 2 * M, h: 0.6, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Censo Escolar ${q1b[0].ano}`);
  s.addNotes(`Bloco 2 de 4 (cerca de 3 min, slides 6 a 9). Consulta Q1 (drill-down e roll-up). Começamos pelo retrato: quantos alunos há e em que etapa. Os anos iniciais são a maior etapa; somados aos anos finais, o fundamental tem ${num(fund)} matrículas.`);

  // 7 Q6 vagas
  s = nova(sec);
  s.addText("P1 · ONDE FALTAM VAGAS?", { placeholder: "kicker" });
  s.addText(`Em ${creche.ano}, as matrículas equivaliam a ${Math.round(+creche.taxa_escolarizacao_bruta)}% das crianças de 0 a 3 anos e a ${Math.round(+pre.taxa_escolarizacao_bruta)}% das de 4 e 5; dos 6 anos em diante, passam de 100%`, { placeholder: "title" });
  barrasH(s, {
    x: M, y: Y0 + 0.75, rotW: 2.0, barW: 5.6, escala: 115, passo: 0.62, alt: 0.44, ref: { v: 100, rot: "100%: uma matrícula por pessoa na idade" },
    linhas: q6.map((r) => ({ rot: r.etapadetalhada, v: +r.taxa_escolarizacao_bruta, txt: `${num(r.taxa_escolarizacao_bruta)}%`, extra: `${num(r.matriculas)} / ${num(r.pessoas)}`, cor: +r.taxa_escolarizacao_bruta < 100 ? COR.destaque : COR.contexto })),
  });
  texto(s, "Ao lado de cada taxa: matrículas / pessoas na idade da etapa. Acima de 100% entram alunos atrasados e de outros municípios. Abaixo de 100%, há menos matrículas que crianças na idade: sinal de falta de vagas ou de procura menor.", { x: M, y: 6.05, w: W - 2 * M, h: 0.75, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Censo Escolar ${creche.ano} · IBGE, Censo Demográfico ${creche.ano}`);
  s.addNotes(`Consulta Q6 (drill-across). Taxa de escolarização bruta: matrículas da etapa divididas pela população na idade da etapa, em ${creche.ano}, ano do Censo Demográfico. A pré-escola é obrigatória e tem ${num(faltaPre)} matrículas a menos que crianças de 4 e 5 anos. A creche não é obrigatória; ${num(creche.taxa_escolarizacao_bruta, 1)}% atendia aos 50% do PNE 2014–2024, mas fica abaixo dos 60% da Meta 1.a do PNE 2026–2036 (Lei 15.388/2026); a meta mede crianças atendidas na idade, que a taxa bruta só aproxima; e cada 10 pontos percentuais equivalem a cerca de ${num(Math.round(+creche.pessoas / 10 / 10) * 10)} vagas.`);

  // 8 Q4 redes
  s = nova(sec);
  s.addText("P2 · QUEM ATENDE CADA ETAPA?", { placeholder: "kicker" });
  s.addText("O município responde pela infância; o estado, pelos anos finais e pelo ensino médio", { placeholder: "title" });
  legenda(s, M + 2.35, Y0, REDES);
  const pilhaW = 8.6, x0p = M + 2.35;
  q4.filter((r) => !r.etapadetalhada.startsWith("EJA")).forEach((r, i) => {
    const y = Y0 + 0.6 + i * 0.66;
    const vals = REDES.map((k) => +(r[k.toLowerCase()] || 0));
    const tot = vals.reduce((a, b) => a + b, 0);
    texto(s, r.etapadetalhada, { x: M, y, w: 2.2, h: 0.48, fontSize: 14, align: "right", valign: "middle" });
    let x = x0p;
    REDES.forEach((k, j) => {
      if (!vals[j]) return;
      const w = (vals[j] / tot) * pilhaW;
      s.addShape("rect", { x, y, w, h: 0.48, fill: { color: REDE[k] }, line: { color: COR.branco, width: 1 }, objectName: `${r.etapadetalhada} ${k}` });
      if (vals[j] / tot >= 0.08) texto(s, `${Math.round((100 * vals[j]) / tot)}%`, { x, y, w, h: 0.48, fontSize: 13, bold: true, color: COR.azulEscuro, align: "center", valign: "middle" });
      x += w;
    });
  });
  texto(s, `Participação de cada rede nas matrículas de ${q4[0].ano}. Nos anos iniciais, município e estado dividem o atendimento. A educação de jovens e adultos (EJA) é municipal no fundamental e estadual no médio.`, { x: M, y: 6.05, w: W - 2 * M, h: 0.75, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Censo Escolar ${q4[0].ano}`);
  s.addNotes("Consulta Q4 (pivot). Quem é responsável por quê. A rede municipal tem a maior parte da creche e da pré-escola; a estadual, dos anos finais e do médio. A rede privada tem cerca de um quarto das matrículas em quase todas as etapas. Os percentuais abaixo de 8% (estadual e federal na educação infantil, federal no médio) não têm rótulo.");

  // 9 Q3 professores
  const est = (etapa) => q3.filter((r) => r.dependencia === "Estadual" && r.etapadetalhada === etapa);
  const varia = (d, c) => Math.round((100 * (+d[d.length - 1][c] - +d[0][c])) / +d[0][c]);
  const af = est("Anos finais"), em = est("Ensino médio");
  const mun = q3.filter((r) => r.dependencia === "Municipal" && r.etapadetalhada === "Anos finais");
  const maiorQueda = af.slice(1).map((r, i) => ({ ano: +r.ano, q: +af[i].vinculos_docentes - +r.vinculos_docentes })).sort((a, b) => b.q - a.q)[0];
  s = nova(sec);
  s.addText("P3 · HÁ PROFESSORES E SALAS PARA AS TURMAS?", { placeholder: "kicker" });
  const vAf = Math.abs(varia(af, "vinculos_docentes")), vEm = Math.abs(varia(em, "vinculos_docentes"));
  const vinculos = vAf === vEm ? `${vAf}% desde ${af[0].ano}, nos anos finais e no médio` : `${vAf}% nos anos finais e ${vEm}% no médio desde ${af[0].ano}`;
  s.addText(`Na rede estadual, os vínculos de professores caíram ${vinculos}; as turmas caíram ${Math.abs(varia(af, "turmas"))}% e ${Math.abs(varia(em, "turmas"))}%`, { placeholder: "title" });
  const vmax = Math.max(...q3.map((r) => +r.vinculos_docentes));
  [["Anos finais, rede estadual", af], ["Ensino médio, rede estadual", em]].forEach(([titulo, d], p) => {
    const x = M + p * 6.2, base = 5.55, altMax = 2.3;
    texto(s, titulo, { x, y: Y0, w: 5.8, h: 0.4, fontSize: 18, bold: true, color: COR.azulEscuro });
    texto(s, `vínculos de professores: ${varia(d, "vinculos_docentes")}% de ${d[0].ano} a ${d[d.length - 1].ano}`.replace("-", "−"), { x, y: Y0 + 0.42, w: 5.8, h: 0.35, fontSize: 14, color: COR.cinza });
    d.forEach((r, i) => {
      const cx = x + 0.2 + i * 1.4, bw = 0.85, h = (+r.vinculos_docentes / vmax) * altMax;
      const cor = i === 0 || i === d.length - 1 ? COR.destaque : COR.contexto;
      s.addShape("rect", { x: cx, y: base - h, w: bw, h, fill: { color: cor }, line: { color: cor }, objectName: `${titulo} ${r.ano}` });
      texto(s, num(r.vinculos_docentes), { x: cx - 0.25, y: base - h - 0.38, w: bw + 0.5, h: 0.32, fontSize: 15, bold: true, align: "center" });
      texto(s, r.ano, { x: cx - 0.25, y: base + 0.08, w: bw + 0.5, h: 0.3, fontSize: 14, bold: true, align: "center" });
      texto(s, `${r.turmas} turmas`, { x: cx - 0.3, y: base + 0.4, w: bw + 0.6, h: 0.3, fontSize: 12, align: "center", color: COR.cinza });
    });
    linha(s, x + 0.1, base, x + 5.8, base, COR.linha, 1);
  });
  texto(s, "Anos finais: 6º ao 9º ano. Vínculo: um professor numa etapa de uma escola; o mesmo professor pode contar mais de uma vez.", { x: M, y: 6.45, w: W - 2 * M, h: 0.4, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Censo Escolar ${af[0].ano} a ${af[af.length - 1].ano}`);
  s.addNotes(`Consulta Q3 (slice and dice). Nos anos finais (6º ao 9º ano), ${num(af[0].vinculos_docentes)} vínculos em ${af[0].ano} e ${num(af[af.length - 1].vinculos_docentes)} em ${af[af.length - 1].ano}, com ${num(af[0].turmas)} turmas em ${af[0].ano} e ${num(af[af.length - 1].turmas)} em ${af[af.length - 1].ano}. No médio, ${num(em[0].vinculos_docentes)} e ${num(em[em.length - 1].vinculos_docentes)}, com ${em[0].turmas} e ${em[em.length - 1].turmas} turmas. A maior queda foi de ${maiorQueda.ano - 1} para ${maiorQueda.ano}; antes de concluir que faltam professores, vale conferir com a Diretoria de Ensino se a forma de registro mudou. Na rede municipal, os anos finais são pequenos (${num(mun[mun.length - 1].turmas)} turmas e ${num(mun[mun.length - 1].vinculos_docentes)} vínculos em ${mun[mun.length - 1].ano}).`);

  // bloco 3: resultados
  // 10 Q7 salas
  const porRede = Object.fromEntries(q7.map((r) => [r.dependencia, r]));
  const redesQ7 = REDES.filter((k) => porRede[k]);
  s = nova(sec);
  s.addText("P3 · HÁ PROFESSORES E SALAS PARA AS TURMAS?", { placeholder: "kicker" });
  s.addText(`Nas redes estadual e municipal, há ${num(porRede.Estadual.turmas_por_sala, 1)} turma por sala em uso; na privada, ${num(porRede.Privada.turmas_por_sala, 1)}`, { placeholder: "title" });
  [["Turmas por sala de aula em uso", "turmas_por_sala", 2, 1.6], ["Matrículas por sala de aula em uso", "matriculas_por_sala", 1, 46]].forEach(([titulo, campo, casas, escala], p) => {
    const x = M + p * 6.2;
    texto(s, titulo, { x, y: Y0, w: 5.8, h: 0.4, fontSize: 18, bold: true, color: COR.azulEscuro });
    barrasH(s, {
      x, y: Y0 + 0.75, rotW: 1.2, barW: 3.3, escala, passo: 0.62, alt: 0.44,
      linhas: redesQ7.map((k) => ({ rot: k, v: +porRede[k][campo], txt: num(porRede[k][campo], casas), cor: REDE[k] })),
    });
  });
  texto(s, "A sala é usada em mais de um turno. Sem o número de turnos, o dado mostra a ocupação, mas não diz sozinho se falta sala.", { x: M, y: 6.05, w: W - 2 * M, h: 0.75, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Censo Escolar ${q7[0].ano}`);
  s.addNotes(`Bloco 3 de 4 (cerca de 3 min, slides 10 a 13). Consulta Q7 (drill-across). Estadual e municipal têm a mesma ocupação (${num(porRede.Estadual.turmas_por_sala, 2)} e ${num(porRede.Municipal.turmas_por_sala, 2)} turma por sala); a privada, ${num(porRede.Privada.turmas_por_sala, 2)}; a federal, ${num(porRede.Federal.turmas_por_sala, 2)}. Por sala, a rede estadual tem ${num(porRede.Estadual.matriculas_por_sala, 1)} matrículas; a municipal, ${num(porRede.Municipal.matriculas_por_sala, 1)}. Equipamento multimídia: ${num(porRede.Estadual.matriculas_por_multimidia)} alunos por equipamento na estadual e ${num(porRede.Municipal.matriculas_por_multimidia)} na municipal.`);

  // 11 Q2 fluxo
  const anos = [...new Set(q2.map((r) => +r.ano))].sort();
  s = nova(sec);
  s.addText("P4 · ONDE O FLUXO ESCOLAR FALHA?", { placeholder: "kicker" });
  s.addText(`Na rede municipal, a parcela de alunos atrasados do 6º ao 9º ano cai, mas fica acima da média do estado desde ${desde}`, { placeholder: "title" });
  ["Municipal", "Estadual"].forEach((rede, p) => {
    const x = M + p * 6.2, px0 = x + 0.6, px1 = x + 4.3, py0 = Y0 + 0.75, py1 = Y0 + 3.55, vmaxD = 12;
    const xy = (i, v) => [px0 + (i * (px1 - px0)) / (anos.length - 1), py1 - (v / vmaxD) * (py1 - py0)];
    texto(s, "Rede " + rede.toLowerCase(), { x, y: Y0, w: 5.8, h: 0.4, fontSize: 18, bold: true, color: COR.azulEscuro });
    [0, 6, 12].forEach((v) => {
      linha(s, px0, xy(0, v)[1], px1, xy(0, v)[1], "E6E6E6", 0.75);
      texto(s, `${v}%`, { x: x, y: xy(0, v)[1] - 0.15, w: 0.5, h: 0.3, fontSize: 12, color: COR.cinza, align: "right" });
    });
    anos.forEach((a, i) => texto(s, String(a), { x: xy(i, 0)[0] - 0.4, y: py1 + 0.1, w: 0.8, h: 0.3, fontSize: 12, color: COR.cinza, align: "center" }));
    const serie = (nivel) => anos.map((a) => +dist(nivel, rede, a).distorcao);
    const fins = {};
    [["UF", "9E9E9E", 2], ["Município", REDE[rede], 3]].forEach(([nivel, cor, larg]) => {
      const v = serie(nivel);
      for (let i = 1; i < v.length; i++) linha(s, ...xy(i - 1, v[i - 1]), ...xy(i, v[i]), cor, larg);
      v.forEach((vi, i) => { const [cx, cy] = xy(i, vi); s.addShape("ellipse", { x: cx - 0.07, y: cy - 0.07, w: 0.14, h: 0.14, fill: { color: cor }, line: { color: COR.branco, width: 1 } }); });
      fins[nivel] = v[v.length - 1];
    });
    let ym = xy(anos.length - 1, fins["Município"])[1], yu = xy(anos.length - 1, fins.UF)[1];
    if (Math.abs(ym - yu) < 0.3) [ym, yu] = fins["Município"] > fins.UF ? [ym - 0.15, yu + 0.15] : [ym + 0.15, yu - 0.15];
    texto(s, `São Carlos ${num(fins["Município"], 1)}%`, { x: px1 + 0.15, y: ym - 0.15, w: 1.7, h: 0.3, fontSize: 13, bold: true, valign: "middle" });
    texto(s, `SP ${num(fins.UF, 1)}%`, { x: px1 + 0.15, y: yu - 0.15, w: 1.7, h: 0.3, fontSize: 13, color: COR.cinza, valign: "middle" });
  });
  texto(s, "Alunos atrasados (distorção idade-série): dois anos ou mais acima da idade certa para a série, em % dos alunos do 6º ao 9º ano. Linha colorida: São Carlos; cinza: estado de São Paulo.", { x: M, y: 6.05, w: W - 2 * M, h: 0.75, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, Indicadores educacionais ${anos[0]} a ${anos[anos.length - 1]}`);
  s.addNotes(`Consulta Q2 (roll-up). Na rede municipal, a distorção caiu de ${num(dist("Município", "Municipal", desde).distorcao, 1)}% em ${desde} para ${num(distMun, 1)}% em ${anoFinal}, mas está acima do estado (${num(distUf, 1)}%) desde ${desde}; em 2022 estava abaixo. A rede municipal tem só duas escolas de anos finais: a EMEB Profa. Dalila Galli, com ${num(dalila.taxadistorcao, 1)}% de distorção, puxa a média. Na rede estadual, São Carlos fica abaixo do estado em todos os anos. O abandono fica abaixo do estado nas duas redes.`);

  // 12 Q5 escolas
  const NOMES = {
    "MARIVALDO CARLOS DEGAN PROFESSOR": "Prof. Marivaldo Carlos Degan",
    "GABRIEL FELIX DO AMARAL PROFESSOR": "Prof. Gabriel Félix do Amaral",
    "PROFESSOR JOAO BATISTA GASPARIN": "Prof. João Batista Gasparin",
    "ARY PINTO DAS NEVES PROFESSOR": "Prof. Ary Pinto das Neves",
    "BENTO DA SILVA CESAR PROFESSOR": "Prof. Bento da Silva César",
  };
  s = nova(sec);
  s.addText("P5 · QUE ESCOLAS APOIAR PRIMEIRO?", { placeholder: "kicker" });
  s.addText(`${prior.length === 5 ? "Cinco" : prior.length} escolas estaduais do 6º ao 9º ano estão, ao mesmo tempo, na metade com IDEB mais baixo e na metade com mais abandono`, { placeholder: "title" });
  {
    const px0 = M + 0.7, px1 = M + 6.4, py0 = Y0 + 0.4, py1 = Y0 + 4.1;
    const xi = (v) => px0 + ((v - 4.0) / 3.5) * (px1 - px0), ya = (v) => py1 - (v / 4.5) * (py1 - py0);
    texto(s, "↑ abandono", { x: M, y: Y0, w: 2, h: 0.3, fontSize: 12, color: COR.cinza });
    texto(s, `metade das escolas: IDEB ${num(medIdeb, 1)}`, { x: xi(medIdeb) + 0.08, y: Y0, w: 2.5, h: 0.3, fontSize: 12, color: COR.cinza });
    linha(s, px0, py1, px1, py1, COR.linha, 1);
    linha(s, xi(medIdeb), py0, xi(medIdeb), py1, COR.cinza, 1, true);
    linha(s, px0, ya(medAband), px1, ya(medAband), COR.cinza, 1, true);
    [4, 5, 6, 7].forEach((v) => texto(s, num(v, 1), { x: xi(v) - 0.3, y: py1 + 0.08, w: 0.6, h: 0.28, fontSize: 12, color: COR.cinza, align: "center" }));
    [0, 2, 4].forEach((v) => texto(s, `${v}%`, { x: M, y: ya(v) - 0.14, w: 0.55, h: 0.28, fontSize: 12, color: COR.cinza, align: "right" }));
    texto(s, "IDEB →", { x: px1 - 1.2, y: py1 + 0.38, w: 1.2, h: 0.28, fontSize: 12, color: COR.cinza, align: "right" });
    q5.filter((r) => !prior.includes(r)).forEach((r) => s.addShape("ellipse", { x: xi(+r.ideb) - 0.09, y: ya(+r.taxaabandono) - 0.09, w: 0.18, h: 0.18, fill: { color: COR.contexto }, line: { color: COR.branco, width: 1 }, objectName: "escola " + r.nomeescola }));
    prior.forEach((r, i) => {
      const cx = xi(+r.ideb), cy = ya(+r.taxaabandono);
      s.addShape("ellipse", { x: cx - 0.12, y: cy - 0.12, w: 0.24, h: 0.24, fill: { color: COR.destaque }, line: { color: COR.branco, width: 1 }, objectName: "prioritaria " + r.nomeescola });
      texto(s, String(i + 1), { x: cx + 0.14, y: cy - 0.17, w: 0.3, h: 0.32, fontSize: 15, bold: true, color: COR.destaque, valign: "middle" });
    });
  }
  prior.forEach((r, i) => {
    const y = Y0 + 0.2 + i * 0.78;
    texto(s, String(i + 1), { x: 7.6, y, w: 0.4, h: 0.6, fontSize: 22, bold: true, color: COR.destaque });
    texto(s, [
      { text: "E.E. " + (NOMES[r.nomeescola] || r.nomeescola), options: { bold: true, color: COR.azulEscuro, breakLine: true } },
      { text: `IDEB ${num(r.ideb, 1)} · abandono ${num(r.taxaabandono, 1)}% · distorção ${num(r.taxadistorcao, 1)}%`, options: { fontSize: 13, color: COR.cinza } },
    ], { x: 8.05, y, w: 4.7, h: 0.7, fontSize: 15 });
  });
  texto(s, `IDEB: nota de 0 a 10 que combina aprovação e prova. Linhas tracejadas: o meio das ${q5.length} escolas (IDEB ${num(medIdeb, 1)}; abandono ${num(medAband, 1)}%).`, { x: 7.6, y: Y0 + 4.2, w: 5.1, h: 0.6, fontSize: 13, color: COR.cinza });
  fonte(s, `Fonte: INEP, IDEB ${q5[0].ano}, Censo Escolar e indicadores ${q5[0].ano}`);
  s.addNotes(`Consulta Q5 (drill-across). Cada ponto é uma das ${q5.length} escolas de anos finais de São Carlos com IDEB, abandono, distorção e formação docente em ${q5[0].ano}. As cinco em destaque estão no quadrante de cima à esquerda: IDEB baixo e abandono alto. Todas são estaduais: a ação depende de um plano conjunto com a rede estadual.`);

  // 13 Q8 infraestrutura
  const perfis = ["com biblioteca / com banda larga", "com biblioteca / sem banda larga", "sem biblioteca / com banda larga", "sem biblioteca / sem banda larga"];
  const q8r = (rede, p) => q8.find((r) => r.dependencia === rede && r.perfil === p);
  s = nova(sec);
  s.addText("P6 · A INFRAESTRUTURA ACOMPANHA OS RESULTADOS?", { placeholder: "kicker" });
  s.addText("Nas redes municipais de SP, escolas sem banda larga têm IDEB menor; na estadual, o IDEB quase não muda entre os perfis", { placeholder: "title" });
  legenda(s, M + 3.75, Y0, ["Municipal", "Estadual"]);
  {
    const tx0 = M + 3.75, tw = 4.0, lo = 4.7, hi = 5.3, xv = (v) => tx0 + ((v - lo) / (hi - lo)) * tw;
    perfis.forEach((p, i) => {
      const y = Y0 + 0.65 + i * 0.72;
      texto(s, p.replace(" / ", " · "), { x: M, y, w: 3.5, h: 0.44, fontSize: 14, valign: "middle" });
      linha(s, tx0, y + 0.22, tx0 + tw, y + 0.22, "E6E6E6", 1.5);
      const textos = [];
      ["Municipal", "Estadual"].forEach((rede) => {
        const r = q8r(rede, p);
        if (!r || +r.escolas_ideb < 10) { textos.push({ text: `${rede.toLowerCase()}: poucas escolas`, options: { color: COR.cinza } }); return; }
        s.addShape("ellipse", { x: xv(+r.ideb_medio) - 0.13, y: y + 0.09, w: 0.26, h: 0.26, fill: { color: REDE[rede] }, line: { color: COR.branco, width: 1.5 }, objectName: `${rede} ${p}` });
        textos.push({ text: `${rede.toLowerCase()} ` }, { text: num(r.ideb_medio, 2), options: { bold: true } }, { text: ` (${num(r.escolas_ideb)})`, options: { color: COR.cinza } });
      });
      const runs = [];
      textos.forEach((t, j) => { runs.push(t); if (j < textos.length - 1 && (t.text.includes(")") || t.text.includes("poucas"))) runs.push({ text: " · " }); });
      texto(s, runs, { x: tx0 + tw + 0.3, y, w: 4.1, h: 0.44, fontSize: 12, valign: "middle" });
    });
    [4.7, 5.0, 5.3].forEach((v) => texto(s, num(v, 1), { x: xv(v) - 0.3, y: Y0 + 3.5, w: 0.6, h: 0.28, fontSize: 12, color: COR.cinza, align: "center" }));
    texto(s, "IDEB médio · (escolas)", { x: tx0 + tw + 0.3, y: Y0 + 3.5, w: 3, h: 0.28, fontSize: 12, color: COR.cinza });
  }
  texto(s, `6º ao 9º ano, todas as escolas do estado de São Paulo, IDEB ${q8[0].ano}. Perfis com menos de 10 escolas ficam de fora. A comparação mostra uma associação, não prova que a internet causa a nota.`, { x: M, y: 6.05, w: W - 2 * M, h: 0.75, fontSize: 14, color: COR.cinza });
  fonte(s, `Fonte: INEP, IDEB ${q8[0].ano} e Censo Escolar ${q8[0].ano}`);
  const ab = (rede, p) => num(q8r(rede, p).abandono, 2);
  s.addNotes(`Consulta Q8 (drill-across). Aqui saímos de São Carlos para o estado, porque o município tem poucas escolas por perfil. Nas redes municipais, as escolas sem banda larga têm IDEB de ${num(q8r("Municipal", perfis[1]).ideb_medio, 2)} e ${num(q8r("Municipal", perfis[3]).ideb_medio, 2)}, contra ${num(q8r("Municipal", perfis[2]).ideb_medio, 2)} a ${num(q8r("Municipal", perfis[0]).ideb_medio, 2)} nas que têm. O abandono vai no mesmo sentido na rede municipal (${ab("Municipal", perfis[3])}% sem biblioteca e sem banda larga, contra ${ab("Municipal", perfis[0])}% com as duas), mas no sentido contrário na estadual (${ab("Estadual", perfis[3])}% contra ${ab("Estadual", perfis[0])}%). Biblioteca aqui não inclui sala de leitura, por isso quase todas as escolas estaduais aparecem sem biblioteca.`);

  // bloco 4: por trás dos números
  sec = "Como funciona";
  pres.addSection({ title: sec });

  // 14 estrelas
  s = nova(sec);
  s.addText("COMO FUNCIONA · ESQUEMAS ESTRELA", { placeholder: "kicker" });
  s.addText("Por dentro, os dados ficam organizados em cinco assuntos, cada um com o que se mede nele", { placeholder: "title" });
  const estrelas = [
    { ic: "MdSchool", n: "Atendimento", f: "uma etapa atendida por uma escola num ano", g: "escola × etapa × ano", m: "alunos, turmas, professores, abandono, atraso", nota: "juntou três assuntos da 1ª versão" },
    { ic: "MdBarChart", n: "Desempenho", f: "o resultado de uma escola numa edição do IDEB", g: "escola × etapa × edição", m: "IDEB, notas, aprovação" },
    { ic: "MdFactCheck", n: "Formação docente", f: "as aulas de uma escola por grupo de formação", g: "escola × etapa × grupo × ano", m: "% das docências" },
    { ic: "MdGroups", n: "População", f: "pessoas de uma idade morando numa cidade", g: "cidade × idade × ano", m: "pessoas" },
    { ic: "MdConstruction", n: "Infraestrutura", f: "as condições físicas de uma escola num ano", g: "escola × ano", m: "salas em uso, equipamentos" },
  ];
  for (let i = 0; i < estrelas.length; i++) {
    const e = estrelas[i], x = M + i * 2.465, w = 2.3, h = 4.05;
    card(s, x, Y0, w, h, e.nota ? COR.azulClaro : COR.fundoCard, "estrela " + e.n);
    await circuloIcone(s, e.ic, x + 0.25, Y0 + 0.25, 0.6, COR.azul, COR.branco);
    texto(s, e.n, { x: x + 0.25, y: Y0 + 0.95, w: w - 0.5, h: 0.55, fontSize: 15, bold: true, color: COR.azulEscuro, valign: "bottom" });
    texto(s, [
      { text: "Registra: ", options: { bold: true } }, { text: e.f, options: { breakLine: true } },
      { text: "Detalhe: ", options: { bold: true } }, { text: e.g, options: { breakLine: true } },
      { text: "Mede: ", options: { bold: true } }, { text: e.m },
    ], { x: x + 0.25, y: Y0 + 1.58, w: w - 0.5, h: 1.85, fontSize: 12, paraSpaceAfter: 4 });
    if (e.nota) texto(s, e.nota, { x: x + 0.25, y: Y0 + 3.5, w: w - 0.5, h: 0.4, fontSize: 11, bold: true, color: COR.azul });
  }
  texto(s, "No jargão, cada assunto é um esquema estrela: o registro no centro (o fato), ligado às referências que o descrevem (as dimensões).", { x: M, y: 6.3, w: W - 2 * M, h: 0.5, fontSize: 14, color: COR.cinza });
  fonte(s, "Relatório 02, Seção 2 e Apêndice A");
  s.addNotes("Bloco 4 de 4 (cerca de 4 min 30 s, slides 14 a 21). Cada estrela registra um tipo de evento. Matrículas e turmas se somam em qualquer dimensão; taxas, notas e IDEB entram por média ponderada pelas matrículas. A maior correção está em Atendimento: matrícula, turmas e docentes, e rendimento e distorção, tinham o mesmo grão e viraram uma só estrela. Desempenho, formação docente, população e infraestrutura continuam separadas porque têm grão ou origem diferentes. Os desenhos completos estão no relatório, Apêndice A.");

  // 15 constelação
  s = nova(sec);
  s.addText("COMO FUNCIONA · CONSTELAÇÃO DE FATOS", { placeholder: "kicker" });
  s.addText("Sete referências comuns (quando, onde, que escola, que etapa...) ligam os assuntos, e é por elas que as fontes se cruzam", { placeholder: "title" });
  const dims = [
    ["tempo", "dia → mês → ano", "11111"],
    ["lugar", "cidade → estado → região", "11111"],
    ["escola", "guarda as mudanças de cada escola ao longo dos anos", "11101"],
    ["etapa", "creche, pré-escola... → nível de ensino", "11100"],
    ["infraestrutura", "biblioteca, banda larga e outros 8 itens", "11001"],
    ["formação do professor", "5 grupos de adequação", "00100"],
    ["faixa etária", "idade → faixa da etapa", "00010"],
  ];
  const cabT = ["Referência (dimensão)", "Atendimento", "Desempenho", "Formação docente", "População", "Infraestrutura"].map((t, j) => ({ text: t, options: { bold: true, color: COR.branco, fill: { color: COR.azul }, align: j ? "center" : "left" } }));
  const corpoT = dims.map(([d, h, m], i) => [
    { text: [{ text: d, options: { bold: true, color: COR.azulEscuro } }, { text: "  " + h, options: { color: COR.cinza } }], options: { fill: { color: i % 2 ? COR.branco : COR.fundoCard } } },
    ...[...m].map((c) => ({ text: c === "1" ? "●" : "", options: { align: "center", color: COR.azul, fill: { color: i % 2 ? COR.branco : COR.fundoCard } } })),
  ]);
  s.addTable([cabT, ...corpoT], { x: M, y: Y0, w: W - 2 * M, colW: [4.13, 1.6, 1.6, 1.6, 1.6, 1.6], fontSize: 13, rowH: 0.46, fontFace: "Arial", border: { type: "solid", pt: 0.5, color: COR.linha }, valign: "middle", margin: [0.04, 0.1, 0.04, 0.1] });
  texto(s, "● o assunto usa a referência. Tempo e lugar ligam todos os assuntos. No jargão, o conjunto se chama constelação de fatos.", { x: M, y: 6.0, w: W - 2 * M, h: 0.6, fontSize: 14, color: COR.cinza });
  fonte(s, "Relatório 02, Seção 3 e Apêndice A");
  s.addNotes("A constelação: as dimensões compartilhadas têm os mesmos atributos em todas as estrelas. É por elas que juntamos matrícula e população (P1), IDEB, abandono e formação docente (P5) e salas e turmas (P3). A localização agora liga todas as estrelas, e o tempo é uma só dimensão, no nível de dia.");

  // 16 correções
  s = nova(sec);
  s.addText("O QUE MELHORAMOS DESDE A 1ª VERSÃO", { placeholder: "kicker" });
  s.addText("O que a avaliação da primeira versão pediu e o que mudamos", { placeholder: "title" });
  const correcoes = [
    ["Três assuntos tinham o mesmo nível de detalhe", "Viraram um só, Atendimento: alunos, turmas, professores, abandono e atraso"],
    ["Revisar todos os assuntos", "IDEB, formação, população e infraestrutura seguem separados: detalhe ou origem diferentes"],
    ["Contar alunos de forma somável", "O total de alunos agora soma certo por escola, etapa, ano ou cidade"],
    ["Cada assunto deve registrar um acontecimento", "Cada registro é um acontecimento (uma escola atendendo uma etapa num ano) com suas medidas"],
    ["Vários tipos de ano misturados", "Um só calendário, no nível do dia, para todas as fontes"],
    ["Escola sem o lugar ao cruzar dados", "O lugar (cidade, estado) virou referência comum a todos os assuntos"],
    ["A análise de infraestrutura estava mal classificada", "Ela passou a cruzar dois assuntos (desempenho e atendimento), como deve"],
    ["Escopo indefinido", "6 perguntas, 5 assuntos e 8 análises, todas prontas"],
    ["Documentação de 40 páginas", "Relatório de 7 páginas, com as figuras no apêndice"],
  ];

  const cabC = ["#", "O que a avaliação pediu", "O que mudamos"].map((t) => ({ text: t, options: { bold: true, color: COR.branco, fill: { color: COR.azul } } }));
  const corpoC = correcoes.map(([a, b], i) => [String(i + 1), a, b].map((t, j) => ({ text: t, options: { bold: j === 0, color: j === 0 ? COR.azul : COR.texto, fill: { color: i % 2 ? COR.branco : COR.fundoCard } } })));
  s.addTable([cabC, ...corpoC], { x: M, y: Y0 - 0.1, w: W - 2 * M, colW: [0.5, 4.4, 7.23], fontSize: 14, rowH: 0.45, fontFace: "Arial", border: { type: "solid", pt: 0.5, color: COR.linha }, valign: "middle", margin: [0.04, 0.1, 0.04, 0.1] });
  fonte(s, "Comentários da correção do 1º trabalho · Relatório 02, Tabelas 1 a 4");
  s.addNotes("Este slide atende ao pedido do enunciado de ressaltar as correções (em termos técnicos: estrelas 1, 2 e 3 fundidas em Atendimento; matrícula aditiva; tipoAno substituído pela dimensão tempo no nível de dia; localização ligada a todas as estrelas; Q8 como drill-across). Destacar as duas maiores: a fusão das estrelas de mesmo grão em Atendimento, e a dimensão tempo única, no nível de dia. As mudanças avaliadas e não feitas (como reunir o IDEB, que é bienal) estão justificadas no relatório.");

  // 17 atualização
  s = nova(sec);
  s.addText("COMO FUNCIONA · ATUALIZAÇÃO", { placeholder: "kicker" });
  s.addText("Um processo automático leva os arquivos públicos até as respostas, e se repete a cada novo Censo", { placeholder: "title" });
  const etapasP = [
    ["1. Baixar", "arquivos públicos do INEP e do IBGE", "automático"],
    ["2. Guardar", "o original, sem alteração, para conferência", "camada bronze"],
    ["3. Limpar e juntar", "corrige formatos e liga as fontes", "camada silver"],
    ["4. Organizar", "monta os cinco assuntos", "camada gold"],
    ["5. Responder", "banco de dados, painel e relatório", "PostgreSQL"],
  ];

  etapasP.forEach(([n, d, t], i) => {
    const x = M + i * 2.46, w = 2.05, h = 2.1, dw = n === "5. Responder";
    card(s, x, Y0, w, h, dw ? COR.azulClaro : COR.fundoCard, "etapa " + n);
    texto(s, n, { x: x + 0.2, y: Y0 + 0.15, w: w - 0.4, h: 0.55, fontSize: 15, bold: true, color: COR.azulEscuro, valign: "bottom" });
    texto(s, d, { x: x + 0.2, y: Y0 + 0.8, w: w - 0.4, h: 0.75, fontSize: 13 });
    texto(s, t, { x: x + 0.2, y: Y0 + 1.6, w: w - 0.4, h: 0.35, fontSize: 12, bold: true, color: COR.verde });
    if (i < etapasP.length - 1) texto(s, "→", { x: x + w, y: Y0 + 0.75, w: 0.41, h: 0.5, fontSize: 24, color: COR.cinza, align: "center", valign: "middle" });
  });
  const stats = [
    ["981 mil", "registros de escolas e população de SP, de 2022 a 2025"],
    ["6 de 6", "conferências sem erro contra os totais oficiais do INEP e do IBGE"],
    ["1 comando", "atualiza tudo quando sai um novo Censo; serve para qualquer estado"],
  ];

  stats.forEach(([v, d], i) => {
    const x = M + i * 4.12;
    texto(s, v, { x, y: Y0 + 2.6, w: 3.85, h: 0.75, fontSize: 36, bold: true, color: COR.azul });
    texto(s, d, { x, y: Y0 + 3.4, w: 3.85, h: 0.9, fontSize: 14 });
  });
  fonte(s, "Relatório 02, Seções 4 e 5 e Apêndice B");
  s.addNotes("Para a banca: arquitetura medalhão (PySpark e Parquet); bronze guarda o original, silver limpa e integra, gold monta o modelo dimensional, e o PostgreSQL serve as consultas. O Spark lê só as cerca de 50 colunas usadas das cerca de 400 de cada ano. A validação confere as matrículas com os totais do próprio Censo e a população com os grupos de idade do IBGE. O desenho C4 está no relatório, Apêndice B.");

  // 18 e 19 possibilidades
  sec = "Possibilidades";
  pres.addSection({ title: sec });
  s = nova(sec);
  s.addText("POSSIBILIDADES · PAINEL", { placeholder: "kicker" });
  s.addText("Um painel interativo responde as mesmas perguntas para qualquer cidade de SP e qualquer ano", { placeholder: "title" });
  const imgH = (5.4 * 880) / 1080;
  s.addImage({ path: path.join(__dirname, "painel.png"), x: M, y: Y0, w: 5.4, h: imgH, altText: "Tela do painel com o retrato de São Carlos em 2025", objectName: "painel" });
  s.addShape("rect", { x: M, y: Y0, w: 5.4, h: imgH, fill: { type: "none" }, line: { color: COR.linha, width: 1 }, objectName: "moldura painel" });
  const recursos = [
    ["MdTravelExplore", "Escolha a cidade e o ano", "os 645 municípios de SP, de 2022 a 2025"],
    ["MdShortText", "A conclusão em uma frase", "cada gráfico vem com um título que resume o que ele mostra"],
    ["MdZoomIn", "Detalhe com um clique", "do nível de ensino às etapas de cada nível"],
    ["MdTableView", "Os números completos", "uma tabela sob cada gráfico, para copiar e conferir"],
  ];
  for (let i = 0; i < recursos.length; i++) {
    const [ic, t, d] = recursos[i], y = Y0 + i * 1.12;
    await circuloIcone(s, ic, 6.5, y, 0.7, COR.azul, COR.branco);
    texto(s, t, { x: 7.4, y, w: 5.3, h: 0.38, fontSize: 17, bold: true, color: COR.azulEscuro });
    texto(s, d, { x: 7.4, y: y + 0.4, w: 5.3, h: 0.5, fontSize: 14 });
  }
  fonte(s, "Roda num computador comum ou num servidor da prefeitura");
  s.addNotes("Mostrar que as análises não ficam presas a esta apresentação: o painel refaz tudo para qualquer cidade e ano. Se houver tempo e internet, abrir o painel ao vivo e trocar para outro município. Para a banca: app Dash sobre o PostgreSQL, que executa o mesmo SQL das consultas.");

  s = nova(sec);
  s.addText("POSSIBILIDADES · PRÓXIMAS ANÁLISES", { placeholder: "kicker" });
  s.addText("A mesma base permite outras análises, sem refazer o trabalho de juntar os dados", { placeholder: "title" });
  const ideias = [
    ["MdCompareArrows", "Comparar com outras cidades", "São Carlos ao lado de Araraquara, Rio Claro ou de cidades do mesmo porte"],
    ["MdTimeline", "Acompanhar ano a ano", "se as cinco escolas prioritárias melhoram depois de um plano de apoio"],
    ["MdFlag", "Medir o caminho até as metas", "creche, pré-escola e atraso frente às metas do Plano Nacional de Educação"],
    ["MdChildCare", "Antecipar a demanda", "as crianças de 0 a 3 anos de hoje são os alunos da pré-escola de amanhã"],
    ["MdPersonSearch", "Olhar para os professores", "formação dos professores escola a escola, ao lado dos resultados"],
    ["MdAddchart", "Somar dados da prefeitura", "como a fila da creche ou o transporte escolar, nas mesmas referências"],
  ];
  for (let i = 0; i < ideias.length; i++) {
    const [ic, t, d] = ideias[i], col = i % 3, lin = Math.floor(i / 3);
    const x = M + col * 4.12, y = Y0 + lin * 2.35, w = 3.85, h = 2.25;
    card(s, x, y, w, h);
    await circuloIcone(s, ic, x + 0.3, y + 0.3, 0.7, COR.verde, COR.branco);
    texto(s, t, { x: x + 0.3, y: y + 1.1, w: w - 0.6, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
    texto(s, d, { x: x + 0.3, y: y + 1.5, w: w - 0.6, h: 0.7, fontSize: 13 });
  }
  fonte(s, "As cinco primeiras usam só os dados já carregados; a última exige incluir dados da prefeitura");
  s.addNotes("Abrir o leque: o trabalho pesado (baixar, limpar, juntar, conferir) está feito; novas perguntas viram novas análises sobre a mesma base. Ser honesto sobre os limites: a população por idade é do Censo 2022, e dados próprios da prefeitura (como a fila da creche) precisariam ser incluídos.");

  // 20 decisões
  sec = "Fechamento";
  pres.addSection({ title: sec });
  s = nova(sec);
  s.addText("O QUE FAZER COM ISSO", { placeholder: "kicker" });
  s.addText("Três decisões que os dados sustentam", { placeholder: "title" });
  const acoes = [
    ["MdChildCare", "Completar a pré-escola e ampliar a creche", `Pré-escola, obrigatória: ${num(faltaPre)} matrículas a menos que crianças de 4 e 5 anos. Creche: ${Math.round(+creche.taxa_escolarizacao_bruta)}%, abaixo dos 60% da meta do PNE 2026–2036.`, "P1"],
    ["MdTrendingDown", "Acompanhar a EMEB Profa. Dalila Galli", `${num(dalila.taxadistorcao, 1)}% de alunos atrasados, a maior parcela entre as ${q5.length} escolas do 6º ao 9º ano com IDEB; ela leva a rede municipal a ${num(distMun, 1)}%, acima dos ${num(distUf, 1)}% do estado.`, "P4"],
    ["MdFactCheck", `Apoiar ${prior.length === 5 ? "cinco" : prior.length} escolas estaduais`, "Plano conjunto com a rede estadual para as escolas com nota baixa e mais abandono.", "P5"],
  ];
  for (let i = 0; i < acoes.length; i++) {
    const [ic, t, d, q] = acoes[i], x = M + i * 4.12, w = 3.85, h = 3.75;
    card(s, x, Y0, w, h, COR.azulEscuro, "decisao " + (i + 1));
    await circuloIcone(s, ic, x + 0.3, Y0 + 0.3, 0.75, COR.amarelo, COR.azulEscuro);
    texto(s, q, { x: x + w - 1.45, y: Y0 + 0.42, w: 1.15, h: 0.5, fontSize: 13, bold: true, color: COR.amarelo, align: "right", valign: "middle" });
    texto(s, t, { x: x + 0.3, y: Y0 + 1.25, w: w - 0.6, h: 0.75, fontSize: 18, bold: true, color: COR.branco });
    texto(s, d, { x: x + 0.3, y: Y0 + 2.05, w: w - 0.6, h: 1.55, fontSize: 14, color: COR.azulClaro });
  }
  texto(s, "As mesmas análises servem a qualquer cidade de São Paulo.", { x: M, y: 6.1, w: W - 2 * M, h: 0.5, fontSize: 16, bold: true, color: COR.azulEscuro });
  fonte(s, "Fontes: INEP e IBGE, 2022 a 2025");
  s.addNotes("Fechar com o pedido ao público: três ações concretas, ligadas a P1, P4 e P5. Reforçar que o data warehouse serve para outros municípios e anos.");

  // 21 perguntas
  s = pres.addSlide({ masterName: "CAPA", sectionTitle: sec });
  s.addText("OBRIGADO", { placeholder: "kicker" });
  s.addText("Perguntas?", { placeholder: "title" });
  s.addText([
    { text: "4 fontes públicas · 6 perguntas · 8 análises · 645 municípios", options: { bold: true, color: COR.azul, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Código, relatório, painel e slides:", options: { color: COR.cinza, breakLine: true } },
    { text: "github.com/phprestes/OLAP-Brazil-School-Census", options: { color: COR.azul, hyperlink: { url: "https://github.com/phprestes/OLAP-Brazil-School-Census" }, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Larissa Duarte · Laura Medeiros · Luysa Gonçalves · Pedro Prestes", options: { color: COR.cinza } },
  ], { placeholder: "body" });
  await desenhaTiles(s);
  s.addNotes("Encerrar e abrir para perguntas. Para a banca: o SQL de cada consulta e as tabelas de resultado estão no PDF da entrega e no relatório.");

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
