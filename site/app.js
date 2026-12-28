"use strict";

/* All numbers come from data/*.json, written by tools/build_site.py. */

const T = {
  en: {
    skip: "Skip to content",
    brand: "Verified COBOL migration",
    question: "Can AI modernise an old program without changing its results, and how would you prove it?",
    result_first: "On its first attempt, a large language model translated a COBOL loan calculator into Python that gives the same results on {final} of {total} test loans, to the cent.",
    result_rounds: "After {rounds} rounds, a large language model's Python translation of a COBOL loan calculator gives the same results on {final} of {total} test loans.",
    result_partial: "A large language model's Python translation of a COBOL loan calculator gives the same results on {final} of {total} test loans. The remaining differences are explained below.",
    score_label: "loans identical to the COBOL output",
    lines_label: "output lines compared, all identical",
    lines_label_partial: "output lines identical",
    stress_label: "extra random loans, also identical",
    stress_label_partial: "extra random loans identical",
    cat_title: "First attempt against final version",
    cat_lead_same: "No correction round was needed: the first attempt is the final version, unedited.",
    cat_lead_rounds: "{rounds} rounds in total. Each correction round showed the model at most 10 differences, from visible loans only.",
    col_category: "Category", col_loans: "Loans", col_first: "First attempt",
    col_final: "Final version", col_maxdiff: "Largest gap",
    total: "Total", hidden: "Hidden loans, never shown to the model", visible: "Visible loans",
    cents: "{n} ¢",
    traps_title: "The traps we tested",
    traps_title_some: "What went wrong",
    traps_lead_none: "The first attempt had no errors. These are the traps the test loans were built to catch, and how the translation handled each one.",
    traps_lead_some: "Each card shows one kind of difference found in the first attempt.",
    traps_note: "One trap from the plan cannot occur: with four decimals in the input, the smallest non-zero rate (0.0001%) never truncates to zero.",
    cobol_code: "COBOL, line {line}", python_code: "Python, line {line}",
    example: "Where it shows",
    tested: "Tested",
    rate_truncated_t: "The monthly rate is cut, not rounded",
    rate_truncated_d: "The yearly rate is divided by 1200 and stored with 8 decimals. COBOL drops the extra digits instead of rounding them.",
    rate_truncated_e: "Loan {loan} at {rate}%: the exact monthly rate is {exact}, stored as {stored}. Rounding would give {rounded}.",
    factor_truncated_t: "The compound factor is cut at every step",
    factor_truncated_d: "The factor (1 + rate) to the power of the term is built month by month, and each step is cut to 9 decimals. The payment drifts from the textbook formula.",
    factor_truncated_e: "Loan {loan}: the exact formula gives {exact}, which rounds to {exact_rounded}. COBOL, and the Python, give {cobol}: {diff_cents} ¢ apart.",
    half_away_t: "Half a cent rounds up",
    half_away_d: "COBOL's ROUNDED goes half away from zero. Python's Decimal type rounds half to even by default.",
    half_away_e: "Loan {loan}: the monthly insurance is exactly {exact}. COBOL gives {cobol}; Decimal's default rounding would give {half_even}, {diff_cents} ¢ off every month for {months} months.",
    last_instalment_t: "The last instalment closes the loan",
    last_instalment_d: "In the last month the program repays whatever balance is left, so that principal differs from the regular one.",
    last_instalment_e: "Loan {loan}: payment {payment}. Last month: interest {last_interest}, principal {last_principal}, {abs_diff} ¢ away from payment minus interest.",
    due_day_t: "The due day follows the start day",
    due_day_d: "Each due date keeps the original day of the month, cut to the last day of shorter months, and goes back afterwards.",
    due_day_e: "Loan {loan} starts on {start}. Due dates: {d1}, {d2}, {d3}.",
    zero_rate_t: "A zero rate takes its own branch",
    zero_rate_d: "With no interest, the payment is the amount divided by the months, again rounded half away from zero.",
    zero_rate_e: "Loan {loan}: exactly {exact} a month. COBOL gives {cobol}; rounding half to even would give {half_even}.",
    diff_t: "Difference on loan {loan}",
    try_title: "Try a loan",
    try_lead: "Pick one of the {total} test loans to see the schedule from each program, side by side. Any difference is highlighted. Results are precomputed.",
    pick: "Loan",
    rejected_desc: "Rejected record",
    status: "Status {code}: {text}",
    record: "Input record",
    identical: "Identical: {n} of {n} lines match.",
    different: "{d} of {n} lines differ.",
    cobol_side: "COBOL (reference)", python_side: "Python (translation)",
    h_payment: "Payment", h_insurance: "Insurance / month", h_interest: "Total interest",
    h_paid: "Total paid",
    d_n: "#", d_date: "Due", d_interest: "Interest", d_principal: "Principal",
    d_insurance: "Insurance", d_balance: "Balance",
    how_title: "How it works",
    how1_t: "One blind attempt.",
    how1: "The large language model {model} received the COBOL source and a five-line instruction, with no tools and no other context. Its answer was saved unedited.",
    how2_t: "Run both on the same loans.",
    how2: "{total} test loans, built from a fixed seed, go through the original COBOL program and the Python translation inside the same container.",
    how3_t: "Compare every line.",
    how3: "A comparator checks each output line, byte for byte. Any gap is reported in cents, per category, and separately for loans the model could never be shown.",
    repo: "See the code and the raw results",
    rates: "Refreshed every month: the latest euro-area rate for house purchase loans is {rate}% ({month}). At that rate, €{amount} over {term} months costs {payment} a month. Both programs agree on {ok} of {n} typical loans.",
    rates_source: "Source: European Central Bank",
    limits_title: "Limits",
    lim1: "One small program ({cobol} lines of COBOL), written for this project. It is not taken from a real bank.",
    lim2: "One model and one run. Another run could give a different translation.",
    lim3: "Passing these tests shows equal results on these inputs, not on every possible input.",
    lim4: "This does not prove that AI can migrate a full banking system, with its files, databases, screens and decades of changes.",
    foot: "Fictional data only. Every number on this page is read from generated result files.",
    status_text: {
      "00": "accepted", "10": "a numeric field contains something other than digits",
      "20": "amount below 100 or above 5,000,000", "25": "rate above 20% or insurance above 5%",
      "30": "term outside 1 to 360 months", "40": "deferral not shorter than the term",
      "50": "invalid date, or year outside 1950 to 2099",
    },
  },
  fr: {
    skip: "Aller au contenu",
    brand: "Migration COBOL vérifiée",
    question: "Une IA peut-elle moderniser un vieux programme sans changer ses résultats, et comment le prouver ?",
    result_first: "Dès son premier essai, un grand modèle de langage a traduit un calculateur de prêts COBOL en Python qui donne les mêmes résultats sur {final} des {total} prêts de test, au centime près.",
    result_rounds: "Après {rounds} tours, la traduction Python d'un calculateur de prêts COBOL par un grand modèle de langage donne les mêmes résultats sur {final} des {total} prêts de test.",
    result_partial: "La traduction Python d'un calculateur de prêts COBOL par un grand modèle de langage donne les mêmes résultats sur {final} des {total} prêts de test. Les écarts restants sont expliqués plus bas.",
    score_label: "prêts identiques à la sortie COBOL",
    lines_label: "lignes de sortie comparées, toutes identiques",
    lines_label_partial: "lignes de sortie identiques",
    stress_label: "prêts aléatoires en plus, identiques aussi",
    stress_label_partial: "prêts aléatoires en plus identiques",
    cat_title: "Premier essai et version finale",
    cat_lead_same: "Aucun tour de correction n'a été nécessaire : le premier essai est la version finale, sans retouche.",
    cat_lead_rounds: "{rounds} tours au total. Chaque tour de correction montrait au modèle au plus 10 écarts, pris uniquement parmi les prêts visibles.",
    col_category: "Catégorie", col_loans: "Prêts", col_first: "Premier essai",
    col_final: "Version finale", col_maxdiff: "Plus grand écart",
    total: "Total", hidden: "Prêts cachés, jamais montrés au modèle", visible: "Prêts visibles",
    cents: "{n} ct",
    traps_title: "Les pièges testés",
    traps_title_some: "Ce qui n'a pas marché",
    traps_lead_none: "Le premier essai ne contenait aucune erreur. Voici les pièges que les prêts de test devaient détecter, et comment la traduction a traité chacun d'eux.",
    traps_lead_some: "Chaque carte montre un type d'écart trouvé dans le premier essai.",
    traps_note: "Un piège prévu ne peut pas se produire : avec quatre décimales en entrée, le plus petit taux non nul (0,0001 %) n'est jamais tronqué à zéro.",
    cobol_code: "COBOL, ligne {line}", python_code: "Python, ligne {line}",
    example: "Où ça se voit",
    tested: "Testé",
    rate_truncated_t: "Le taux mensuel est tronqué, pas arrondi",
    rate_truncated_d: "Le taux annuel est divisé par 1200 et stocké avec 8 décimales. COBOL supprime les chiffres en trop au lieu d'arrondir.",
    rate_truncated_e: "Prêt {loan} à {rate} % : le taux mensuel exact est {exact}, stocké comme {stored}. Un arrondi donnerait {rounded}.",
    factor_truncated_t: "Le facteur composé est tronqué à chaque étape",
    factor_truncated_d: "Le facteur (1 + taux) puissance la durée est calculé mois par mois, et chaque étape est tronquée à 9 décimales. La mensualité s'écarte de la formule théorique.",
    factor_truncated_e: "Prêt {loan} : la formule exacte donne {exact}, arrondi à {exact_rounded}. COBOL, et le Python, donnent {cobol} : {diff_cents} ct d'écart.",
    half_away_t: "Un demi-centime s'arrondit vers le haut",
    half_away_d: "ROUNDED en COBOL arrondit la moitié en s'éloignant de zéro. Le type Decimal de Python arrondit par défaut la moitié au pair.",
    half_away_e: "Prêt {loan} : l'assurance mensuelle vaut exactement {exact}. COBOL donne {cobol} ; l'arrondi par défaut de Decimal donnerait {half_even}, soit {diff_cents} ct d'écart chaque mois pendant {months} mois.",
    last_instalment_t: "La dernière échéance solde le prêt",
    last_instalment_d: "Le dernier mois, le programme rembourse tout le capital restant, donc ce capital diffère de celui des autres mois.",
    last_instalment_e: "Prêt {loan} : mensualité {payment}. Dernier mois : intérêts {last_interest}, capital {last_principal}, soit {abs_diff} ct d'écart avec mensualité moins intérêts.",
    due_day_t: "Le jour d'échéance suit le jour de départ",
    due_day_d: "Chaque échéance garde le jour du mois d'origine, ramené au dernier jour des mois plus courts, puis y revient.",
    due_day_e: "Le prêt {loan} commence le {start}. Échéances : {d1}, {d2}, {d3}.",
    zero_rate_t: "Un taux nul passe par sa propre branche",
    zero_rate_d: "Sans intérêts, la mensualité est le montant divisé par le nombre de mois, là aussi arrondi en s'éloignant de zéro.",
    zero_rate_e: "Prêt {loan} : exactement {exact} par mois. COBOL donne {cobol} ; un arrondi au pair donnerait {half_even}.",
    diff_t: "Écart sur le prêt {loan}",
    try_title: "Essayer un prêt",
    try_lead: "Choisissez l'un des {total} prêts de test pour voir l'échéancier de chaque programme, côte à côte. Tout écart est surligné. Les résultats sont précalculés.",
    pick: "Prêt",
    rejected_desc: "Enregistrement refusé",
    status: "Statut {code} : {text}",
    record: "Enregistrement d'entrée",
    identical: "Identique : {n} lignes sur {n} correspondent.",
    different: "{d} lignes sur {n} diffèrent.",
    cobol_side: "COBOL (référence)", python_side: "Python (traduction)",
    h_payment: "Mensualité", h_insurance: "Assurance / mois", h_interest: "Total des intérêts",
    h_paid: "Total payé",
    d_n: "N°", d_date: "Échéance", d_interest: "Intérêts", d_principal: "Capital",
    d_insurance: "Assurance", d_balance: "Restant dû",
    how_title: "Comment ça marche",
    how1_t: "Un seul essai, à l'aveugle.",
    how1: "Le grand modèle de langage {model} a reçu le source COBOL et une consigne de cinq lignes, sans outils ni autre contexte. Sa réponse a été conservée sans retouche.",
    how2_t: "Les deux programmes, sur les mêmes prêts.",
    how2: "{total} prêts de test, générés à partir d'une graine fixe, passent dans le programme COBOL d'origine et dans la traduction Python, dans le même conteneur.",
    how3_t: "Comparer chaque ligne.",
    how3: "Un comparateur vérifie chaque ligne de sortie, octet par octet. Tout écart est mesuré en centimes, par catégorie, et à part pour les prêts que le modèle ne pouvait jamais voir.",
    repo: "Voir le code et les résultats bruts",
    rates: "Mis à jour chaque mois : le dernier taux de la zone euro pour les prêts immobiliers est de {rate} % ({month}). À ce taux, {amount} € sur {term} mois coûtent {payment} par mois. Les deux programmes concordent sur {ok} des {n} prêts types.",
    rates_source: "Source : Banque centrale européenne",
    limits_title: "Limites",
    lim1: "Un seul petit programme ({cobol} lignes de COBOL), écrit pour ce projet. Il ne vient pas d'une vraie banque.",
    lim2: "Un seul modèle et un seul essai. Un autre essai pourrait donner une autre traduction.",
    lim3: "Réussir ces tests montre des résultats égaux sur ces entrées, pas sur toutes les entrées possibles.",
    lim4: "Cela ne prouve pas qu'une IA peut migrer tout un système bancaire, avec ses fichiers, ses bases de données, ses écrans et des décennies de modifications.",
    foot: "Données fictives uniquement. Chaque nombre de cette page est lu dans des fichiers de résultats générés.",
    status_text: {
      "00": "accepté", "10": "un champ numérique contient autre chose que des chiffres",
      "20": "montant inférieur à 100 ou supérieur à 5 000 000", "25": "taux supérieur à 20 % ou assurance supérieure à 5 %",
      "30": "durée hors de 1 à 360 mois", "40": "différé pas plus court que la durée",
      "50": "date invalide, ou année hors de 1950 à 2099",
    },
  },
};

const state = { lang: "en", summary: null, loans: [], loanCache: new Map(), current: null };

function store(key, value) {
  try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); }
  catch (e) { return null; }
  return null;
}

function t(key, vars = {}) {
  const s = (T[state.lang][key] ?? T.en[key] ?? key);
  return s.replace(/\{(\w+)\}/g, (_, k) => (k in vars ? vars[k] : `{${k}}`));
}

const locale = () => (state.lang === "fr" ? "fr-FR" : "en-GB");
const fmtInt = (n) => new Intl.NumberFormat(locale()).format(n);
const fmtMoney = (cents) => new Intl.NumberFormat(locale(), { style: "currency", currency: "EUR" })
  .format(Number(cents) / 100);
const fmtEuro = (text) => new Intl.NumberFormat(locale(), { style: "currency", currency: "EUR", maximumFractionDigits: 10 })
  .format(Number(text));
const fmtDec = (text) => (state.lang === "fr" ? String(text).replace(".", ",") : String(text));
function fmtDate(yyyymmdd) {
  const y = +yyyymmdd.slice(0, 4), m = +yyyymmdd.slice(4, 6), d = +yyyymmdd.slice(6, 8);
  return new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(Date.UTC(y, m - 1, d)));
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v; else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  for (const c of children) if (c != null) node.append(c);
  return node;
}

const catLabel = (key) => {
  const c = state.summary.categories.find((x) => x.key === key);
  return c ? c.label[state.lang] : key;
};

function renderStatic() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    const key = node.dataset.i18n;
    node.textContent = t(key, { cobol: fmtInt(state.summary.cobol_lines),
                                total: fmtInt(state.summary.final.total.loans),
                                model: state.summary.model });
  });
  document.querySelectorAll(".lang button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
  document.getElementById("repo-link").href = state.summary.repo_url;
}

function renderHero() {
  const s = state.summary, f = s.final.total;
  const vars = { final: fmtInt(f.loans_matching), total: fmtInt(f.loans), rounds: fmtInt(s.rounds) };
  const all = f.loans_matching === f.loans;
  const key = all ? (s.rounds === 1 ? "result_first" : "result_rounds") : "result_partial";
  document.getElementById("result-sentence").textContent = t(key, vars);
  document.getElementById("score-final").textContent = `${fmtInt(f.loans_matching)} / ${fmtInt(f.loans)}`;
  document.getElementById("score-lines").textContent = fmtInt(all ? f.lines : f.lines_matching);
  document.querySelector('[data-i18n="lines_label"]').textContent =
    t(f.lines_matching === f.lines ? "lines_label" : "lines_label_partial");
  const st = s.stress.total;
  document.getElementById("score-stress").textContent =
    st.loans_matching === st.loans ? fmtInt(st.loans) : `${fmtInt(st.loans_matching)} / ${fmtInt(st.loans)}`;
  document.querySelector('[data-i18n="stress_label"]').textContent =
    t(st.loans_matching === st.loans ? "stress_label" : "stress_label_partial");
}

function scoreCell(score) {
  const all = score.loans_matching === score.loans;
  return el("td", { class: `num ${all ? "ok" : "ko"}`, text: `${fmtInt(score.loans_matching)} / ${fmtInt(score.loans)}` });
}

function renderCategories() {
  const s = state.summary;
  document.getElementById("cat-lead").textContent =
    s.final_is_first_attempt ? t("cat_lead_same") : t("cat_lead_rounds", { rounds: fmtInt(s.rounds) });
  const body = document.getElementById("cat-body");
  body.replaceChildren();
  const row = (label, first, final, strong) => {
    const tr = el("tr", {}, el(strong ? "th" : "td", strong ? { scope: "row" } : {}, label),
      el("td", { class: "num", text: fmtInt(final.loans) }), scoreCell(first), scoreCell(final),
      el("td", { class: "num", text: t("cents", { n: fmtInt(final.max_diff_cents) }) }));
    body.append(tr);
  };
  for (const c of s.categories) row(catLabel(c.key), s.first.by_category[c.key], s.final.by_category[c.key]);
  row(t("visible"), s.first.by_split.visible, s.final.by_split.visible);
  row(t("hidden"), s.first.by_split.hidden, s.final.by_split.hidden);
  row(t("total"), s.first.total, s.final.total, true);
}

function codeBlock(label, ex) {
  return [el("div", { class: "code-label", text: t(label, { line: ex.line }) }),
          el("pre", {}, el("code", { text: ex.code }))];
}

function trapExample(trap) {
  const v = trap.values, loan = trap.loan;
  const m = (x) => fmtEuro(x);
  switch (trap.key) {
    case "rate_truncated":
      return t("rate_truncated_e", { loan, rate: fmtDec(v.rate), exact: fmtDec(v.exact), stored: fmtDec(v.stored), rounded: fmtDec(v.rounded) });
    case "factor_truncated":
      return t("factor_truncated_e", { loan, exact: m(v.exact), exact_rounded: m(v.exact_rounded), cobol: m(v.cobol), diff_cents: fmtInt(v.diff_cents) });
    case "half_away":
      return t("half_away_e", { loan, exact: m(v.exact), cobol: m(v.cobol), half_even: m(v.half_even), diff_cents: fmtInt(v.diff_cents), months: fmtInt(v.months) });
    case "last_instalment":
      return t("last_instalment_e", { loan, payment: m(v.payment), last_interest: m(v.last_interest), last_principal: m(v.last_principal), abs_diff: fmtInt(Math.abs(v.diff_cents)) });
    case "due_day":
      return t("due_day_e", { loan, start: fmtDate(v.start), d1: fmtDate(v.dates[0]), d2: fmtDate(v.dates[1]), d3: fmtDate(v.dates[2]) });
    case "zero_rate":
      return t("zero_rate_e", { loan, exact: m(v.exact), cobol: m(v.cobol), half_even: m(v.half_even) });
    default: return "";
  }
}

function renderTraps() {
  const s = state.summary;
  const box = document.getElementById("traps");
  box.replaceChildren();
  const firstClean = s.first.total.loans_matching === s.first.total.loans;
  document.getElementById("traps-title").textContent = firstClean ? t("traps_title") : t("traps_title_some");
  document.getElementById("traps-lead").textContent = firstClean ? t("traps_lead_none") : t("traps_lead_some");
  if (!firstClean) {
    for (const d of s.first_differences.slice(0, 12)) {
      const cents = d.fields.filter((f) => "diff_cents" in f).map((f) => `${f.name}: ${t("cents", { n: fmtInt(f.diff_cents) })}`);
      box.append(el("article", { class: "card" },
        el("h3", { text: t("diff_t", { loan: d.loan ?? "?" }) }),
        el("div", { class: "code-label", text: "COBOL" }), el("pre", {}, el("code", { text: d.expected ?? "(none)" })),
        el("div", { class: "code-label", text: "Python" }), el("pre", {}, el("code", { text: d.actual ?? "(none)" })),
        el("p", { class: "example", text: cents.join(", ") || d.kind })));
    }
  }
  for (const trap of s.traps) {
    const card = el("article", { class: "card" },
      el("span", { class: "tag", text: t("tested") }),
      el("h3", { text: t(`${trap.key}_t`) }),
      el("p", { text: t(`${trap.key}_d`) }),
      ...trap.cobol.flatMap((ex) => codeBlock("cobol_code", ex)),
      ...trap.python.flatMap((ex) => codeBlock("python_code", ex)));
    const example = el("p", { class: "example" }, el("b", { text: `${t("example")}: ` }), trapExample(trap));
    const link = el("a", { href: "#try-title", text: trap.loan });
    link.addEventListener("click", () => selectLoan(trap.loan));
    card.append(example, el("p", {}, link));
    box.append(card);
  }
  if (firstClean) box.append(el("p", { class: "lead", text: t("traps_note") }));
}

function loanLabel(l) {
  const d = l.description[state.lang];
  return `${l.id} · ${d ?? `${t("rejected_desc")} (${l.status})`}`;
}

function renderPicker() {
  const select = document.getElementById("loan-select");
  const keep = state.current;
  select.replaceChildren();
  for (const c of state.summary.categories) {
    const group = el("optgroup", { label: catLabel(c.key) });
    for (const l of state.loans.filter((x) => x.category === c.key)) {
      group.append(el("option", { value: l.id, text: loanLabel(l) }));
    }
    select.append(group);
  }
  if (keep) select.value = keep;
}

async function loadLoan(id) {
  if (!state.loanCache.has(id)) {
    const res = await fetch(`data/loan/${id}.json`);
    state.loanCache.set(id, await res.json());
  }
  return state.loanCache.get(id);
}

const D_COLS = [["d_n", 7, 10], ["d_date", 10, 18], ["d_interest", 18, 29], ["d_principal", 29, 40],
                ["d_insurance", 40, 49], ["d_balance", 49, 60]];

function cellText(col, raw) {
  if (col === "d_n") return String(Number(raw));
  if (col === "d_date") return fmtDate(raw);
  return /^\d+$/.test(raw) ? fmtMoney(raw) : raw;
}

function scheduleTable(title, lines, other) {
  const head = el("tr", {}, ...D_COLS.map(([k]) => el("th", { scope: "col", class: k === "d_date" || k === "d_n" ? "" : "num", text: t(k) })));
  const body = el("tbody");
  lines.forEach((line, i) => {
    if (!line.startsWith("D")) return;
    const twin = other[i] ?? "";
    body.append(el("tr", {}, ...D_COLS.map(([k, a, b]) => {
      const raw = line.slice(a, b);
      const differs = twin.slice(a, b) !== raw || twin.length !== line.length;
      return el("td", { class: `${k === "d_date" || k === "d_n" ? "" : "num"}${differs ? " diff" : ""}`, text: cellText(k, raw) });
    })));
  });
  return el("div", {}, el("h3", { text: title }),
    el("div", { class: "table-scroll", tabindex: "0", role: "region", "aria-label": title },
      el("table", {}, el("thead", {}, head), body)));
}

function headSummary(line) {
  if (!line) return "(none)";
  return [`${t("h_payment")}: ${fmtMoney(line.slice(9, 20))}`, `${t("h_insurance")}: ${fmtMoney(line.slice(20, 29))}`,
          `${t("h_interest")}: ${fmtMoney(line.slice(29, 40))}`, `${t("h_paid")}: ${fmtMoney(line.slice(51, 63))}`].join(" · ");
}

async function renderLoan() {
  const id = state.current;
  const view = document.getElementById("loan-view");
  const meta = state.loans.find((l) => l.id === id);
  const data = await loadLoan(id);
  if (state.current !== id) return;
  const n = Math.max(data.cobol.length, data.python.length);
  let diffs = 0;
  for (let i = 0; i < n; i++) if (data.cobol[i] !== data.python[i]) diffs++;
  const st = meta.status;
  const head = el("div", { class: "loan-head" },
    el("p", { class: "verdict " + (diffs ? "ko" : "ok"),
      text: diffs ? t("different", { d: fmtInt(diffs), n: fmtInt(n) }) : t("identical", { n: fmtInt(n) }) }),
    el("p", { text: `${catLabel(meta.category)} · ${meta.description[state.lang] ?? t("rejected_desc")}` }),
    el("p", { text: t("status", { code: st, text: T[state.lang].status_text[st] }) }),
    el("p", { class: "record", text: `${t("record")}: ${data.record}` }));
  if (st === "00") {
    head.append(el("p", { text: `COBOL · ${headSummary(data.cobol[0])}` }),
                el("p", { text: `Python · ${headSummary(data.python[0])}` }));
  } else {
    head.append(el("pre", {}, el("code", { text: `COBOL:  ${data.cobol[0] ?? "(none)"}\nPython: ${data.python[0] ?? "(none)"}` })));
  }
  view.replaceChildren(head);
  if (st === "00") {
    view.append(el("div", { class: "side" },
      scheduleTable(t("cobol_side"), data.cobol, data.python),
      scheduleTable(t("python_side"), data.python, data.cobol)));
  }
}

function selectLoan(id) {
  state.current = id;
  document.getElementById("loan-select").value = id;
  renderLoan();
}

function renderRates() {
  const box = document.getElementById("rates");
  box.replaceChildren();
  const r = state.summary.rates;
  if (!r) return;
  const ex = r.examples.find((e) => e.amount === 200000 && e.term === 240 && e.defer === 0) || r.examples[0];
  const [y, mo] = r.month.split("-").map(Number);
  const month = new Intl.DateTimeFormat(locale(), { month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(Date.UTC(y, mo - 1, 1)));
  box.append(el("div", { class: "rates" },
    el("p", { text: t("rates", { rate: fmtDec(r.rate), month, amount: fmtInt(ex.amount),
      term: fmtInt(ex.term), payment: fmtMoney(ex.payment_cents), ok: fmtInt(r.agree), n: fmtInt(r.loans) }) }),
    el("p", {}, el("a", { href: r.url, text: t("rates_source") }))));
}

function renderAll() {
  renderStatic(); renderHero(); renderCategories(); renderTraps(); renderPicker(); renderRates();
  if (state.current) renderLoan();
}

async function init() {
  const saved = store("lang");
  state.lang = saved === "fr" || saved === "en" ? saved
    : (navigator.language || "en").toLowerCase().startsWith("fr") ? "fr" : "en";
  const [summary, loans] = await Promise.all([
    fetch("data/summary.json").then((r) => r.json()),
    fetch("data/loans.json").then((r) => r.json()),
  ]);
  state.summary = summary;
  state.loans = loans;
  const params = new URLSearchParams(location.search);
  const due = summary.traps.find((x) => x.key === "due_day");
  state.current = params.get("loan") || (due ? due.loan : loans[0].id);
  renderAll();
  document.getElementById("loan-select").addEventListener("change", (e) => selectLoan(e.target.value));
  document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
    state.lang = b.dataset.lang; store("lang", state.lang); renderAll();
  }));
}

init();
