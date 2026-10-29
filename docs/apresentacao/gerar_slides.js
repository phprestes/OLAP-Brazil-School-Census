// Gera apresentacao.pptx. Uso: npm install pptxgenjs react-icons react react-dom sharp && node gerar_slides.js
const path = require("path");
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

async function icone(nome, cor, tamanho = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(
    React.createElement(Md[nome], { color: "#" + cor, size: tamanho })
  );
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
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.7, w: W - 2 * M - 2.0, h: 0.8, fontSize: 30, bold: true, color: COR.azulEscuro, align: "left", valign: "top", margin: 0 }, text: "" } },
      { text: { text: "Data Warehouse do Censo Escolar · SCC0245 · ICMC/USP", options: { x: M, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: COR.cinza, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: COR.cinza, align: "right" },
  });
}

// Etiqueta de quem fala, no canto superior direito
function falante(slide, nome) {
  slide.addText(nome, {
    shape: "roundRect", rectRadius: 0.15, x: W - M - 1.7, y: 0.3, w: 1.7, h: 0.42,
    fill: { color: COR.azulClaro }, color: COR.azul, fontSize: 12, bold: true, align: "center", valign: "middle",
    isTextBox: true, objectName: "falante",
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

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Data Warehouse do Censo Escolar";
  pres.author = "Larissa Duarte, Laura Medeiros, Luysa Gonçalves, Pedro Prestes";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  defineLayouts(pres);

  // ---------------------------------------------------------------- 1 capa
  pres.addSection({ title: "Abertura e problema" });
  let s = pres.addSlide({ masterName: "CAPA", sectionTitle: "Abertura e problema" });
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
  for (const t of tiles) {
    s.addShape("roundRect", { x: t.x, y: t.y, w: 1.9, h: 1.9, rectRadius: 0.2, fill: { color: t.cor }, line: { color: t.cor }, objectName: "tile" });
    s.addImage({ data: await icone(t.ic, t.ci), x: t.x + 0.5, y: t.y + 0.5, w: 0.9, h: 0.9, altText: t.ic });
  }
  texto(s, "Dados públicos do INEP e do IBGE", { x: 8.7, y: 5.4, w: 4.0, h: 0.4, fontSize: 12, color: COR.cinza });
  s.addNotes("Larissa (0:20). Apresentar o grupo e o tema: um data warehouse do Censo Escolar, com foco em São Carlos e escopo configurável para qualquer município, estado ou para o país.");

  // ---------------------------------------------------------------- 2 problema
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura e problema" });
  s.addText("PARTE 1 · O PROBLEMA", { placeholder: "kicker" });
  s.addText("Os dados existem, mas estão espalhados", { placeholder: "title" });
  falante(s, "Larissa");
  const stats = [
    { n: "52.453", t: "matrículas na educação básica em São Carlos (Censo 2024)", cor: COR.azul },
    { n: "57,3%", t: "das crianças de 0 a 3 anos atendidas em creche no município (2022)", cor: COR.verde },
    { n: "4", t: "bases públicas, em formatos e anos diferentes, para responder uma única pergunta", cor: COR.azulEscuro },
  ];
  stats.forEach((st, i) => {
    const y = 1.9 + i * 1.6;
    texto(s, st.n, { x: M, y, w: 2.9, h: 1.0, fontSize: 44, bold: true, color: st.cor, valign: "middle" });
    texto(s, st.t, { x: M + 3.0, y: y + 0.1, w: 3.9, h: 0.9, fontSize: 15, valign: "middle" });
  });
  card(s, 7.9, 1.9, 4.83, 4.6, COR.fundoCard);
  await circuloIcone(s, "MdPersonSearch", 8.25, 2.2, 0.8, COR.azul, COR.branco);
  texto(s, "Uma pergunta de gestão sem resposta direta hoje", { x: 9.2, y: 2.3, w: 3.3, h: 0.7, fontSize: 15, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, "“Quais escolas têm IDEB baixo, abandono alto e muitas disciplinas dadas por professores sem formação adequada?”", { x: 8.25, y: 3.3, w: 4.2, h: 1.6, fontSize: 16, italic: true, color: COR.texto });
  texto(s, "A resposta exige cruzar o Censo Escolar, os Indicadores Educacionais e o IDEB, escola por escola.", { x: 8.25, y: 5.1, w: 4.2, h: 1.1, fontSize: 13, color: COR.cinza });
  s.addNotes("Larissa (1:20). O Censo Escolar é o principal levantamento da educação básica, feito todo ano com todas as escolas. Os dados existem, mas estão espalhados em arquivos e formatos diferentes. Um gestor não consegue cruzar abandono, IDEB e formação docente de uma escola. Escala em São Carlos: 52.453 matrículas em 2024; cobertura de creche de 57,3% em 2022.");

  // ---------------------------------------------------------------- 3 decisões
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura e problema" });
  s.addText("PARTE 1 · MOTIVAÇÃO", { placeholder: "kicker" });
  s.addText("O modelo parte das decisões de gestão", { placeholder: "title" });
  falante(s, "Larissa");
  const decisoes = [
    { ic: "MdChildCare", t: "Planejar vagas e turmas", d: "onde a matrícula é baixa para a população na idade da etapa", q: "Q1 · Q6" },
    { ic: "MdHandshake", t: "Repartir responsabilidades", d: "que parcela de cada etapa cada rede atende", q: "Q4" },
    { ic: "MdGroups", t: "Professores e salas", d: "turmas, vínculos docentes e turmas por sala", q: "Q3 · Q7" },
    { ic: "MdTrendingDown", t: "Corrigir o fluxo escolar", d: "onde o abandono e a distorção idade-série se concentram", q: "Q2" },
    { ic: "MdFactCheck", t: "Priorizar escolas", d: "IDEB baixo, fluxo ruim e formação docente inadequada", q: "Q5" },
    { ic: "MdConstruction", t: "Investir em infraestrutura", d: "resultado conforme biblioteca, laboratório, internet", q: "Q8" },
  ];
  for (let i = 0; i < decisoes.length; i++) {
    const d = decisoes[i];
    const col = i % 3, lin = Math.floor(i / 3);
    const x = M + col * 4.12, y = 1.85 + lin * 2.45, w = 3.85, h = 2.2;
    card(s, x, y, w, h);
    await circuloIcone(s, d.ic, x + 0.3, y + 0.3, 0.75, COR.azul, COR.branco);
    texto(s, d.q, { x: x + w - 1.35, y: y + 0.4, w: 1.05, h: 0.4, fontSize: 12, bold: true, color: COR.verde, align: "right" });
    texto(s, d.t, { x: x + 0.3, y: y + 1.15, w: w - 0.6, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
    texto(s, d.d, { x: x + 0.3, y: y + 1.55, w: w - 0.6, h: 0.6, fontSize: 13, color: COR.cinza });
  }
  s.addNotes("Larissa (1:20). O modelo partiu das decisões, não dos dados: planejar vagas, repartir responsabilidades entre redes, dimensionar professores e salas, corrigir o fluxo escolar, priorizar escolas e orientar investimento em infraestrutura. Cada decisão vira uma consulta; as oito aparecem no fim.");

  // ---------------------------------------------------------------- 4 descoberta
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura e problema" });
  s.addText("PARTE 1 · DECISÃO DE PROJETO", { placeholder: "kicker" });
  s.addText("A descoberta que definiu o grão", { placeholder: "title" });
  falante(s, "Larissa");
  card(s, M, 1.9, 5.6, 2.3, COR.fundoCard);
  texto(s, "PLANO INICIAL", { x: M + 0.35, y: 2.1, w: 4, h: 0.35, fontSize: 12, bold: true, color: COR.cinza });
  texto(s, "aluno × turma × escola × ano", { x: M + 0.35, y: 2.5, w: 5.0, h: 0.6, fontSize: 22, bold: true, color: COR.cinza, strike: "sngStrike" });
  texto(s, "o grão mais detalhado, como no exemplo de vendas", { x: M + 0.35, y: 3.2, w: 5.0, h: 0.6, fontSize: 13, color: COR.cinza });
  s.addImage({ data: await icone("MdArrowForward", COR.azul), x: 6.35, y: 2.65, w: 0.7, h: 0.7, altText: "seta" });
  card(s, 7.2, 1.9, 5.53, 2.3, COR.verdeClaro);
  texto(s, "GRÃO ADOTADO", { x: 7.55, y: 2.1, w: 4, h: 0.35, fontSize: 12, bold: true, color: COR.verde });
  texto(s, "escola × etapa × ano", { x: 7.55, y: 2.5, w: 5.0, h: 0.6, fontSize: 24, bold: true, color: COR.azulEscuro });
  texto(s, "o mais detalhado que os dados públicos permitem, igual em toda a série 2015–2025", { x: 7.55, y: 3.2, w: 4.9, h: 0.8, fontSize: 13, color: COR.texto });
  await circuloIcone(s, "MdLock", M, 4.65, 0.75, COR.azulClaro, COR.azul);
  texto(s, "Sem aluno individual", { x: M + 0.95, y: 4.65, w: 4.6, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
  texto(s, "Por causa da LAI e da LGPD, o INEP publica o Censo por escola. Um estudo para o INEP mostrou que dados individuais permitem reidentificar alunos.", { x: M + 0.95, y: 5.1, w: 4.85, h: 1.4, fontSize: 13 });
  await circuloIcone(s, "MdCalendarMonth", 7.2, 4.65, 0.75, COR.azulClaro, COR.azul);
  texto(s, "Série só a partir de 2023", { x: 8.15, y: 4.65, w: 4.6, h: 0.4, fontSize: 16, bold: true, color: COR.azulEscuro });
  texto(s, "Os arquivos de 2015 a 2022 trazem matrícula só por etapa (40 colunas); a série aparece em 2023 (78 colunas). Com série, os anos não seriam comparáveis.", { x: 8.15, y: 5.1, w: 4.58, h: 1.4, fontSize: 13 });
  s.addNotes("Larissa (1:30). A ideia inicial era o grão de matrícula individual, o mais detalhado. Ao abrir os arquivos, vimos que o INEP publica o Censo por escola, por causa da LAI e da LGPD; um estudo para o INEP mostrou risco de reidentificação. Também vimos que a matrícula por série só existe a partir de 2023. Decisão: escola × etapa × ano em toda a série. Transição: a Laura mostra de onde vêm os dados e o que conferimos neles.");

  // ---------------------------------------------------------------- 5 fontes
  pres.addSection({ title: "Fontes e integração" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Fontes e integração" });
  s.addText("PARTE 2 · FONTES DE DADOS", { placeholder: "kicker" });
  s.addText("Quatro fontes públicas, duas plataformas", { placeholder: "title" });
  falante(s, "Laura");
  const fontes = [
    { f: "F1", ic: "MdSchool", n: "Microdados do Censo Escolar", o: "INEP", d: "matrícula, turmas, docentes e infraestrutura por escola", a: "2015–2025" },
    { f: "F2", ic: "MdInsights", n: "Indicadores Educacionais", o: "INEP", d: "rendimento, distorção idade-série e formação docente (AFD)", a: "2015–2025" },
    { f: "F3", ic: "MdStars", n: "IDEB por escola", o: "INEP", d: "notas, aprovação e Ideb, com o código real da escola", a: "edições 2015–2025" },
    { f: "F4", ic: "MdMap", n: "SIDRA e Localidades", o: "IBGE", d: "população por idade e município; nomes de municípios", a: "Censo 2022" },
  ];
  for (let i = 0; i < fontes.length; i++) {
    const f = fontes[i];
    const x = M + i * 3.07, y = 1.9, w = 2.85, h = 4.6;
    card(s, x, y, w, h);
    await circuloIcone(s, f.ic, x + 0.3, y + 0.3, 0.8, i < 3 ? COR.azul : COR.verde, COR.branco);
    texto(s, f.f, { x: x + w - 1.0, y: y + 0.45, w: 0.7, h: 0.5, fontSize: 22, bold: true, color: i < 3 ? COR.azul : COR.verde, align: "right" });
    texto(s, f.n, { x: x + 0.3, y: y + 1.3, w: w - 0.6, h: 0.8, fontSize: 16, bold: true, color: COR.azulEscuro });
    texto(s, f.o, { x: x + 0.3, y: y + 2.1, w: w - 0.6, h: 0.35, fontSize: 12, bold: true, color: COR.cinza });
    texto(s, f.d, { x: x + 0.3, y: y + 2.55, w: w - 0.6, h: 1.2, fontSize: 13 });
    texto(s, f.a, { x: x + 0.3, y: y + 3.85, w: w - 0.6, h: 0.4, fontSize: 13, bold: true, color: COR.verde });
  }
  s.addNotes("Laura (1:30). F1, microdados do Censo: matrícula, turmas, docentes e infraestrutura por escola, 2015 a 2025. F2, Indicadores: rendimento, distorção e formação docente (AFD). F3, IDEB por escola, com o código real da escola. F4, IBGE: população por idade e município e nomes de municípios. O enunciado pede duas fontes; usamos quatro, de duas plataformas, todas públicas e nacionais.");

  // ---------------------------------------------------------------- 6 conferido
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Fontes e integração" });
  s.addText("PARTE 2 · VERIFICAÇÃO", { placeholder: "kicker" });
  s.addText("O que conferimos abrindo os arquivos", { placeholder: "title" });
  falante(s, "Laura");
  const achados = [
    { n: "96 / 96", t: "taxas de aprovação do arquivo de rendimento “2021” iguais às do IDEB 2021", c: "o ano do arquivo é o ano letivo" },
    { n: "2005–2025", t: "edições do IDEB em um único arquivo por etapa, publicado em 2026", c: "resolveu as lacunas de 2017 e 2023" },
    { n: "29 / 29", t: "escolas de anos iniciais de São Carlos casam entre IDEB e Censo pelo código", c: "a única falha no médio é uma escola extinta" },
    { n: "40 → 78", t: "colunas de matrícula nos arquivos até 2022 e a partir de 2023", c: "a série só existe desde 2023" },
  ];
  achados.forEach((a, i) => {
    const col = i % 2, lin = Math.floor(i / 2);
    const x = M + col * 6.13, y = 1.9 + lin * 2.4, w = 5.9, h = 2.15;
    card(s, x, y, w, h);
    texto(s, a.n, { x: x + 0.35, y: y + 0.3, w: 2.6, h: 0.9, fontSize: 34, bold: true, color: COR.azul, valign: "middle" });
    texto(s, a.t, { x: x + 3.0, y: y + 0.3, w: w - 3.3, h: 1.0, fontSize: 13, valign: "middle" });
    texto(s, a.c, { x: x + 0.35, y: y + 1.45, w: w - 0.7, h: 0.45, fontSize: 14, bold: true, color: COR.verde });
  });
  s.addNotes("Laura (1:30). Não confiamos só na documentação: abrimos os arquivos. O rendimento '2021' é do ano letivo de 2021: as 96 taxas batem com o IDEB 2021. O IDEB 2025 traz todas as edições, o que resolveu as lacunas de 2017 e 2023. O código da escola casa entre fontes: 29 de 29; a única falha no médio foi uma escola extinta em 2022. E o dicionário promete série desde 2007, mas os arquivos de 2015 a 2022 têm só 40 colunas, por etapa.");

  // ---------------------------------------------------------------- 7 integração
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Fontes e integração" });
  s.addText("PARTE 2 · INTEGRAÇÃO", { placeholder: "kicker" });
  s.addText("Conflitos entre as fontes e como os resolvemos", { placeholder: "title" });
  falante(s, "Laura");
  const hdr = (t) => ({ text: t, options: { bold: true, color: COR.branco, fill: { color: COR.azul } } });
  const conflitos = [
    ["Nome", "código da escola é CO_ENTIDADE no Censo e ID_ESCOLA no IDEB", "padronizar para o código INEP de 8 dígitos"],
    ["Valores", "dependência em código (1 a 4) no Censo e em texto nos Indicadores", "de-para para um rótulo canônico; o Censo prevalece"],
    ["Estrutura", "fontes largas: uma coluna por etapa ou por edição", "despivotar para escola × etapa × ano"],
    ["Semântica", "“ano” é ano-censo, ano letivo, edição do IDEB ou Censo Demográfico", "tipo do ano guardado na dimensão tempo"],
    ["Layout", "nomes técnicos mudam entre anos; seis tabelas em 2025", "mapeamento por ano, pelos rótulos"],
  ];
  const linhas = [[hdr("Conflito"), hdr("Exemplo"), hdr("Regra adotada")]].concat(
    conflitos.map((c, i) => c.map((v, j) => ({ text: v, options: { bold: j === 0, color: j === 0 ? COR.azulEscuro : COR.texto, fill: { color: i % 2 ? COR.branco : COR.fundoCard } } })))
  );
  s.addTable(linhas, { x: M, y: 1.9, w: W - 2 * M, colW: [1.9, 5.6, 4.63], fontSize: 14, fontFace: "Arial", border: { type: "solid", pt: 0.5, color: COR.linha }, rowH: 0.78, valign: "middle", margin: [0.06, 0.12, 0.06, 0.12] });
  s.addNotes("Laura (1:30). Mesmo dado com nomes diferentes: CO_ENTIDADE e ID_ESCOLA. Mesmo dado com valores diferentes: dependência em código no Censo e em texto nos Indicadores. Estrutura diferente: fontes largas, despivotadas para escola, etapa e ano. Significado diferente: o 'ano' muda conforme a fonte, e guardamos o tipo na dimensão tempo. Para divergências, definimos antes qual fonte prevalece. Transição: com os dados integrados, a Luysa mostra o modelo.");

  // ---------------------------------------------------------------- 8 processos
  pres.addSection({ title: "Esquemas estrela" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Esquemas estrela" });
  s.addText("PARTE 3 · MODELAGEM", { placeholder: "kicker" });
  s.addText("Sete processos de negócio, sete tabelas de fatos", { placeholder: "title" });
  falante(s, "Luysa");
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
    const p = processos[i];
    const col = i % 4, lin = Math.floor(i / 4);
    const x = M + col * 3.07, y = 1.9 + lin * 2.45, w = 2.85, h = 2.2;
    card(s, x, y, w, h, i === 5 ? COR.verdeClaro : COR.fundoCard);
    await circuloIcone(s, p.ic, x + 0.25, y + 0.25, 0.65, i === 5 ? COR.verde : COR.azul, COR.branco);
    texto(s, p.n, { x: x + w - 0.75, y: y + 0.3, w: 0.5, h: 0.5, fontSize: 22, bold: true, color: i === 5 ? COR.verde : COR.azul, align: "right" });
    texto(s, p.t, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.55, fontSize: 14, bold: true, color: COR.azulEscuro, valign: "bottom" });
    texto(s, p.g, { x: x + 0.25, y: y + 1.55, w: w - 0.5, h: 0.3, fontSize: 12, color: COR.texto });
    texto(s, p.p, { x: x + 0.25, y: y + 1.85, w: w - 0.5, h: 0.3, fontSize: 12, italic: true, color: COR.cinza });
  }
  texto(s, "Quatro passos para cada estrela: processo de negócio, grão, dimensões e fatos.", { x: M + 3 * 3.07, y: 4.45, w: 2.85, h: 2.1, fontSize: 15, bold: true, color: COR.azul, valign: "middle" });
  s.addNotes("Luysa (1:00). Sete processos, cada um com uma tabela de fatos: matrícula, rendimento e distorção, turmas e docentes, desempenho, formação docente, população e infraestrutura. Juntos respondem quanto se atende, quanto se deveria atender, com que capacidade, eficiência e qualidade. Para cada um seguimos os quatro passos: processo, grão, dimensões e fatos.");

  // ---------------------------------------------------------------- 9 estrela matrícula
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Esquemas estrela" });
  s.addText("PARTE 3 · ESQUEMA ESTRELA", { placeholder: "kicker" });
  s.addText("Exemplo: a estrela da matrícula", { placeholder: "title" });
  falante(s, "Luysa");
  const dimBox = (x, y, nome, attrs) => {
    texto(s, nome, { x, y: y - 0.35, w: 2.6, h: 0.3, fontSize: 12, italic: true, color: COR.azul, align: "center" });
    s.addText(attrs.join("\n"), { x, y, w: 2.6, h: 0.32 * attrs.length + 0.2, fontSize: 11, color: COR.texto, align: "center", valign: "middle", fill: { color: COR.branco }, line: { color: COR.azulEscuro, width: 1 }, isTextBox: true, margin: 0.05, objectName: "dimensao " + nome });
  };
  // linhas antes das caixas, para ficarem atrás
  s.addShape("line", { x: 3.2, y: 2.75, w: 1.1, h: 1.0, line: { color: COR.azulEscuro, width: 1.25 } });
  s.addShape("line", { x: 3.2, y: 4.55, w: 1.1, h: 0.95, line: { color: COR.azulEscuro, width: 1.25 }, flipV: true });
  s.addShape("line", { x: 7.1, y: 4.1, w: 0.8, h: 0, line: { color: COR.azulEscuro, width: 1.25 } });
  dimBox(M, 2.0, "tempo", ["chaveTempo (PK)", "ano", "tipoAno", "fase"]);
  dimBox(M, 4.75, "etapa", ["chaveEtapa (PK)", "etapaDetalhada", "nivel", "faixaEtariaReferencia"]);
  dimBox(7.9, 2.2, "escola", ["chaveEscola (PK)", "coEntidade", "nomeEscola", "zona", "dependencia", "esfera", "codMunicipio", "municipio", "uf · regiao · pais"]);
  texto(s, "matricula", { x: 4.3, y: 3.0, w: 2.8, h: 0.3, fontSize: 12, italic: true, color: COR.azul, align: "center" });
  s.addText([
    { text: "chaveTempo (PK, FK)", options: { breakLine: true } },
    { text: "chaveEscola (PK, FK)", options: { breakLine: true } },
    { text: "chaveEtapa (PK, FK)", options: { breakLine: true } },
    { text: "qtMatriculas", options: { bold: true, color: COR.azul } },
  ], { x: 4.3, y: 3.35, w: 2.8, h: 1.5, fontSize: 12, color: COR.texto, align: "center", valign: "middle", fill: { color: COR.verdeClaro }, line: { color: COR.verde, width: 1.25 }, isTextBox: true, margin: 0.05, objectName: "fato matricula" });
  card(s, 10.85, 2.0, 1.88, 4.6, COR.fundoCard);
  texto(s, [
    { text: "Grão", options: { bold: true, color: COR.azulEscuro, breakLine: true } },
    { text: "escola, etapa e ano-censo", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Medida", options: { bold: true, color: COR.azulEscuro, breakLine: true } },
    { text: "semiaditiva: soma entre escolas e etapas, não entre anos" },
  ], { x: 11.05, y: 2.2, w: 1.5, h: 4.2, fontSize: 13 });
  s.addNotes("Luysa (1:15). A notação: dimensões em branco com a chave artificial; tabela de fatos em verde, com as chaves estrangeiras que juntas formam a chave primária, e a medida em azul. Grão: uma linha por escola, etapa e ano-censo. As outras seis estrelas seguem a mesma notação e estão no relatório.");

  // ---------------------------------------------------------------- 10 dimensões
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Esquemas estrela" });
  s.addText("PARTE 3 · DIMENSÕES", { placeholder: "kicker" });
  s.addText("Sete dimensões e suas hierarquias", { placeholder: "title" });
  falante(s, "Luysa");
  const cadeias = [
    { d: "escola", n: ["escola", "município", "UF", "região", "país"] },
    { d: "escola", n: ["escola", "dependência", "esfera"] },
    { d: "etapa", n: ["etapa", "nível", "Educação Básica"] },
    { d: "tempo", n: ["ano", "fase"] },
    { d: "faixaEtaria", n: ["idade", "faixa escolar"] },
    { d: "localizacao", n: ["município", "UF", "região", "país"] },
  ];
  cadeias.forEach((c, i) => {
    const y = 1.95 + i * 0.68;
    texto(s, c.d, { x: M, y, w: 1.6, h: 0.5, fontSize: 13, bold: true, color: COR.azulEscuro, valign: "middle" });
    let x = M + 1.7;
    c.n.forEach((n, j) => {
      const w = Math.max(0.85, n.length * 0.1 + 0.35);
      s.addText(n, { shape: "roundRect", rectRadius: 0.1, x, y, w, h: 0.5, fill: { color: j === 0 ? COR.azul : COR.azulClaro }, color: j === 0 ? COR.branco : COR.azulEscuro, fontSize: 12, bold: j === 0, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "nivel " + n });
      x += w;
      if (j < c.n.length - 1) { texto(s, "≺", { x: x, y, w: 0.3, h: 0.5, fontSize: 16, color: COR.cinza, align: "center", valign: "middle" }); x += 0.3; }
    });
  });
  card(s, 9.0, 1.95, 3.73, 4.4, COR.fundoCard);
  texto(s, "Recursos de modelagem", { x: 9.3, y: 2.15, w: 3.3, h: 0.4, fontSize: 15, bold: true, color: COR.azulEscuro });
  texto(s, [
    { text: "Chave artificial em todas as dimensões", options: { bullet: true, breakLine: true } },
    { text: "Bugiganga: infraestrutura reúne 10 indicadores booleanos", options: { bullet: true, breakLine: true } },
    { text: "Escola muda lentamente: nova linha a cada mudança cadastral", options: { bullet: true, breakLine: true } },
    { text: "grupoAdequacao: 5 grupos do AFD", options: { bullet: true } },
  ], { x: 9.3, y: 2.7, w: 3.25, h: 3.4, fontSize: 13, paraSpaceAfter: 8 });
  texto(s, "a ≺ b: a é mais detalhado que b", { x: M, y: 6.2, w: 6, h: 0.35, fontSize: 12, italic: true, color: COR.cinza });
  s.addNotes("Luysa (1:00). Sete dimensões; tempo, escola e etapa são compartilhadas por quase todas as estrelas. Hierarquias: escola, município, UF, região e país; escola, dependência e esfera; etapa e nível; ano e fase; idade e faixa escolar. Recursos: chave artificial, a bugiganga de infraestrutura e a escola como dimensão que muda lentamente.");

  // ---------------------------------------------------------------- 11 fatos
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Esquemas estrela" });
  s.addText("PARTE 3 · FATOS", { placeholder: "kicker" });
  s.addText("Nenhuma medida soma em todas as dimensões", { placeholder: "title" });
  falante(s, "Luysa");
  card(s, M, 1.9, 5.95, 4.65, COR.fundoCard);
  await circuloIcone(s, "MdAddCircleOutline", M + 0.3, 2.15, 0.7, COR.azul, COR.branco);
  texto(s, "Semiaditivas", { x: M + 1.15, y: 2.2, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, "SOMA entre escolas e municípios; não entre anos (são retratos)", { x: M + 0.3, y: 3.05, w: 5.35, h: 0.7, fontSize: 14, color: COR.texto });
  texto(s, [
    { text: "qtMatriculas, qtTurmas", options: { bullet: true, breakLine: true } },
    { text: "qtDocentes: também não soma entre etapas; conta vínculos professor-escola", options: { bullet: true, breakLine: true } },
    { text: "qtPessoas (população de 2022)", options: { bullet: true, breakLine: true } },
    { text: "salas e equipamentos", options: { bullet: true } },
  ], { x: M + 0.3, y: 3.85, w: 5.35, h: 2.5, fontSize: 14, paraSpaceAfter: 6 });
  card(s, 6.78, 1.9, 5.95, 4.65, COR.amareloClaro);
  await circuloIcone(s, "MdFunctions", 7.08, 2.15, 0.7, COR.azulEscuro, COR.amarelo);
  texto(s, "Não aditivas", { x: 7.93, y: 2.2, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, "MÉDIA PONDERADA, nunca soma", { x: 7.08, y: 3.05, w: 5.35, h: 0.7, fontSize: 14, color: COR.texto });
  texto(s, [
    { text: "taxas de rendimento e distorção, notas e Ideb: peso = matrículas", options: { bullet: true, breakLine: true } },
    { text: "pcDocencias (AFD): peso = turmas", options: { bullet: true, breakLine: true } },
    { text: "o Ideb de cada escola é oficial; a média entre escolas é só aproximação do Ideb da rede", options: { bullet: true } },
  ], { x: 7.08, y: 3.85, w: 5.35, h: 2.5, fontSize: 14, paraSpaceAfter: 6 });
  s.addNotes("Luysa (1:15). Nenhuma medida é aditiva em todas as dimensões: as contagens são retratos no tempo. Semiaditivas: matrícula, turmas, docentes, população e infraestrutura somam entre escolas, mas não entre anos; docentes também não somam entre etapas. Não aditivas: taxas, notas, Ideb e percentual de docências usam média ponderada pela matrícula ou pelas turmas. O Ideb agregado aproxima, mas não substitui, o oficial. Transição: o Pedro mostra como as estrelas se ligam e o que dá para perguntar.");

  // ---------------------------------------------------------------- 12 constelação
  pres.addSection({ title: "Constelação e consultas" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Constelação e consultas" });
  s.addText("PARTE 4 · CONSTELAÇÃO", { placeholder: "kicker" });
  s.addText("Sete estrelas ligadas por dimensões conformadas", { placeholder: "title" });
  falante(s, "Pedro");
  const dims = ["tempo", "escola", "etapa", "infraestrutura", "grupoAdequacao", "faixaEtaria", "localizacao"];
  const fatos = ["matricula", "rendimento Distorcao", "turmas Docentes", "desempenho Escolar", "formacao Docente", "populacao", "infraestrutura Escola"];
  const usa = { 0: [0, 1, 2, 3, 4, 5, 6], 1: [0, 1, 2, 3, 4, 6], 2: [0, 1, 2, 3, 4], 3: [1, 3, 6], 4: [4], 5: [5], 6: [5] };
  const dx = (i) => M + 0.1 + i * 1.75, bw = 1.6, yd = 1.95, yf = 5.35, bh = 0.62;
  // linhas primeiro, para ficarem atrás das caixas
  for (const [di, fs] of Object.entries(usa)) {
    for (const fi of fs) {
      const x1 = dx(+di) + bw / 2, x2 = dx(fi) + bw / 2, y1 = yd + bh, y2 = yf;
      const cor = +di === 0 ? "B8C7E0" : +di === 1 ? "8FA9D9" : +di === 2 ? "6F8FCC" : COR.cinza;
      s.addShape("line", { x: Math.min(x1, x2), y: y1, w: Math.max(Math.abs(x2 - x1), 0.01), h: y2 - y1, flipH: x2 < x1, line: { color: cor, width: 1 } });
    }
  }
  dims.forEach((d, i) => s.addText(d, { x: dx(i), y: yd, w: bw, h: bh, fontSize: 11, bold: true, color: COR.azulEscuro, align: "center", valign: "middle", fill: { color: COR.branco }, line: { color: COR.azulEscuro, width: 1 }, isTextBox: true, margin: 0.03, objectName: "dim " + d }));
  fatos.forEach((f, i) => s.addText(f.replace(" ", "\n"), { x: dx(i), y: yf, w: bw, h: bh + 0.15, fontSize: 11, bold: true, color: COR.azulEscuro, align: "center", valign: "middle", fill: { color: COR.verdeClaro }, line: { color: COR.verde, width: 1 }, isTextBox: true, margin: 0.03, objectName: "fato " + f }));
  texto(s, "dimensões", { x: M + 0.1, y: 1.6, w: 3, h: 0.3, fontSize: 11, italic: true, color: COR.cinza });
  texto(s, "tabelas de fatos", { x: M + 0.1, y: 6.2, w: 3, h: 0.3, fontSize: 11, italic: true, color: COR.cinza });
  s.addNotes("Pedro (1:15). As sete estrelas compartilham dimensões conformadas: tempo em todas, escola em seis, etapa em cinco, infraestrutura em três. A população está no município: a dimensão localização repete os níveis de escola a partir do município, com os mesmos valores. Isso permite o drill-across: comparar medidas de estrelas diferentes pela dimensão em comum, juntando pelos atributos (ano, código da escola, código do município, etapa).");

  // ---------------------------------------------------------------- 13 consultas
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Constelação e consultas" });
  s.addText("PARTE 4 · CONSULTAS", { placeholder: "kicker" });
  s.addText("Oito consultas cobrindo as cinco operações", { placeholder: "title" });
  falante(s, "Pedro");
  const ops = { "roll-up / drill-down": COR.azul, "slice and dice": COR.verde, "pivot": "B07D00", "drill-across": COR.azulEscuro };
  const consultas = [
    ["Q1", "roll-up / drill-down", "matrículas por etapa, do país até a escola"],
    ["Q2", "roll-up / drill-down", "distorção e abandono por rede, comparados à UF e ao país"],
    ["Q3", "slice and dice", "turmas e vínculos docentes por rede e etapa no município"],
    ["Q4", "pivot", "parcela de cada etapa atendida por cada rede, ao longo dos anos"],
    ["Q5", "drill-across", "escolas com IDEB baixo, fluxo ruim e formação docente inadequada"],
    ["Q6", "drill-across", "taxa de escolarização bruta: matrícula ÷ população"],
    ["Q7", "drill-across", "turmas e alunos por sala; alunos por equipamento multimídia"],
    ["Q8", "slice and dice", "IDEB e abandono conforme a infraestrutura da escola"],
  ];
  consultas.forEach((c, i) => {
    const col = i % 2, lin = Math.floor(i / 2);
    const x = M + col * 6.13, y = 1.9 + lin * 1.18, w = 5.9, h = 1.0;
    card(s, x, y, w, h);
    s.addText(c[0], { shape: "roundRect", rectRadius: 0.1, x: x + 0.2, y: y + 0.2, w: 0.75, h: 0.6, fill: { color: ops[c[1]] }, color: COR.branco, fontSize: 16, bold: true, align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "tag " + c[0] });
    texto(s, c[1], { x: x + 1.15, y: y + 0.12, w: w - 1.35, h: 0.32, fontSize: 12, bold: true, color: ops[c[1]] });
    texto(s, c[2], { x: x + 1.15, y: y + 0.45, w: w - 1.35, h: 0.45, fontSize: 13 });
  });
  s.addNotes("Pedro (1:00). Duas consultas de roll-up e drill-down (Q1 e Q2), duas de slice and dice (Q3 e Q8), uma de pivot (Q4) e três de drill-across (Q5, Q6 e Q7). O enunciado pede ao menos cinco, cobrindo essas operações; cada consulta corresponde a uma decisão do slide 3.");

  // ---------------------------------------------------------------- 14 exemplos
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Constelação e consultas" });
  s.addText("PARTE 4 · RESULTADOS DE TESTE EM SÃO CARLOS", { placeholder: "kicker" });
  s.addText("Exemplos: abandono e cobertura de vagas", { placeholder: "title" });
  falante(s, "Pedro");
  const eixo = { catAxisLabelColor: COR.texto, valAxisLabelColor: COR.cinza, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 12, valGridLine: { color: "E6E6E6", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, showValue: true, dataLabelColor: COR.texto };
  s.addChart(pres.charts.BAR, [{ name: "Abandono (%)", labels: ["Estadual", "Municipal", "Privada"], values: [0.87, 0.21, 0.0] }], Object.assign({
    x: M, y: 1.85, w: 5.6, h: 4.0, barDir: "col", chartColors: [COR.azul], showTitle: true, title: "Q2 · Abandono nos anos finais, 2023 (%)", titleColor: COR.azulEscuro, titleFontSize: 14, dataLabelFormatCode: "0.00", valAxisMinVal: 0, valAxisMaxVal: 1, dataLabelPosition: "outEnd",
  }, eixo));
  s.addChart(pres.charts.BAR, [{ name: "Taxa bruta (%)", labels: ["Creche", "Pré-escola", "Anos iniciais", "Anos finais", "Médio"], values: [57.3, 90.9, 105.0, 106.0, 105.7] }], Object.assign({
    x: 6.6, y: 1.85, w: 6.13, h: 4.0, barDir: "col", chartColors: [COR.verde], showTitle: true, title: "Q6 · Escolarização bruta por etapa, 2022 (%)", titleColor: COR.azulEscuro, titleFontSize: 14, dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 120, dataLabelPosition: "outEnd",
  }, eixo));
  texto(s, "Acima de 100% não é sobra de vaga: entram alunos com atraso e de outros municípios. A creche é a etapa com cobertura incompleta, e é meta do Plano Nacional de Educação.", { x: M, y: 6.0, w: W - 2 * M, h: 0.7, fontSize: 14, color: COR.azulEscuro });
  s.addNotes("Pedro (1:15). Q2, anos finais em São Carlos, 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e zero na privada. Q6, escolarização bruta em 2022: creche 57,3%, pré-escola 90,9%, demais etapas acima de 100%. Acima de 100% não é sobra de vaga; a creche é a etapa com cobertura incompleta e é meta do PNE.");

  // ---------------------------------------------------------------- 15 limites
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Constelação e consultas" });
  s.addText("PARTE 4 · FECHAMENTO", { placeholder: "kicker" });
  s.addText("Limites conhecidos e próximos passos", { placeholder: "title" });
  falante(s, "Pedro");
  card(s, M, 1.9, 5.95, 4.65, COR.fundoCard);
  await circuloIcone(s, "MdWarningAmber", M + 0.3, 2.15, 0.7, COR.amarelo, COR.azulEscuro);
  texto(s, "Limites", { x: M + 1.15, y: 2.2, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, [
    { text: "sem dado individual: não há trajetória de aluno", options: { bullet: true, breakLine: true } },
    { text: "população de um único ano (Censo 2022)", options: { bullet: true, breakLine: true } },
    { text: "Ideb de rede ou município calculado no DW é aproximado", options: { bullet: true, breakLine: true } },
    { text: "docentes somados entre escolas contam vínculos, não pessoas", options: { bullet: true } },
  ], { x: M + 0.3, y: 3.05, w: 5.35, h: 3.3, fontSize: 15, paraSpaceAfter: 8 });
  card(s, 6.78, 1.9, 5.95, 4.65, COR.verdeClaro);
  await circuloIcone(s, "MdRocketLaunch", 7.08, 2.15, 0.7, COR.verde, COR.branco);
  texto(s, "Entrega 2", { x: 7.93, y: 2.2, w: 4.5, h: 0.55, fontSize: 20, bold: true, color: COR.azulEscuro, valign: "middle" });
  texto(s, [
    { text: "pipeline em camadas Bronze, Silver e Gold, com Spark", options: { bullet: true, breakLine: true } },
    { text: "dimensões e fatos no grão definido, com verificação das chaves", options: { bullet: true, breakLine: true } },
    { text: "as oito consultas em DuckDB, com o território como parâmetro", options: { bullet: true, breakLine: true } },
    { text: "conferência dos totais com o INEP", options: { bullet: true } },
  ], { x: 7.08, y: 3.05, w: 5.35, h: 3.3, fontSize: 15, paraSpaceAfter: 8 });
  s.addNotes("Pedro (0:45). Limites: sem dado individual não há trajetória de aluno; a população é de um único ano; o Ideb de rede calculado no DW é aproximado; docentes somados entre escolas contam vínculos. Próximos passos, na Entrega 2: o pipeline em camadas Bronze, Silver e Gold com Spark, e as consultas em DuckDB.");

  // ---------------------------------------------------------------- 16 perguntas
  s = pres.addSlide({ masterName: "CAPA", sectionTitle: "Constelação e consultas" });
  s.addText("OBRIGADO", { placeholder: "kicker" });
  s.addText("Perguntas e discussão", { placeholder: "title" });
  s.addText([
    { text: "7 estrelas · 7 dimensões · 8 consultas · 4 fontes públicas", options: { bold: true, color: COR.azul, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Relatório e documentação no repositório do projeto", options: { color: COR.cinza } },
  ], { placeholder: "body" });
  for (const t of tiles) {
    s.addShape("roundRect", { x: t.x, y: t.y, w: 1.9, h: 1.9, rectRadius: 0.2, fill: { color: t.cor }, line: { color: t.cor }, objectName: "tile" });
    s.addImage({ data: await icone(t.ic, t.ci), x: t.x + 0.5, y: t.y + 0.5, w: 0.9, h: 0.9, altText: t.ic });
  }
  s.addNotes("Pedro (0:15). Agradecer e abrir para a banca. Perguntas prováveis e respostas curtas estão no roteiro.md.");

  const saida = path.join(__dirname, "apresentacao.pptx");
  await pres.writeFile({ fileName: saida });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(saida, THEME);
  }
  console.log("gerado:", saida);
}

main().catch((e) => { console.error(e); process.exit(1); });
