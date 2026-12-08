// Robô da Amazon no Cloudflare (Worker "muquirana-amazon", grátis). A Amazon bloqueia o GitHub, mas responde pela
// rede do Cloudflare (teste de 08/12: 20 de 20 buscas). A coleta (collector/amazon.py, com AMAZON_PROXY) pede a busca
// aqui. Só aceita quem tem a CHAVE e só abre endereços da amazon.com.br (não é um redirecionador aberto).
const H = {
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
  "Accept-Language": "pt-BR,pt;q=0.9",
  "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
};

export default {
  async fetch(req, env) {
    const q = new URL(req.url).searchParams;
    if (!env.CHAVE || q.get("k") !== env.CHAVE) return new Response("não", { status: 403 });
    const alvo = q.get("u") || "";
    if (!alvo.startsWith("https://www.amazon.com.br/")) return new Response("endereço inválido", { status: 400 });
    // como um navegador: primeiro a página inicial (cookies), depois a busca
    const casa = await fetch("https://www.amazon.com.br/", { headers: H });
    const cookies = (casa.headers.getSetCookie ? casa.headers.getSetCookie() : []).map((c) => c.split(";")[0]).join("; ");
    const r = await fetch(alvo, { headers: cookies ? { ...H, Cookie: cookies } : H });
    return new Response(await r.text(), {
      status: r.status,
      headers: { "content-type": "text/html; charset=utf-8", "x-casa": String(casa.status) },
    });
  },
};
