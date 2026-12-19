// muquiranatech.com.br/ir?u=<link da loja>&p=<loja:código>&o=<origem>
// Conta o clique (Worker de alertas, banco D1, sem dados pessoais) e manda a pessoa para a loja.
// Usado pelos botões "Ver na loja" do Telegram, dos avisos "Baixou!" e das páginas do Google.
// Só redireciona para lojas e programas de afiliados conhecidos (não vira redirecionador aberto).
const PERMITIDOS = /(^|\.)(awin1\.com|shopee\.com\.br|shope\.ee|s\.shopee\.com\.br|kabum\.com\.br|amazon\.com\.br|lmdee\.link|aliexpress\.com|s\.click\.aliexpress\.com|samsung\.com|motorola\.com\.br|lenovo\.com|dell\.com|pcyes\.com\.br|concordia\.inf\.br|mibrasil\.com\.br|kalunga\.com\.br|store\.steampowered\.com|steampowered\.com|xbox\.com|microsoft\.com|gog\.com|nintendo\.com|playstation\.com|mercadolivre\.com\.br|muquiranatech\.com\.br)$/;
const CONTADOR = "https://muquirana-alertas.renanmazzeo.workers.dev/clique";

export async function onRequestGet({ request, waitUntil }) {
  const q = new URL(request.url).searchParams;
  let destino;
  try { destino = new URL(q.get("u") || ""); } catch (e) { destino = null; }
  if (!destino || destino.protocol !== "https:" || !PERMITIDOS.test(destino.hostname)) {
    return Response.redirect("https://muquiranatech.com.br/", 302);
  }
  // Robôs (Google, buscadores de IA, verificadores de link...) não contam e não passam pelo link de afiliado:
  // em 12-13/12 um robô que ignora o robots.txt "clicou" uma vez em cada um dos ~10 mil produtos.
  const ua = request.headers.get("user-agent") || "";
  const robo = !request.headers.get("accept-language") ||
    /bot|crawl|spider|slurp|preview|fetch|scrap|python|curl|wget|axios|okhttp|java\/|go-http|headless|lighthouse|monitor|scan|checker|validator|facebookexternalhit|embedly|^whatsapp\//i.test(ua);
  if (robo) {
    return new Response(null, { status: 302, headers: { Location: "https://muquiranatech.com.br/", "X-Robots-Tag": "noindex", "Cache-Control": "no-store" } });
  }
  waitUntil(fetch(CONTADOR, { method: "POST", body: JSON.stringify({ p: q.get("p"), o: q.get("o") || "site" }) }).catch(() => {}));
  return new Response(null, { status: 302, headers: { Location: destino.toString(), "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
}
