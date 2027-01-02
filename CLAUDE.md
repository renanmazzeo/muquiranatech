# MuquiranaTech: contexto do projeto

Portal de ofertas de tecnologia que compara o preço de hoje com o histórico, só com lojas e vendedores confiáveis.
Público: leigo em tecnologia. Todo o texto do site e dos commits é em português do Brasil.

> **Toda sessão (PC, celular ou tarefa agendada):** antes de mexer, rode `git pull` e leia as últimas entradas do
> [DIARIO.md](DIARIO.md): o dono também trabalha pelo celular (sessões na nuvem) e o que foi feito lá só aparece ali.
> Ao terminar qualquer mudança, registre no DIARIO.md (data, o que mudou, por quê, e se foi pelo celular ou pelo PC).
> Agente autônomo: leia também [TAREFAS.md](TAREFAS.md) (o que fazer e as regras).

## Regras do dono
- **Só serviços gratuitos.** Hospedagem, banco de dados e automação precisam ter plano grátis que aguente o uso.
- Mudanças grandes no site: testar antes. Todo push na `main` vai ao ar na hora (Cloudflare Pages e GitHub Pages).
- O site precisa transmitir credibilidade: preço igual ao da loja, hora da coleta, só vendedores confiáveis.
- O dono não é desenvolvedor: explicar em linguagem simples.

## Arquitetura
```
GitHub Actions (a cada 6h) ──► coleta KaBuM! ─┐
GitHub + Cloudflare (6h)   ► coleta Amazon ─┼─► mescla em data/muquirana.db ─► exporta data.js ─► push na main
                                               │                                                    │
Wayback Machine (domingo) ─► histórico KaBuM! ─┘              Cloudflare Pages / GitHub Pages ◄─────┘
```
- `index.html`: o site inteiro (HTML, CSS e JS num arquivo só). **Compatível com iPhone:** nunca passe listas que crescem com
  os dados como `Math.min(...lista)`/`push(...lista)`; o WebKit estoura acima de ~65 mil itens (site vazio em 08/12). Lê `data.js`; sem ele, mostra dados fictícios.
  Busca inteligente (`rank()`): sem acento, "rtx3060" = "rtx 3060", aceita 1 letra errada ou trocada (2 em palavras
  longas), sinônimos (`SIN`: celular/smartphone, fone/headset...); número tem que bater exato. Painel de resultados
  embaixo da busca; a grade mostra 60 produtos por vez ("Ver mais").
- **Fontes (identidade visual):** Inter (texto) e JetBrains Mono (números e selos), guardadas em `fontes/` (woff2 para o
  site e as páginas do Google, `fontes/ttf/` instaladas pelos workflows de stories, Reels e carrossel). Toda página ou
  imagem nova usa `Inter,Segoe UI,...` e `JetBrains Mono,...`; nunca só 'Segoe UI' (o robô não tem e sai letra com serifa).
  Cores: as do `:root` do index.html.
- **Ícones (sem emoji nas imagens):** `marca/icones.py`, estilo neon do logo (traço ciano, degradê leve, detalhes
  verde-limão, brilho), grade 64x64. **Nenhum emoji dentro das imagens** (aprovado pelo dono em 08-09/12): `icone_tema()`
  para a capa de cada tema (pechincha = moeda com cifrão, jogos = controle, abaixo100 = etiqueta com seta, historia =
  gráfico caindo, descontos = selo %, procurados = lupa subindo, firmeza = ícone da temporada, fraude = lupa com "!", upgrade = placa de vídeo,
  perifericos = headset) e
  `inline()` no meio do texto (etiqueta, queda, trofeu, baixo, link, ok). Vale para stories, Reels, carrossel, posts e
  mosaico. Ícone novo: mesmo estilo, com antes/depois para o dono aprovar. Legendas e mensagens de texto (Telegram,
  Instagram) continuam com emoji.
- Outras páginas: `como-funciona.html` (explica Muquirômetro e Black Fraude: **se mudar os números no código, mude
  aqui também**), `privacidade.html` (LGPD e aviso de afiliado), `og.png` (prévia no WhatsApp, 1200×630) e `favicon.svg`.
- "O mesmo produto em outras lojas" (`codigos()`/`tracos()` em `index.html`): junta só com o mesmo código de modelo,
  mesma categoria e sem conflito de DDR, capacidade, número de modelo ou polegadas. Conservador de propósito.
- `LICENSE`: todos os direitos reservados (repositório público só para os robôs rodarem de graça).
- `collector/muq.py`: comandos
  - `coletar [--lojas kabum,amazon]`: preço de hoje. Cada loja usa a `pausa` definida para ela na watchlist.
  - `historico --meses N` (padrão 12, nunca mais de 1 ano), `--max-minutos`: Wayback, só KaBuM!. Baixa primeiro
    as cópias mais recentes e pula as que já baixou (tabela `wayback_done`).
  - `mesclar <copia.db> --lojas X [--wayback]`: junta no banco real só as linhas da loja X vindas de uma cópia.
  - `exportar`: gera `data.js` (sempre com fim de linha LF).
  - `MUQ_DB=<arquivo>`: faz qualquer comando usar outro banco. Os robôs coletam numa cópia e só no fim fazem
    `git fetch` + `reset` + `mesclar` + `exportar` + push. Assim um robô nunca apaga a coleta do outro.
- `collector/kabum.py`: lê o `__NEXT_DATA__` das buscas e categorias da KaBuM!. **Catálogo:** `catalogo(path)` lê a categoria
  inteira só com o filtro "Vendido pela KaBuM!" (`facet_filters`), 100 por página, sem `sort` (o robots.txt proíbe);
  as categorias ficam em `lojas.kabum.catalogo` na watchlist (~4.000 produtos). A categoria do site vem do nome do
  produto (`collector/categorias.py`); a de uma busca, quando existe, não é trocada. **Ofertas:** em promoções o preço real fica em
  `offer` (`priceWithDiscount`, `startsAt`/`endsAt`). `_item()` usa a oferta ativa no instante da página (agora, ou a
  data da cópia na Wayback). Ignorar a oferta foi o bug de 25/11/2026, quando o site mostrava preços mais altos que
  os da loja. O preço "Prime" (só para assinantes) não é usado. `pick()` (usado por todas as lojas) filtra por
  vendedor confiável, disponibilidade, palavras obrigatórias (`must`) e proibidas (`not`).
- `collector/amazon.py`: busca com filtro `rh=p_6:A1ZZFT5FULY4LN` (só "vendido e entregue pela Amazon.com.br");
  ignora anúncios patrocinados. **A Amazon bloqueia IPs do GitHub (503)**, mas responde pela rede do Cloudflare: desde
  08/12 a busca passa pelo Worker `muquirana-amazon` (`amazon/worker.js`, publicado pelo workflow "Robô da Amazon
  (Cloudflare)") quando há `AMAZON_PROXY` e `AMAZON_PROXY_CHAVE`, que o coletar.yml e o testar-loja.yml calculam a partir
  do `CLOUDFLARE_API_TOKEN`. Às vezes vem uma página curta de desafio: são até 3 tentativas por busca. 1ª coleta
  completa: 1.193 produtos, sem erros (o PC trazia ~1.200 por dia). Se o Cloudflare for bloqueado, volte `"onde": "pc"` na
  watchlist e o PC do dono volta a coletar (sem AMAZON_PROXY vai direto). Nunca rode testes em massa.
  **Link com `?smid=A1ZZFT5FULY4LN`** (`amazon.link()`, também forçado no `exportar`): sem ele a página abre na oferta de
  outro vendedor que "ganhou" a vitrine, com outro preço (achado do dono em 08/12: Galaxy Book6 e RTX 5060 Ti).
  Diagnóstico manual: workflow "Diagnóstico Amazon" (`testes/diagnostico_amazon.py`, não salva nada).
  **Lojas oficiais dentro da Amazon** (08/12, aprovadas pelo dono): `catalogo` da amazon na watchlist = vitrine de cada
  vendedor (`s?me=<id>&i=computers|electronics|videogames`, `amazon.catalogo()`): lojas das marcas (Samsung, Lenovo,
  Motorola, ASUS, Acer, LG, Logitech, Multi, Philco, TP-Link), iPlace e varejistas (KaBuM!, Magalu, Casas Bahia, Fast
  Shop, Terabyte, WebContinental). `so_tecnologia`: só entra item cujo nome bate numa categoria de `categorias.py`
  (sem padrão) e sem as palavras de `catalogo_not` (eletrodoméstico, brinquedo...), porque "electronics" na Amazon traz
  liquidificador e boneca. O mesmo produto de vários vendedores: fica o mais barato (`salvos` em `coletar_loja`). O link
  vai com o smid do vendedor e o site mostra "Vendido por <loja>". Teste de 08/12: ~1.670 itens de lojas oficiais +
  1.148 da Amazon, cerca de 65 min de Amazon no total (buscas ~17 + catálogos ~48).
- `collector/coletar-pc.ps1`: o robô do PC. Fica numa cópia própria do repositório em
  `%LOCALAPPDATA%\MuquiranaTech\repo`, com log em `%LOCALAPPDATA%\MuquiranaTech\coleta.log`. Tarefa do Windows:
  "MuquiranaTech - Amazon". Para reinstalar: `-Instalar`.
- **Impressão 3D** (categoria `imp3d`, 16/12, pedido do dono): impressoras 3D, filamentos (PLA, PETG, ABS, TPU...) e
  resinas. `categorias.IMP3D`/`eh_imp3d()` (nome começando pelo tipo, ou pela marca Creality/Bambu Lab/Elegoo/Anycubic...
  com "impressora 3d"/"filamento"/"resina"); peça solta (bico, hotend, mesa, correia...) e lâmpada de filamento ficam
  fora. O `exportar` reclassifica produtos antigos pelo nome (estavam em "casa"/"perif"). Fontes: 6 buscas na watchlist
  (impressora-3d, filamento-pla, filamento-petg, resina-impressora-3d, bambu-lab, creality) e o AliExpress aceita
  impressão 3D pelo nome mesmo fora da lista `CATS`. Chip "Impressão 3D" no site, `VITRINE_CATS` (mínimo R$ 60) e
  ícone neon `imp3d` (impressora imprimindo uma peça). Shopee: só se achar loja oficial (Creality/Bambu) com Shopee Mall.
- `collector/watchlist.json`: `lojas` (nome, vendedores confiáveis, `not`, `pausa` e `max_busca` por loja; `catalogo` na KaBuM!) e 124 `buscas`
  comuns (`q`, `cat`, `must`, `not`, `max`), com ajustes por loja (ex.: `"amazon": {"must": [...]}` ou
  `{"skip": true}`). Antes de adicionar uma busca, teste o `search` + `pick` e confira se o produto bate com o nome.
- `data/muquirana.db`: SQLite. `products` (inclui `offer_ends` e `checked_at`) e `prices` (`source` = live ou
  wayback). Um preço por produto por dia (dia no fuso de Brasília); a última coleta do dia substitui as anteriores.
  `prices` é ordenada por dia (`primary key(day, product_id, source)`, without rowid): cada coleta só acrescenta no
  fim do arquivo, e o .db pesa menos no histórico do git. `db()` migra bancos antigos sozinho. **O .db NÃO vai para o site**
  (o `paginas.py` apaga a cópia na publicação do Cloudflare, `CF_PAGES`): o Cloudflare grátis recusa arquivo de mais de
  25 MB, e o .db passou disso em 24/12/2026; todas as publicações falharam até 02/01/2027 e o site ficou 9 dias com os
  preços de 24/12 sem ninguém ver. Nenhum outro arquivo do site pode passar de 25 MB (o `data.js` tem ~15 MB). Ficar de olho no
  tamanho do repositório (`git count-objects -vH`); perto de 1 GB, migrar o histórico para o Cloudflare D1.
- `.github/workflows/relogio.yml` ("Relógio da coleta"): o `schedule` do GitHub nunca disparou neste repositório
  (25-26/11); voltou em 28/11. Agora é RESERVA: dispara o `coletar.yml` só se a última coleta tiver 7 h ou mais e se
  re-dispara perto do limite de 6 h. Se parar, religar em Actions → Run workflow. Desligar = cancelar a execução.
- `.github/workflows/coletar.yml`: agendamento do GitHub a cada 6h (era 3h; reduzido em 27/11, voltar depois); o job
  `checar` pula o agendamento se os preços foram atualizados há menos de 5 h (último commit "Preços de") ou se outra
  coleta está rodando. O relógio também mede pelo último commit "Preços de" (uma execução pulada não conta; bug de 1-2/12).
  Os jobs `coletar` e `coletar-navegador` rodam juntos e entregam a cópia do banco; o job `salvar` mescla as duas e faz
  UM push (1 build do Cloudflare por coleta); domingo às 9h também busca histórico. Para rodar na mão:
  `gh workflow run "Coletar preços" -f historico=sim -f meses=4`.
- `.github/workflows/testar-loja.yml` ("Testar loja", input `loja`): coleta uma loja numa cópia na rede do GitHub.
- `.github/workflows/testar-lojas.yml`: teste rápido para ver se as lojas respondem ao robô do GitHub (não salva nada).
- Os robôs fazem commit de `data.js` e do `.db` várias vezes por dia: **sempre rode `git pull` antes de mexer**.

## Páginas para o Google (SEO)
- `collector/paginas.py` roda NA PUBLICAÇÃO do Cloudflare Pages (Build command: `python3 collector/paginas.py`), não
  vai para o git (.gitignore): `produto/<slug>-<loja>-<código>/` (uma por produto: preço, veredito, gráfico SVG, menor
  preço por mês, link da loja com comissão, "Me avise", JSON-LD Product), `categoria/<cat>/` (60 melhores),
  `api/n/<xx>.json` (nomes para o robô de alertas, 256 arquivos pelo md5 do id) e `sitemap.xml` completo.
  ~15 mil páginas, alguns minutos. Limite do Cloudflare grátis: 20 mil arquivos por publicação (`MAX_PAGINAS` = 18 mil). GitHub Pages não tem essas páginas.
  **O que o Google guarda** (02/01/2027, `indexar()`): só produto com 30+ dias de histórico, sem acessório genérico
  (`tg.ACESSORIO`) e de R$ 30+ (jogos de qualquer preço), ~8.600 páginas; as outras têm `noindex,follow` e ficam fora
  do sitemap. **Produto que saiu do site** (`fora_de_venda()`, lido do .db na publicação): a página continua por 90 dias
  com "FORA DE VENDA", último preço, data e histórico, sem JSON-LD e sem "Me avise" (~3.300 páginas); com menos de 7
  dias de preço ou mais velho que 90 dias: 404. O `404.html` da raiz desliga o "modo SPA" do Cloudflare Pages: antes, todo
  endereço inexistente abria a página inicial com status 200 e o Google via ~1.800 cópias dela.
  **Título/descrição no Google** (`textos_google()`): "<nome até ~48 letras>: menor preço e histórico na <loja> |
  MuquiranaTech", SEM preço no título (o preço vai só na descrição). O teste de 08/12 com preço e nome curto no título
  derrubou as impressões ~90% em 3 dias (de ~1.000/dia para ~130, posição 25 → 60). O título antigo voltou em 13/12,
  mas as impressões NÃO voltaram (3-15/dia até 31/12, com ~12.400 páginas guardadas pelo Google): além do título, site
  novo com ~12 mil páginas em 10 dias, cópias da página inicial e, de 24/12 a 02/01, publicação parada. Não repetir o teste.
  Reavaliar o Search Console no fim de janeiro de 2027, sem mudanças bruscas até lá.
  `--amostra` gera só 3 produtos para conferir o visual. O `sitemap.xml` do git é só o reserva (3 páginas).

## Canal do Telegram (t.me/muquiranatech, "MuquiranaTech Ofertas")
- `collector/telegram_ofertas.py` + `.github/workflows/telegram.yml`: 12 horários de 8h a 23h (Brasília), 8 por vez (até 96/dia; o dono pediu muito mais em 30/11 e 07/12).
  **Nota** (`nota()`, 07/12): ordena as ofertas que já passaram nas regras por desconto real (máx. 40), +8 menor preço,
  categoria procurada (`POP`), +5 marca conhecida (`MARCAS`), −8 acessório genérico (`ACESSORIO`), +2 por clique no site
  em 7 dias (D1, até +10; precisa de CLOUDFLARE_* no workflow). **Temas** (`TEMAS`/`escolher(..., tema)`): pechincha
  (1 por faixa até R$ 10/20/30/40/50), abaixo100, historia, descontos, procurados, jogos; com menos de 3 ofertas novas
  volta para destaques (`a["tema"]` diz o usado). Canal: 12h30 pechincha, 14h procurados, 18h30 abaixo100, 21h
  historia/descontos (pelo `github.event.schedule`), com mensagem de abertura do tema.
  **Top 10 Firmeza** (tema `firmeza`, 07/12): depois de cada coleta (job `salvar`, só 8h-22h) o canal recebe o Top 10 do
  selo Firmeza do site (8%+ abaixo do normal e Muquirana aprova; ordem: nota + cliques), com o nome da temporada
  (`temporada()`/`nome_firmeza()` em telegram_ofertas.py, cópia da do index.html: Black/Cyber/Natal Firmeza...); pode repetir
  produto de outro dia, nunca vira "destaques". Em temporada, o lote das 14h dos stories é o Top Firmeza.
  ~40% de cada horário é "🎮 Promoção de jogo" (`jogos()`: Steam/GOG/Nintendo/Xbox 30%+ abaixo do preço OFICIAL da loja, que não é inflado).
  Depois das FAIXAS entram as `quedas`: produto com menos de 30 dias de histórico que hoje está no menor preço visto e
  8%+ abaixo da mediana dos dias anteriores ("Baixou de preço", o post diz que o histórico ainda é curto).
  Só ofertas com 30+ dias de histórico, nas `FAIXAS` (compra/aprova + abaixo do preço normal), sem
  oferta relâmpago vencida, sem repetir produto em 3 dias (nem o mesmo NOME em outra loja: `nome_chave`) nem categoria no mesmo horário; a mesma FAMÍLIA (`familia()`: marca+linha, ou a 1ª palavra nos jogos, ex. Battlefield) só 1 vez por dia. No site: PC = botão "Ofertas no
  Telegram" + ícone do Instagram no cabeçalho; celular = ícones Telegram/Instagram ao lado da busca + botão flutuante
  "Ofertas no Telegram" depois de rolar (`#flt`); rodapé com os dois. Instagram: instagram.com/muquiranatech. Botões: "Ver na loja" (link
  de comissão nas parceiras, `mdasc=telegram`; Amazon com `tag=muquiranatech-20`) e "Ver o histórico de preço" (`?p=loja:código` abre a janela no site).
- Robô @MuquiranaTechBot; secret `TELEGRAM_BOT_TOKEN`, variável `TELEGRAM_CANAL` (@muquiranatech). Não faz commit:
  o que já foi postado fica no cache do GitHub. Teste: Run workflow com modo `previa` (não posta) ou `chats`.

- **Curadoria do Instagram** (`vitrine()` em telegram_ofertas.py, 12/12, pedido do dono: "muita coisa genérica"):
  stories, Reels (listas, fraude e firmeza) e carrossel usam `escolher(..., so_vitrine=True)`. Só entra: categoria
  procurada (`VITRINE_CATS`: GPU, CPU, RAM, SSD, placa-mãe, fonte, monitor, notebook, console, periférico, áudio,
  celular, tablet, relógio, TV, jogos), marca relevante (`VITRINE_MARCAS`, sem as genéricas), sem acessório (cabo,
  carregador, pen drive, microSD, keycap...) nem console antigo (PS4/Xbox One), preço mínimo (`VITRINE_MINIMO`) e
  desconto real de 10%+ (ou menor preço da história com 5%+; jogos 50%+). No máximo 2 do mesmo tipo por lote.
  Temas novos `upgrade` (peças de PC) e `perifericos` (teclado, mouse, headset); "pechincha" saiu do rodízio dos
  stories e dos Reels (itens até R$ 50 são quase sempre genéricos). O canal do Telegram continua com tudo, só que
  acessório genérico, produto sem marca e console antigo perdem pontos na `nota()`.
  **O Reel que mais deu certo (400 views) foi o que explica como o Muquirana funciona** (`reel_explica.py`).
- **Stories do Instagram** (`marca/stories.py` + `.github/workflows/stories.yml`): todo dia às 17h gera 5 stories
  (capa, 6 ofertas pela mesma regra do canal, 2 lotes: 11h e 17h com ofertas diferentes, convite para o Telegram) e o robô manda as imagens e os links
  ao dono no Telegram (secret `TELEGRAM_DONO`); o dono posta à mão (API da Meta não põe link em story).
  Mosaicos do perfil: `marca/mosaico.py`.
- **Stories:** 4 lotes de 8 por dia (11h destaques, 14h tema rodízio a, 17h rodízio b, 20h jogos; `ROTACAO` em stories.py),
  capa com o tema e selo "ATÉ R$ X" na Pechincha; memória (`.stories/` no cache): não repete produto em 3 dias.
- **Carrossel da semana** (`marca/carrossel.py` + `carrossel.yml`): domingo 10h, "Top 5 ofertas da semana" (7 imagens
  1080x1350 + legenda) mandado ao dono; é 1 post na grade. Reels ficam NA GRADE (no Instagram do dono, "remover da grade" esconde o Reel dos visitantes; 02/12).
- **Reels: "cardápio" diário** (15/12, pedido do dono): `reels.yml` às 10h manda ~6 vídeos ao dono no Telegram, cada um
  com legenda de **Instagram** e de **TikTok** (`legenda_tiktok()`: sem links, "link na bio"; o dono posta nas duas
  redes desde 14/12): 1) fraude/firmeza com produto real (`reels.py`, só R$ 80 a R$ 5.000); 2) em temporada, lista
  `topfirmeza` ("Top 5 Natal Firmeza"), fora dela um vídeo de firmeza; 3-4) duas listas em rodízio (upgrade, perifericos =
  "Setup gamer", jogos, abaixo100, historia, descontos); 5) `reel_site.py` (navegação no site, com roteiro para narrar);
  6) explicativo com o mascote em rodízio (`reels_explicativos.py` 1-5 + `reel_explica.py`). Item sem produto bom é pulado.
  Toda a curadoria do Instagram vai até R$ 6.000 (`vitrine()`). "Periféricos de marca" virou "Setup gamer" (o dono achou
  brega). Ideia em aberto: Reels de meme com o mascote (formato precisa da aprovação do dono).
  Detalhes do vídeo de lista: capa + 5 ofertas de 4,5 s + final (~28 s); fraude/firmeza: 18 s com produto de histórico
  LIMPO (sem saltos > 45%/dia nem máx/mín > 1,8); quadros pelo navegador + ffmpeg (imageio-ffmpeg); sem som.

## Alertas "Me avise quando baixar" (robô do Telegram, sem login no site)
- Botão na janela do produto abre `t.me/MuquiranaTechBot?start=a_<loja>_<código>_<centavos>`. O Telegram entrega as
  mensagens do robô (webhook) ao Worker `alertas/worker.js` (Cloudflare, `muquirana-alertas.<sub>.workers.dev/tg`),
  que grava no banco D1 `muquirana-alertas` (tabela `alertas`, `alertas/schema.sql`) e responde na hora.
  Comandos: /alertas (lista com botão de parar), /parar (apaga tudo). Máximo 20 por pessoa.
- `collector/alertas.py` roda no fim do job `salvar` da coleta: manda "Baixou!" quando o preço cai 3%+ E R$ 5+ abaixo
  do preço do alerta (depois o alerta passa a valer o novo preço). Quem bloqueia o robô tem os alertas apagados.
- Publicação: workflow "Robô de alertas" (`alertas.yml`, roda quando `alertas/` muda). Secrets `CLOUDFLARE_API_TOKEN`
  (Workers Scripts + D1, Edit), `TELEGRAM_BOT_TOKEN`; variável `CLOUDFLARE_ACCOUNT_ID`. Com o webhook ligado,
  `getUpdates` (modo `chats` do telegram_ofertas) não funciona mais. Privacidade: seção "Alertas de preço" em privacidade.html.

## Publicar no Instagram pelo botão do Telegram (semiautomático, 20/12)
- `marca/telegram_dono.enviar_video()` (usado por reels.py, reels_explicativos.py, reel_site.py e reel_explica.py)
  manda o vídeo ao dono e, como resposta a ele, a legenda do Instagram com o botão "📸 Publicar no Instagram"
  (callback `ig`) e depois a do TikTok. No `alertas/worker.js`: `publicarInstagram()` cria o Reel pela API oficial
  (Instagram API com login do Instagram, `graph.instagram.com`, conta COMERCIAL, app próprio sem revisão da Meta);
  o Instagram baixa o vídeo de `/v/<file_id>?k=<assinatura>` (o Worker repassa o arquivo do Telegram, até 20 MB);
  o cron de 1 em 1 min (`scheduled` → `verificarFila()`) publica quando o status fica FINISHED e troca o botão por
  "✅ Publicado" (link) ou "🔁 Deu erro". Tabelas `ig_fila` e `ig_config` no D1. Token: secrets `IG_TOKEN` e
  `IG_USER_ID` no GitHub (o dono põe; o `alertas.yml` passa ao Worker); `renovarToken()` renova toda semana e guarda o
  novo no D1 (ligado ao token de origem: se o dono trocar o secret, o novo passa a valer). Só o DONO pode apertar.
  Limites da API: sem música em alta (o dono escolhe postar à mão quando quiser música) e sem figurinha de link em story.
- **Publicação automática** (02/01/2027, o dono não tem tempo de postar): `telegram_dono.publicar_auto()` →
  `POST /ig/auto` do Worker (header `x-chave` = `assinar("auto")`; REELS, STORIES ou CARROSSEL com file_ids do Telegram).
  Publica sozinho: 1 Reel às 10h (`marca/reel_do_dia.py`: seg/qui explicativo, ter/dom fraude, qua/sáb lista, sex
  top/promoção; nunca o do site), stories das 11h e 17h e o carrossel de domingo; o resto continua indo ao dono.
  Teste manual: Run workflow com `publicar=sim` (reels, stories, carrossel). O botão "Publicar" ainda existe: apertar
  depois da automática DUPLICA o post. Chave atual: login unificado (`EAA...`, `graph.facebook.com/v22.0`; `IGAA...`
  usa graph.instagram.com). É de "usuário do sistema" (SUAT): **não vence**; se o Instagram recusar a chave (erro
  190), `avisarChave()` avisa o dono (1x por dia).
- **Página "link na bio"** `muquiranatech.com.br/insta` (`insta/index.html`, noindex): a API não põe figurinha de link
  no story nem link clicável no carrossel. Nas imagens publicadas sozinhas vai "Link na bio: oferta N"; depois de
  publicar, `telegram_dono.guardar_links()` manda as ofertas (nome, preço, loja, `/ir` com `o=instagram`, histórico) ao
  Worker (`POST /ig/links`, tabela `ig_links`, 14 dias) e a página lê `GET /ig/links` (últimas 6 publicações).

## Contador de cliques (sem dados pessoais)
- Tabela `cliques` (dia, produto, loja, origem, n) no D1 dos alertas. O Worker recebe `POST /clique` {p, o}.
- **Robôs não contam** (13/12): `functions/ir.js` trata como robô quem chega sem `Accept-Language` ou com user-agent de
  robô; não conta e manda para a página inicial (nunca para o link de afiliado). Em 12-13/12 um robô "clicou" em ~10 mil
  produtos, e os ~10-20 cliques/dia "google" de antes também eram robô (o Search Console mostrava 0).
- Site: `clique(p)` (sendBeacon) nos botões com `data-c` (cartão e janela) e no botão do cupom; a origem vem de
  `?o=` (telegram, instagram, alerta…) guardada na sessão, senão "site".
- Telegram, avisos "Baixou!" e páginas do Google: o link da loja passa por `muquiranatech.com.br/ir?u=&p=&o=`
  (`functions/ir.js`, Cloudflare Pages Function), que conta e redireciona só para lojas conhecidas.
- Relatório: o dono manda `/cliques` ao @MuquiranaTechBot (só responde ao secret `DONO` = `TELEGRAM_DONO`).
- **Vendas** (`collector/vendas.py` + `.github/workflows/vendas.yml`, a cada 3 h): pedidos dos últimos 30 dias nas APIs
  de afiliados (AliExpress `order.list`, Shopee `conversionReport`, Awin `transactions`), tabela `vendas` do D1 (sem
  dados do comprador); venda nova = aviso "💰 Nova venda" ao dono; resumo no fim do `/cliques`. Amazon e Lomadee não
  têm API de pedidos (ver nos painéis). 1ª venda: controle GameSir no AliExpress, 01/12 (US$ 2,63 de comissão).

## Cupons (janela do produto)
- **AliExpress:** cupom da loja por produto (`promo_code_info` da API, só em R$, compra mínima atingida,
  validade lida como horário da China): `aliexpress.gravar_cupons` → `data/cupons-aliexpress.json` (campo `produtos`),
  levado do job `coletar` ao `salvar` junto com a cópia do banco. Centro de código do painel vazio até ter mais vendas.
- `collector/cupons.py`: junta `data/cupons.json` (cupons à mão, ex.: exclusivo que uma loja mandou) e
  `data/cupons-auto.json` (comando `cupons`, Lomadee, só marcas ligadas a uma loja do site pela chave `"lomadee"` da
  loja na watchlist). O `exportar` põe os válidos em `data.js` (`cupons`). Formato no topo de `cupons.py`.
- No site: selo "CUPOM DE DESCONTO" no cartão, botão "Cupom de desconto" (primeiro da barra, borda azul→verde do logo, com o nº de ofertas), caixa "Cupom de desconto do Muquirana" na janela com "Copiar cupom e ver o produto na loja"
  (copia o código e abre o MESMO link do "Ver na loja", na página do produto; não o link genérico do cupom). "Preço com cupom (estimado)" só com `pct`/`valor` e compra mínima atingida. O Muquirômetro e a Black
  Fraude julgam o preço SEM cupom. Sem cupom válido, nada aparece. Nunca inventar cupom nem mostrar cupom de loja que
  não está no site (o dono não quer página genérica de cupons).

## Parcelamento e "Apoie o Muquirana"
- `collector/parcelas.py`: parcelamento no cartão `{"n","v","total","juros"}` guardado na coluna `products.parcelas`
  e exportado como `parc`. KaBuM! (`maxInstallment`, sem juros quando o total bate com o preço no cartão),
  Samsung/Motorola (VTEX `Installments`: maior parcela sem juros num cartão comum), Lenovo (o mesmo da ficha).
  Amazon, Kalunga e jogos: não mostra nada. Nunca inventar parcelamento. No site: linha abaixo do preço (cartão e janela).
- Lenovo pela Lomadee: qualquer link (deep link ou encurtador "Custom") abre a página INICIAL (a Lomadee confirmou em
  27/11; a comissão vale para qualquer compra na latência do cookie). A pedido do dono, o próprio "Ver na Lenovo"
  usa o link de afiliado (`STORES.lenovo.apoio`, `mdasc=site`): copia o código do produto e mostra a dica "cole na busca
  da Lenovo". No cartão, "Ver na loja" da Lenovo abre a janela (onde está a dica). Nunca abrir link de afiliado escondido.

## Muquirômetro (termômetro, sem nota e sem descrição)
Faixa pelo quanto o preço de hoje está acima do menor preço já visto (`up`):
- Até o Muquirana compra: até 2% acima
- Muquirana aprova: até 10%
- Segura a carteira: até 30%
- Cilada!: acima de 30%
- Muquirana de olho: produto com menos de 30 dias de histórico

## Black Fraude × Black Firmeza
- **Temporadas** (`temporada()` em `index.html`): a conta roda o ano todo; a seção e o botão do cabeçalho só aparecem
  nas datas de promoção, no calendário das grandes lojas (Volta às Aulas 15/1-15/2, Consumidor 10-20/3, Mães e Pais:
  12 dias antes do 2º domingo até o dia seguinte, Namorados 1-12/6, Dia do Gamer 22-31/8, Semana do Brasil 1-15/9,
  Crianças 1-12/10, Black 1/11 até o domingo depois da Black Friday, Cyber Monday da segunda até +7 dias ("Cyber Fraude ×
  Cyber Firmeza", campo `marca`), Natal até 25/12). Fora da Black
  os nomes viram "Fraude"/"Firmeza"; fora de temporada, só os avisos no produto ("Desconto maquiado"/"Desconto real").
  Teste: `?temporada=black|maes|fora`. Se mudar as datas, mude também `como-funciona.html`.
Preço normal = mediana dos preços de 31 a 90 dias atrás (`BF` em `index.html`).
- **Black Fraude**: hoje não está nem 3% abaixo do normal E (subiu 8% ou mais nos últimos 30 dias, OU o preço "de"
  promete 25% ou mais de desconto). Usamos 25% porque a KaBuM! já dá até 15% de desconto no Pix em tudo.
- **Black Firmeza**: 8% ou mais abaixo do preço normal.
- Os selos nunca contradizem o termômetro: Fraude só com "Segura a carteira"/"Cilada!" (mais de 10% acima do menor
  já visto); Firmeza só com "Compra"/"Aprova". Preço bom com "de" inflado ganha só um aviso amarelo (`deInflado`).

## Preço sempre atual
- `exportar` deixa fora do site produto cujo preço não foi conferido nas últimas 36 h (`checked_at`).
- O site esconde produto cuja oferta relâmpago (`ends`) já acabou, até a próxima coleta trazer o preço novo.
- `data.js` é carregado com `?v=` que muda a cada 5 minutos (o navegador não reaproveita preço velho).
- O dono pediu para NÃO mostrar a hora da última atualização no topo nem no rodapé (26/11); a hora em que o preço
  foi visto fica só na janela do produto.

## Lojas (testes de 25/11/2026)
| Loja | Situação |
|---|---|
| KaBuM! | ✅ GitHub (vendedores KaBuM!, Magalu e Fast Shop). **Awin aprovada em 01/12**: anunciante 17729, afiliado 3168752; link `awin1.com/cread.php?awinmid=17729&awinaffid=3168752&clickref=<origem>&ued=<url>` abre a página do produto (`STORES.kabum.awin`, `"awin"` na watchlist). Regra do programa: só divulgar cupons enviados pela Awin |
| Amazon | ✅ GitHub pelo Worker do Cloudflare desde 08/12 (direto, o GitHub leva 503; reserva: PC do dono). Associados desde 29/11: ID `muquiranatech-20` (`STORES.amazon.tag`, aviso obrigatório no rodapé e na privacidade); 1 venda em 180 dias ou a conta é revogada. Quando liberar a API (PA-API), trocar a coleta por ela |
| Mercado Livre | ⏸️ app aprovado em 19/12 (secrets `ML_CLIENT_ID`/`ML_CLIENT_SECRET`). Com o token do app (client_credentials): catálogo (`/products/search`, `/products/{id}`), mais vendidos (`/highlights`) e categorias = 200, mas SEM preço (`buy_box_winner` vazio); busca de anúncios, ofertas do produto (`/products/{id}/items`) e busca por loja oficial = 403. Token de USUÁRIO (dono autorizou o app, redirect `https://muquiranatech.com.br/` com barra) dá o MESMO resultado (19/12). App "não certificado": falta acesso liberado pelo ML; o chamado ao suporte só aceita integradores certificados (Developer Partner Program), então não há como pedir. Em espera. `testar-mercadolivre.yml` (input `codigo`) |
| Americanas | ❌ a API VTEX responde 400 "Scripts are not allowed" na rede do GitHub (26/11); sem preço confiável, não coletamos |
| Steam | ✅ API pública (`store.steampowered.com/api/storesearch`), não implementada ainda |
| Kalunga | ✅ GitHub (HTML da busca + preço à vista da ficha do produto) |
| Samsung | ✅ `collector/samsung.py`: API pública VTEX (`shop.samsung.com/br/api/catalog_system`), categorias de tecnologia inteiras, preço do Pix, só seller "1" (a Samsung), sem kits "A + B" |
| Carrefour | ⏳ só o PC do dono passa (GitHub 403); coletor ainda não feito |
| PlayStation Store | ⏸️ DESLIGADA em 29/11 (`"onde": "desligada"`): só ~20 jogos por busca manual; a página de categoria mostra o preço da edição em destaque. Volta com um método melhor |
| Motorola | ✅ `collector/motorola.py`: API pública VTEX (`www.motorola.com.br/api/catalog_system`), categoria Smartphones, preço do Pix, só seller "1" |
| Lenovo | ✅ `collector/lenovo.py`: API das páginas de categoria (`openapi.lenovo.com`, filtro `pageFilterId`) para a lista e `/detail/price/batch/get` (a da ficha) para o preço do Pix; notebooks, desktops e monitores. `/search` é proibido no robots.txt |
| PCYes | ✅ `collector/pcyes.py`: 1ª página (12 itens) de cada categoria do sitemap, `__NEXT_DATA__` (Magento), `final_price` = preço da ficha (Pix = cartão em 10x sem juros); `/graphql` e `/search` proibidos. ~200 produtos. Link de comissão Lomadee (abre o produto) |
| Concórdia Informática | ✅ `collector/concordia.py`: páginas de categoria Tray (`?pg=N`), preço "à vista com desconto" (igual à ficha); esgotados ficam por último e o coletor para; sem Outlet nem automação comercial. ~380 produtos. Link de comissão Lomadee (abre o produto) |
| Xiaomi (Mi Brasil) | ✅ `collector/xiaomi.py`: `/products.json?pg=N` (Linx, catálogo inteiro, 15 por página; `/produtos` e `/pesquisa` proibidos no robots.txt), preço "Por ... à vista" (`BestInstallment` em 1x com desconto) = ficha, parcelamento `MaxInstallmentsNoInterest`; categoria do site pela categoria da loja (`CATS`), sem capas, películas, peças de reposição, beleza e pet. ~137 produtos, 8 de 8 preços iguais à ficha (27/11). Na Lomadee: "Dl Comercio E Industria De Produtos Eletronicos" (2,38%); link de comissão abre o produto |
| GOG | ✅ `collector/gog.py`: API pública do catálogo (`catalog.gog.com/v1/catalog`, `countryCode=BR`, BRL), mais vendidos, 15 páginas de 48 (~720 jogos), só jogos lançados; `finalMoney` = preço (6 de 6 iguais à API de preço da ficha + 1 conferido na página, 29/11). Sem afiliado por enquanto |
| Nintendo eShop | ✅ `collector/nintendo.py`: lista pelas páginas públicas da loja BR (mais vendidos, lançamentos, promoções; `__NEXT_DATA__`, robots permite) e preço pela API pública do eShop (`api.ec.nintendo.com/v1/price?country=BR`, promoção com data de fim = `offer_ends`). Sem DLC. ~280 jogos, 6 de 6 iguais à página (29/11). Sem afiliado |
| AliExpress | ✅ `collector/aliexpress.py`: API de afiliados (secrets `ALIEXPRESS_*`, app "Affiliates API" 563014). O preço da API NÃO inclui imposto de importação, por isso só entra a lista oficial `AEB_BR_ShipFromBR_*` (`featuredpromo.products.get`, página mostra "Produto já no Brasil", sem imposto), lida por categoria de 1º nível (subcategoria e `sort` não funcionam; há páginas vazias no meio), e só lojas Official/Flagship ou "Magalu Store". Categoria do site pela subcategoria do AliExpress (`CATS`). ~1.300 produtos, link = `promotion_link` (comissão ~7%). 4 de 6 preços iguais à página (30/11); diferenças por variação de cor e preço mudando |
| Shopee | ✅ `collector/shopee.py`: API de afiliados (GraphQL, secrets `SHOPEE_APP_ID`/`SHOPEE_SECRET`; o App ID tem 11 dígitos). Só a lista fechada `LOJAS` de lojas oficiais de tecnologia com selo Shopee Mall (shopType 1); sem produtos com variação de preço; link = `offerLink`. A API dá o preço CHEIO (o dono conferiu 4 de 4 na página, 01/12); no Pix a Shopee dá desconto extra que a API não informa, por isso o site mostra "preço cheio · no Pix pode sair mais barato" (`STORES.shopee.pixExtra`). "System Error" 10000 é passageiro (3 tentativas). ~1.000 produtos, comissão 3-16% |
| Shopinfo | ❌ Shopify limita robôs (429 depois de 3-4 acessos); deep link da Lomadee funciona: só com feed oficial |
| Xbox Store | ✅ `collector/xbox.py` (navegador, job `coletar-navegador`), 20 jogos, 5 preços conferidos (26/11) |
| Dell | ✅ `collector/dell.py` (19/12): páginas públicas de categoria; notebooks e desktops abrem a página do modelo (`/spd/`), que lista todas as configurações, e cada uma vira um produto com link direto; preço "à vista no PIX", parcelamento da própria página. 128 produtos (41 notebooks, 15 desktops, 72 monitores), 7 de 7 preços iguais à ficha. Usa Akamai: o GitHub levou Access Denied em 26/11 e passou em 19/12; se voltar a bloquear, não contornar (navegador automático leva 403). Sem afiliado |
| Apple | ⏸️ deixada de lado (26/11) |
| Magalu, Casas Bahia, Pichau, Terabyte, Nuuvem, LG | ❌ 403/captcha para robôs (Pichau/Terabyte só abrem no PC com navegador). Não burlar: só por afiliados/feeds oficiais (Awin em análise; Lomadee tem TeraByte e Lenovo, sem feed de produtos) |

## Infra
- Repositório: https://github.com/renanmazzeo/muquiranatech (público). GitHub CLI: `C:\Program Files\GitHub CLI\gh.exe`.
- Site principal: https://muquiranatech.com.br (domínio no registro.br, expira 26/11/2027; DNS no Cloudflare; `www` também funciona).
  E-mail público: contato@muquiranatech.com.br (Cloudflare Email Routing → Gmail do projeto).
- Afiliados: Lomadee (canal `muquirana-tech`, secret `LOMADEE_API_KEY`, workflow "Testar Lomadee"; deep link
  `https://lmdee.link/deep/muquirana-tech?url=<url codificada>` só funciona depois que o canal for aprovado; em 26/11
  ainda dava `channel_not_found`). Awin em análise. Quando ligar link de afiliado, usar `rel="sponsored"` e trocar o
  "poderão" de privacidade.html e como-funciona.html.
  Endereço técnico do Cloudflare Pages: https://muquiranatech.pages.dev (conectado ao GitHub, publica a cada push).
  Também em https://renanmazzeo.github.io/muquiranatech/ (GitHub Pages).
  Cloudflare grátis: 500 builds por mês. Os robôs fazem cerca de 180 (GitHub a cada 6h com 1 push + Amazon a cada 12h). Medição de 27/11: só a KaBuM!
  muda muito entre coletas (~1,6% dos produtos a cada 3h, quase tudo oferta relâmpago); Steam, Xbox, PlayStation, Samsung
  e Kalunga quase não mudam no dia.
  **Não aumente a frequência**, e pull requests também geram builds de prévia.
  A Netlify foi descartada porque o plano grátis novo só permite cerca de 20 deploys por mês.
- **Conector Cloudflare** (sessões do celular, desde 08/12): o Worker `muquirana-alertas` e o D1 `muquirana-alertas`
  (id `60c56654-633f-4a98-b569-cb51fa395c4a`) ficam na conta renanmazzeo@gmail.com (`cef5b486805d75ca8a36c9d42c0a32f6`), não
  na conta Muquiranatech@gmail.com (vazia). Dá para consultar cliques, alertas e vendas direto no D1 (só leitura).
- Banco: SQLite no git basta por enquanto. Quando o repositório passar de cerca de 1 GB, migrar para o Cloudflare D1.
