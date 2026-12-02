// Robô "Me avise quando baixar" do MuquiranaTech (Cloudflare Worker + banco D1).
//
// O site abre https://t.me/MuquiranaTechBot?start=a_<loja>_<código>_<preço em centavos>. O Telegram manda a mensagem
// "/start a_..." para este Worker (webhook), que guarda o alerta no D1 e responde na hora. Quem confere os preços e
// manda o aviso "Baixou!" é o robô da coleta no GitHub (collector/alertas.py), a cada coleta.
// Comandos: /alertas (lista, com botão de parar em cada um), /parar (apaga tudo), /start (ajuda).
// Guardamos só o ID do Telegram da pessoa e os produtos vigiados (LGPD: /parar apaga tudo).

const SITE = "https://muquiranatech.com.br/";
const LIMITE = 20; // alertas por pessoa

const LOJAS = {
  kabum: "KaBuM!", amazon: "Amazon", samsung: "Samsung", lenovo: "Lenovo", motorola: "Motorola", kalunga: "Kalunga",
  pcyes: "PCYes", concordia: "Concórdia", xiaomi: "Xiaomi", steam: "Steam", xbox: "Xbox Store",
  playstation: "PlayStation Store", ml: "Mercado Livre", gog: "GOG", nintendo: "Nintendo eShop", aliexpress: "AliExpress",
};

const reais = (v) => "R$ " + v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

async function tg(env, metodo, dados) {
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/${metodo}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(dados),
  });
  return r.json();
}

const enviar = (env, chat, texto, extra = {}) =>
  tg(env, "sendMessage", { chat_id: chat, text: texto, parse_mode: "HTML", link_preview_options: { is_disabled: true }, ...extra });

// "a_playstation_UP0002-PPSA01649_00-CODMW4STANDARD01_29741" -> {loja, codigo, preco}
function lerPedido(p) {
  const m = /^a_([a-z]+)_([A-Za-z0-9_-]+)_(\d+)$/.exec(p || "");
  if (!m || !LOJAS[m[1]]) return null;
  return { loja: m[1], codigo: m[2], preco: Number(m[3]) / 100 };
}

// nome do produto: a publicação do site gera /api/n/<2 primeiros hex do md5 do id>.json com {id: nome}
// (collector/paginas.py); sem ele, segue sem nome
async function nomeDo(produto) {
  try {
    const md5 = await crypto.subtle.digest("MD5", new TextEncoder().encode(produto));
    const k = [...new Uint8Array(md5)].slice(0, 1).map((b) => b.toString(16).padStart(2, "0")).join("");
    const r = await fetch(`${SITE}api/n/${k}.json`, { cf: { cacheTtl: 3600 } });
    if (r.ok) return (await r.json())[produto] || null;
  } catch (e) { /* sem nome */ }
  return null;
}

async function criarAlerta(env, chat, pedido) {
  const produto = `${pedido.loja}:${pedido.codigo}`;
  const { n } = await env.DB.prepare("select count(*) n from alertas where chat_id = ?").bind(chat).first();
  const existe = await env.DB.prepare("select 1 from alertas where chat_id = ? and produto = ?").bind(chat, produto).first();
  if (!existe && n >= LIMITE) {
    return enviar(env, chat, `⚠️ Você já vigia ${LIMITE} produtos, o máximo por pessoa. Use /alertas para tirar algum e tente de novo.`);
  }
  const nome = await nomeDo(produto);
  await env.DB.prepare(
    "insert into alertas (chat_id, produto, nome, preco, criado) values (?, ?, ?, ?, datetime('now')) " +
    "on conflict (chat_id, produto) do update set preco = excluded.preco, nome = coalesce(excluded.nome, alertas.nome)"
  ).bind(chat, produto, nome, pedido.preco).run();
  const link = `${SITE}?p=${encodeURIComponent(produto)}`;
  return enviar(env, chat,
    `✅ <b>Pronto!</b> Vou te avisar quando ${nome ? `o <b>${esc(nome)}</b>` : "este produto"} ` +
    `(${esc(LOJAS[pedido.loja])}) baixar de <b>${reais(pedido.preco)}</b>.\n\n` +
    `Eu confiro o preço algumas vezes por dia. Use /alertas para ver o que você vigia.`,
    { reply_markup: { inline_keyboard: [[{ text: "📊 Ver o histórico de preço", url: link }],
                                        [{ text: "🏷️ Ofertas todo dia no canal", url: "https://t.me/muquiranatech" }]] } });
}

async function listar(env, chat) {
  const { results } = await env.DB.prepare("select produto, nome, preco from alertas where chat_id = ? order by criado").bind(chat).all();
  if (!results.length) {
    return enviar(env, chat, "Você não vigia nenhum produto. No site, abra um produto e toque em <b>🔔 Me avise quando baixar</b>.",
      { reply_markup: { inline_keyboard: [[{ text: "Abrir o MuquiranaTech", url: SITE }]] } });
  }
  const linhas = results.map((a, i) => `${i + 1}. ${esc(a.nome || a.produto)}: avisar abaixo de <b>${reais(a.preco)}</b>`);
  const botoes = results.map((a, i) => [{ text: `❌ Parar ${i + 1}`, callback_data: ("del:" + a.produto).slice(0, 64) }]);
  return enviar(env, chat, `🔔 <b>Seus alertas</b> (${results.length}/${LIMITE})\n\n${linhas.join("\n")}`,
    { reply_markup: { inline_keyboard: botoes } });
}

async function tratar(env, u) {
  if (u.callback_query) {
    const q = u.callback_query, chat = q.message.chat.id;
    if ((q.data || "").startsWith("del:")) {
      await env.DB.prepare("delete from alertas where chat_id = ? and produto = ?").bind(chat, q.data.slice(4)).run();
      await tg(env, "answerCallbackQuery", { callback_query_id: q.id, text: "Alerta removido" });
      return listar(env, chat);
    }
    return tg(env, "answerCallbackQuery", { callback_query_id: q.id });
  }
  const m = u.message;
  if (!m || !m.chat || m.chat.type !== "private" || !m.text) return;
  const chat = m.chat.id, [cmd, arg] = m.text.trim().split(/\s+/, 2);
  if (cmd === "/start" && arg) {
    const pedido = lerPedido(arg);
    if (pedido) return criarAlerta(env, chat, pedido);
  }
  if (cmd === "/alertas") return listar(env, chat);
  if (cmd === "/cliques" && env.DONO && String(chat) === String(env.DONO)) return relatorio(env, chat);
  if (cmd === "/parar") {
    await env.DB.prepare("delete from alertas where chat_id = ?").bind(chat).run();
    return enviar(env, chat, "🗑️ Pronto: apaguei todos os seus alertas e não vou mais te mandar avisos.");
  }
  return enviar(env, chat,
    "👋 Oi! Eu sou o robô do <b>MuquiranaTech</b>.\n\n" +
    "🔔 Para eu te avisar quando um produto baixar de preço, abra o produto no site e toque em " +
    "<b>Me avise quando baixar</b>.\n\n/alertas: ver o que você vigia\n/parar: apagar tudo",
    { reply_markup: { inline_keyboard: [[{ text: "Abrir o MuquiranaTech", url: SITE }],
                                        [{ text: "🏷️ Ofertas todo dia no canal", url: "https://t.me/muquiranatech" }]] } });
}

// ---------- contador de cliques (sem dados pessoais) ----------
const ORIGENS = new Set(["site", "telegram", "alerta", "instagram", "google", "compartilhado"]);
const hojeBR = () => new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);

async function contar(env, produto, origem) {
  const m = /^([a-z]+):([A-Za-z0-9_.-]{1,80})$/.exec(produto || "");
  if (!m || !LOJAS[m[1]]) return false;
  const o = ORIGENS.has(origem) ? origem : "site";
  await env.DB.prepare("insert into cliques (dia, produto, loja, origem, n) values (?, ?, ?, ?, 1) " +
    "on conflict (dia, produto, origem) do update set n = n + 1").bind(hojeBR(), produto, m[1], o).run();
  return true;
}

// /cliques (só o dono): resumo dos últimos 7 dias
async function relatorio(env, chat) {
  const desde = new Date(Date.now() - 3 * 3600e3 - 6 * 864e5).toISOString().slice(0, 10);
  const q = (sql) => env.DB.prepare(sql).bind(desde).all().then((r) => r.results);
  const [tot, lojas, origens, prods, dias] = await Promise.all([
    q("select sum(n) n from cliques where dia >= ?"),
    q("select loja, sum(n) n from cliques where dia >= ? group by loja order by n desc"),
    q("select origem, sum(n) n from cliques where dia >= ? group by origem order by n desc"),
    q("select produto, sum(n) n from cliques where dia >= ? group by produto order by n desc limit 10"),
    q("select dia, sum(n) n from cliques where dia >= ? group by dia order by dia"),
  ]);
  const desde30 = new Date(Date.now() - 3 * 3600e3 - 29 * 864e5).toISOString().slice(0, 10);
  const vendas = (await env.DB.prepare("select loja, moeda, status, count(*) n, sum(valor) v, sum(comissao) c from vendas " +
    "where dia >= ? group by loja, moeda, status order by loja").bind(desde30).all()).results;
  const nomes = await Promise.all(prods.map((p) => nomeDo(p.produto)));
  const L = (arr, f) => arr.map(f).join("\n") || "—";
  return enviar(env, chat,
    `📊 <b>Cliques nas lojas (últimos 7 dias)</b>: <b>${tot[0].n || 0}</b>

` +
    `<b>Por dia</b>
${L(dias, (d) => `${d.dia.slice(8)}/${d.dia.slice(5, 7)}: ${d.n}`)}

` +
    `<b>Por loja</b>
${L(lojas, (l) => `${esc(LOJAS[l.loja] || l.loja)}: ${l.n}`)}

` +
    `<b>De onde veio</b>
${L(origens, (o) => `${o.origem}: ${o.n}`)}

` +
    `<b>Produtos mais clicados</b>
${L(prods, (p, i) => `${i + 1}. ${esc((nomes[i] || p.produto).slice(0, 60))}: ${p.n}`)}` +
    `

💰 <b>Vendas pelos seus links (30 dias)</b>
` +
    (vendas.length ? vendas.map((v) => `${esc(LOJAS[v.loja] || v.loja)} · ${v.status}: ${v.n} pedido(s), comissão ` +
      `${v.moeda === "USD" ? "US$" : "R$"} ${Number(v.c || 0).toFixed(2)}`).join("\n") : "nenhuma ainda") +
    `
<i>Amazon e Lomadee: veja nos painéis deles.</i>`);
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "content-type" } });
    if (req.method === "POST" && url.pathname === "/clique") {  // clique no site (sendBeacon) ou no /ir das páginas
      let d = {};
      try { d = JSON.parse(await req.text()); } catch (e) { /* vazio */ }
      ctx.waitUntil(contar(env, d.p, d.o).catch((e) => console.log("clique", e && e.message)));
      return new Response("", { status: 204, headers: { "Access-Control-Allow-Origin": "*" } });
    }
    if (req.method !== "POST" || url.pathname !== "/tg") return new Response("MuquiranaTech", { status: 200 });
    if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) return new Response("", { status: 403 });
    const u = await req.json();
    ctx.waitUntil(tratar(env, u).catch((e) => console.log("erro", e && e.stack)));
    return new Response("ok");
  },
};
