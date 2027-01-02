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


// ---------- Publicar no Instagram pelo botão do Telegram (20/12, "semiautomático") ----------
// O robô dos Reels (GitHub) manda o vídeo ao dono e, respondendo a ele, a legenda do Instagram com o botão
// "📸 Publicar no Instagram" (callback "ig"). Ao tocar, este Worker cria o Reel pela API oficial (Instagram Login):
// o Instagram baixa o vídeo de /v/<file_id> (este Worker repassa o arquivo do Telegram, com assinatura) e o cron de
// 1 em 1 minuto publica quando ficar pronto e avisa o dono. O token (60 dias) é renovado sozinho toda semana.
const IG = "https://graph.instagram.com/v22.0";
// 02/01/2027: o painel da Meta passou a gerar a chave do "login unificado" (começa com EAA), que só funciona no
// endereço do Facebook; a chave do login do Instagram (IGAA) continua no graph.instagram.com. Serve qualquer uma.
const IG_FB = "https://graph.facebook.com/v22.0";
const igBase = (tok) => (tok.startsWith("EAA") ? IG_FB : IG);

async function assinar(env, txt) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(env.TELEGRAM_BOT_TOKEN + "|ig|" + txt));
  return [...new Uint8Array(h)].slice(0, 16).map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function igToken(env) {
  // o token do secret vale até ser trocado; depois de renovado, o novo fica no D1 (ligado ao secret de origem)
  const origem = (await assinar(env, env.IG_TOKEN || "")).slice(0, 12);
  const r = await env.DB.prepare("select v from ig_config where k = ?").bind("token:" + origem).first();
  return (r && r.v) || env.IG_TOKEN;
}

async function igApi(env, caminho, params = {}, metodo = "POST") {
  const tok = await igToken(env), base = igBase(tok);
  const q = new URLSearchParams({ ...params, access_token: tok });
  const r = await fetch(metodo === "GET" ? `${base}/${caminho}?${q}` : `${base}/${caminho}`,
    metodo === "GET" ? {} : { method: "POST", body: q });
  const j = await r.json();
  if (j.error) {
    if (j.error.code === 190) await avisarChave(env);
    throw new Error(j.error.message || JSON.stringify(j.error));
  }
  return j;
}

// chave recusada pelo Instagram (vencida ou trocada): avisa o dono no máximo 1 vez por dia
async function avisarChave(env) {
  const dia = new Date().toISOString().slice(0, 10);
  if (await env.DB.prepare("select v from ig_config where k = ?").bind("aviso190:" + dia).first()) return;
  await env.DB.prepare("insert or replace into ig_config (k, v) values (?, ?)").bind("aviso190:" + dia, "1").run();
  await enviar(env, env.DONO, "⚠️ O Instagram recusou a chave do robô (venceu ou foi trocada). Gere outra no painel da Meta e salve no IG_TOKEN do GitHub.");
}

async function publicarInstagram(env, q) {
  const chat = q.message.chat.id;
  if (!env.DONO || String(chat) !== String(env.DONO)) return tg(env, "answerCallbackQuery", { callback_query_id: q.id });
  if (!env.IG_TOKEN || !env.IG_USER_ID) {
    return tg(env, "answerCallbackQuery", { callback_query_id: q.id, show_alert: true,
      text: "Falta ligar o Instagram: os secrets IG_TOKEN e IG_USER_ID ainda não estão no GitHub." });
  }
  const video = q.message.reply_to_message && q.message.reply_to_message.video;
  if (!video) return tg(env, "answerCallbackQuery", { callback_query_id: q.id, show_alert: true, text: "Não achei o vídeo desta legenda." });
  if (video.file_size && video.file_size > 20e6) {
    return tg(env, "answerCallbackQuery", { callback_query_id: q.id, show_alert: true, text: "Vídeo maior que 20 MB: poste à mão." });
  }
  const ja = await env.DB.prepare("select status from ig_fila where chat_id = ? and msg_id = ?").bind(chat, q.message.message_id).first();
  if (ja && ja.status !== "erro") return tg(env, "answerCallbackQuery", { callback_query_id: q.id, text: "Esse Reel já foi enviado." });
  const legenda = (q.message.text || "").replace(/^📸 INSTAGRAM\s*/, "").trim().slice(0, 2200);
  const base = new URL(env.SELF_URL || "https://muquirana-alertas.workers.dev");
  const videoUrl = `${base.origin}/v/${encodeURIComponent(video.file_id)}?k=${await assinar(env, video.file_id)}`;
  await tg(env, "answerCallbackQuery", { callback_query_id: q.id, text: "Enviando ao Instagram…" });
  try {
    const c = await igApi(env, `${env.IG_USER_ID}/media`, { media_type: "REELS", video_url: videoUrl, caption: legenda, share_to_feed: "true" });
    await env.DB.prepare("insert or replace into ig_fila (container, chat_id, msg_id, criado, status) values (?, ?, ?, ?, 'enviando')")
      .bind(c.id, chat, q.message.message_id, new Date().toISOString()).run();
    await tg(env, "editMessageReplyMarkup", { chat_id: chat, message_id: q.message.message_id,
      reply_markup: { inline_keyboard: [[{ text: "⏳ Enviando ao Instagram… (1 a 3 min)", callback_data: "nada" }]] } });
  } catch (e) {
    await enviar(env, chat, "❌ O Instagram recusou o envio: " + esc(e.message), { reply_parameters: { message_id: q.message.message_id } });
  }
}

async function verificarFila(env) {
  if (!env.IG_TOKEN || !env.IG_USER_ID) return;
  const { results } = await env.DB.prepare("select * from ig_fila where status = 'enviando' order by criado").all();
  for (const f of results) {
    // msg_id > 0: veio do botão (troca o botão); 0: publicação automática (avisa o dono); -1: story automático (só avisa erro)
    const botao = (texto, extra) => f.msg_id > 0
      ? tg(env, "editMessageReplyMarkup", { chat_id: f.chat_id, message_id: f.msg_id,
        reply_markup: { inline_keyboard: [[{ text: texto, ...extra }]] } })
      : (f.msg_id === 0 || texto.startsWith("🔁"))
        ? enviar(env, f.chat_id, texto.startsWith("🔁") ? "❌ Uma publicação automática no Instagram deu erro (o Instagram não terminou de processar)."
          : `✅ Publicado sozinho no Instagram: ${extra.url}`, { link_preview_options: { is_disabled: true } })
        : null;
    try {
      const st = await igApi(env, f.container, { fields: "status_code" }, "GET");
      if (st.status_code === "FINISHED") {
        const pub = await igApi(env, `${env.IG_USER_ID}/media_publish`, { creation_id: f.container });
        let link = "https://www.instagram.com/muquiranatech/";
        try { link = (await igApi(env, pub.id, { fields: "permalink" }, "GET")).permalink || link; } catch (e) { /* sem link */ }
        await env.DB.prepare("update ig_fila set status = 'publicado' where container = ?").bind(f.container).run();
        await botao("✅ Publicado: ver no Instagram", { url: link });
      } else if (st.status_code === "ERROR" || st.status_code === "EXPIRED" || Date.now() - Date.parse(f.criado) > 30 * 60e3) {
        await env.DB.prepare("update ig_fila set status = 'erro' where container = ?").bind(f.container).run();
        await botao("🔁 Deu erro: tocar para tentar de novo", { callback_data: "ig" });
      }
    } catch (e) {
      console.log("fila ig", e.message);
    }
  }
}

async function renovarToken(env) {
  if (!env.IG_TOKEN) return;
  const origem = (await assinar(env, env.IG_TOKEN)).slice(0, 12);
  const ult = await env.DB.prepare("select v from ig_config where k = ?").bind("renovado:" + origem).first();
  if (ult && Date.now() - Date.parse(ult.v) < 7 * 864e5) return;
  const atual = await igToken(env);
  let r;
  if (atual.startsWith("EAA")) {  // login unificado: a troca precisa da chave secreta do app (secret IG_APP_SECRET)
    // a chave atual é de "usuário do sistema" (não vence, 02/01/2027); se um dia for recusada, avisarChave() avisa
    if (!env.IG_APP_SECRET) return;
    r = await fetch(`${IG_FB}/oauth/access_token?grant_type=fb_exchange_token&client_id=${env.IG_APP_ID || "899515023255074"}`
      + `&client_secret=${encodeURIComponent(env.IG_APP_SECRET)}&fb_exchange_token=${encodeURIComponent(atual)}`);
  } else {
    r = await fetch(`https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=${encodeURIComponent(atual)}`);
  }
  const j = await r.json();
  if (!j.access_token) return console.log("token ig não renovado", JSON.stringify(j).slice(0, 200));
  await env.DB.batch([
    env.DB.prepare("insert or replace into ig_config (k, v) values (?, ?)").bind("token:" + origem, j.access_token),
    env.DB.prepare("insert or replace into ig_config (k, v) values (?, ?)").bind("renovado:" + origem, new Date().toISOString()),
  ]);
}

// o Instagram baixa o vídeo daqui: repassa o arquivo que está no Telegram (só com a assinatura certa)
async function repassarVideo(env, fileId, k) {
  if (!fileId || k !== await assinar(env, fileId)) return new Response("", { status: 403 });
  const f = await tg(env, "getFile", { file_id: fileId });
  if (!f.ok) return new Response("", { status: 404 });
  const r = await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${f.result.file_path}`);
  const ext = (f.result.file_path.split(".").pop() || "").toLowerCase();  // foto do Telegram = jpg (o Instagram só aceita JPEG)
  const tipo = { jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png" }[ext] || "video/mp4";
  return new Response(r.body, { status: r.status, headers: { "content-type": tipo } });
}

// Publicação automática (02/01/2027): os robôs do GitHub mandam ao dono os Reels, Stories e o carrossel e, em seguida,
// chamam POST /ig/auto {tipo: REELS|STORIES|CARROSSEL, arquivos: [file_id do Telegram], legenda} com a chave
// x-chave = assinar("auto"). Aqui só se cria o contêiner; o cron de 1 em 1 minuto publica quando ficar pronto.
async function publicarAuto(env, req) {
  if (req.headers.get("x-chave") !== await assinar(env, "auto")) return new Response("", { status: 403 });
  if (!env.IG_TOKEN || !env.IG_USER_ID) return Response.json({ ok: false, erro: "sem IG_TOKEN/IG_USER_ID" });
  const d = await req.json();
  const base = new URL(env.SELF_URL || "https://muquirana-alertas.workers.dev").origin;
  const url = async (id) => `${base}/v/${encodeURIComponent(id)}?k=${await assinar(env, id)}`;
  const fila = (c, msg, i = 0) => env.DB.prepare("insert or replace into ig_fila (container, chat_id, msg_id, criado, status) values (?, ?, ?, ?, 'enviando')")
    .bind(c, env.DONO, msg, new Date(Date.now() + i).toISOString()).run();
  const legenda = String(d.legenda || "").slice(0, 2200), feitos = [];
  try {
    if (d.tipo === "REELS") {
      const c = await igApi(env, `${env.IG_USER_ID}/media`, { media_type: "REELS", video_url: await url(d.arquivos[0]), caption: legenda, share_to_feed: "true" });
      await fila(c.id, 0); feitos.push(c.id);
    } else if (d.tipo === "STORIES") {
      for (const [i, id] of d.arquivos.entries()) {
        const c = await igApi(env, `${env.IG_USER_ID}/media`, { media_type: "STORIES", image_url: await url(id) });
        await fila(c.id, -1, i); feitos.push(c.id);
      }
    } else if (d.tipo === "CARROSSEL") {
      const filhos = [];
      for (const id of d.arquivos.slice(0, 10)) {
        filhos.push((await igApi(env, `${env.IG_USER_ID}/media`, { image_url: await url(id), is_carousel_item: "true" })).id);
      }
      const c = await igApi(env, `${env.IG_USER_ID}/media`, { media_type: "CAROUSEL", children: filhos.join(","), caption: legenda });
      await fila(c.id, 0); feitos.push(c.id);
    } else {
      return Response.json({ ok: false, erro: "tipo desconhecido" });
    }
  } catch (e) {
    await enviar(env, env.DONO, `❌ Publicação automática no Instagram (${esc(String(d.tipo))}) recusada: ${esc(e.message)}`);
    return Response.json({ ok: false, erro: e.message, feitos });
  }
  return Response.json({ ok: true, feitos });
}

// Página "link na bio" (muquiranatech.com.br/insta): os robôs guardam aqui as ofertas de cada publicação automática
async function guardarLinks(env, req) {
  if (req.headers.get("x-chave") !== await assinar(env, "auto")) return new Response("", { status: 403 });
  const d = await req.json();
  const itens = (d.itens || []).slice(0, 12).map((x) => ({ n: String(x.n || "").slice(0, 160), preco: String(x.preco || ""),
    loja: String(x.loja || ""), img: String(x.img || ""), ir: String(x.ir || ""), hist: String(x.hist || "") }))
    .filter((x) => x.ir.startsWith("https://muquiranatech.com.br/"));
  const agora = new Date();
  await env.DB.batch([
    env.DB.prepare("insert or replace into ig_links (id, titulo, itens) values (?, ?, ?)").bind(agora.toISOString(), String(d.titulo || "").slice(0, 80), JSON.stringify(itens)),
    env.DB.prepare("delete from ig_links where id < ?").bind(new Date(agora - 14 * 864e5).toISOString()),
  ]);
  return Response.json({ ok: true });
}

async function lerLinks(env) {
  const { results } = await env.DB.prepare("select * from ig_links order by id desc limit 6").all();
  return Response.json(results.map((r) => ({ quando: r.id, titulo: r.titulo, itens: JSON.parse(r.itens) })),
    { headers: { "Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=120" } });
}

async function tratar(env, u) {
  if (u.callback_query) {
    const q = u.callback_query, chat = q.message.chat.id;
    if (q.data === "ig") return publicarInstagram(env, q);
    if (q.data === "nada") return tg(env, "answerCallbackQuery", { callback_query_id: q.id });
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
    if (req.method === "GET" && url.pathname.startsWith("/v/")) {
      return repassarVideo(env, decodeURIComponent(url.pathname.slice(3)), url.searchParams.get("k"));
    }
    if (req.method === "POST" && url.pathname === "/ig/auto") return publicarAuto(env, req);
    if (req.method === "POST" && url.pathname === "/ig/links") return guardarLinks(env, req);
    if (req.method === "GET" && url.pathname === "/ig/links") return lerLinks(env);
    if (req.method !== "POST" || url.pathname !== "/tg") return new Response("MuquiranaTech", { status: 200 });
    if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) return new Response("", { status: 403 });
    const u = await req.json();
    ctx.waitUntil(tratar(env, u).catch((e) => console.log("erro", e && e.stack)));
    return new Response("ok");
  },
  // de 1 em 1 minuto: publica os Reels que o Instagram terminou de processar; 1x por semana renova o token
  async scheduled(evento, env, ctx) {
    ctx.waitUntil(verificarFila(env).then(() => renovarToken(env)).catch((e) => console.log("cron", e && e.message)));
  },
};
