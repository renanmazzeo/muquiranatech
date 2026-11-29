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
  playstation: "PlayStation Store", ml: "Mercado Livre",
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

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (req.method !== "POST" || url.pathname !== "/tg") return new Response("MuquiranaTech", { status: 200 });
    if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) return new Response("", { status: 403 });
    const u = await req.json();
    ctx.waitUntil(tratar(env, u).catch((e) => console.log("erro", e && e.stack)));
    return new Response("ok");
  },
};
