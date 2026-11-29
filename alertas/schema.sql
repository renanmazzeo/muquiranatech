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
