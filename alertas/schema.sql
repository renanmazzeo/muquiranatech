-- Alertas "Me avise quando baixar" (Cloudflare D1). preco = o aviso sai quando o preço ficar abaixo disto.
create table if not exists alertas (
  chat_id integer not null,
  produto text not null,           -- "loja:código", igual ao id do data.js
  nome text,
  preco real not null,
  criado text not null,
  avisado text,                    -- última vez que mandamos "Baixou!"
  primary key (chat_id, produto)
);
create index if not exists alertas_produto on alertas (produto);

-- Contador de cliques nos botões das lojas (sem dados pessoais: só dia, produto, loja e de onde veio o clique).
create table if not exists cliques (
  dia text not null,               -- AAAA-MM-DD (Brasília)
  produto text not null,           -- "loja:código"
  loja text not null,
  origem text not null,            -- site, telegram, alerta, instagram, google
  n integer not null default 0,
  primary key (dia, produto, origem)
);

-- Vendas pelos nossos links (APIs de afiliados), sem dados do comprador. Atualizado por collector/vendas.py.
create table if not exists vendas (
  id text primary key,             -- "loja:pedido:item"
  loja text not null,
  dia text not null,               -- AAAA-MM-DD da compra
  produto text,
  valor real,                      -- valor da compra (na moeda abaixo)
  comissao real,                   -- comissão estimada ou confirmada
  moeda text,
  status text,                     -- pendente, confirmada, cancelada
  visto text                       -- quando o robô viu pela 1ª vez
);

-- Publicar no Instagram pelo botão do Telegram (20/12): fila dos Reels enviados e o token atual (renovado sozinho).
create table if not exists ig_fila (
  container text primary key,      -- id do contêiner de mídia na API do Instagram
  chat_id integer not null,
  msg_id integer not null,         -- mensagem da legenda (onde fica o botão)
  criado text not null,
  status text not null             -- enviando, publicado, erro
);
create table if not exists ig_config (k text primary key, v text);

-- Página "link na bio" (muquiranatech.com.br/insta, 02/01/2027): ofertas de cada publicação automática, na ordem das imagens.
create table if not exists ig_links (
  id text primary key,             -- quando foi guardado (ISO)
  titulo text not null,            -- "Stories das 11h (02/01)", "Top 5 da semana (03/01)"
  itens text not null              -- JSON: [{n, preco, loja, img, ir, hist}]
);
