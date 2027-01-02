# Diário do MuquiranaTech

Registro de tudo o que foi feito, do mais recente para o mais antigo. O agente autônomo acrescenta uma entrada
por execução (modelo no fim do arquivo) e lê as 3 últimas antes de começar.

ESTADO: EM ANDAMENTO
<!-- O agente troca para "ESTADO: CONCLUÍDO" na tarefa final do TAREFAS.md. Depois disso, ele não faz mais nada. -->
<!-- Entradas novas: logo depois do "---" que fecha a seção "Precisa do dono", antes da entrada mais recente. -->


## Precisa do dono
Pendências que só o dono resolve. O agente acrescenta itens aqui e o dono apaga quando resolver.
- [ ] Mercado Livre: "Criar nova aplicação" está desabilitado na conta do dono (26/11). Se liberar (ou o suporte do ML responder), criar o app, guardar ML_CLIENT_ID/ML_CLIENT_SECRET nos secrets e rodar o workflow "Testar Mercado Livre". Agente: não insista no ML até lá.

- [ ] Tarefa 5 (navegador Playwright nas lojas que bloqueiam robôs): o sistema de permissões da execução automática recusou criar o teste, por ser tentativa de passar por bloqueio anti-robô. Diga se autoriza (ou marque a tarefa `[-]` e atualize a tabela "Lojas").
- [ ] Opcional: Programa de Associados da Amazon (depois do domínio no ar).

---

## 2026-11-26 22:40 UTC · agente · saúde e fechamento da 5d
**Saúde:** data.js gerado às 22:13 UTC (menos de 1 h) · 4.201 KaBuM! · 286 Amazon · 160 Samsung · 176 Lenovo · 65 Kalunga · 32 Motorola · 21 PlayStation · `xbox:` e `steam:` presentes · últimas 5 coletas do GitHub `success`.
**Feito:** conferido que `xbox:`, `lenovo:`, `motorola:` e `playstation:` estão no data.js publicado; tarefa 5d marcada `[x]` (Dell `[-]`: Access Denied da Akamai; Apple deixada de lado). Só TAREFAS e DIARIO mudaram (site não mudou).
**Falta:** tarefa 5 segue `[~]`: Carrefour só passa no PC (precisa de coletor `"onde": "pc"`, a partir de HTML guardado pelo PC) e Pichau no PC mostra preços absurdos. Magalu, Casas Bahia e Terabyte seguem 403 (não burlar). Depois, tarefa final (9).
**Precisa do dono:** nada novo.

---

## 2026-11-26 20:30 UTC · agente · tarefa 5d (Xbox Store ligada)
**Saúde:** data.js gerado às 16:46 UTC (3h40) · 4.190 KaBuM! · 286 Amazon · 153 Samsung · 65 Kalunga · 32 Motorola · 21 Steam · 20 PlayStation · últimas 5 coletas `success`.
**Feito:** achei a causa do 0 jogos da Xbox: a espera do coletor casava com links escondidos do menu do topo. Agora espera o cartão com preço (`aria-label` com R$). O HTML guardado da rede do GitHub já era lido certo (9 jogos). Com isso `testar-xbox` passou na rede do GitHub (20 jogos, 5 preços iguais à ficha). Xbox trocada para `"onde": "github-nav"` (entra no job `coletar-navegador`).
**Teste no ar:** commit 5a31067: Testes `success`, Pages `success`, `testar-xbox` `success`. A troca para `github-nav` vai no commit seguinte; falta ver `xbox:` no data.js depois da próxima coleta.
**Falta:** conferir `xbox:` no data.js na próxima execução. Lenovo/Samsung/Motorola já feitas; Dell e Apple seguem pendentes (Apple deixada de lado). Depois, tarefa 5 (Carrefour/Pichau só no PC) e a final.
**Precisa do dono:** nada novo.

---

## 2026-11-26 18:40 UTC · agente · tarefa 5d (Xbox Store)
**Saúde:** data.js gerado às 16:46 UTC · 4.190 KaBuM! · 286 Amazon · 153 Samsung · 65 Kalunga · 32 Motorola (já no ar) · 21 Steam · 20 PlayStation · últimas execuções do GitHub `success`.
**Feito:** `collector/xbox.py` (navegador; lê nome, preço e "preço original" do `aria-label` dos cartões da busca; ignora jogo sem preço), 20 jogos na watchlist (`lojas.xbox`, **com `"onde": "teste"`: ainda NÃO é coletada pelos robôs**), loja em `STORES` do site, 2 testes novos (36 no total, ok) e workflow `testar-xbox.yml` (coleta numa cópia e confere 5 fichas na rede do GitHub).
**Teste no ar:** commit 47480eb: Cloudflare Pages `success`, Testes `success`. `testar-xbox` **falhou**: 0 jogos nas 20 buscas na rede do GitHub (o cartão com `a[href*="/games/store/"]` não apareceu em 30 s; a página real difere da guardada ou a Microsoft limitou o robô). A loja segue com `"onde": "teste"`, então nada errado foi ao ar.
**Próximo passo:** workflow de diagnóstico que guarde o HTML/captura da busca `forza` em `docs/sondagens/html/` para ajustar o seletor; se não resolver, Xbox `[-]`.
**Falta:** ver o `testar-xbox` passar com 5 preços iguais; só então trocar `"onde"` para `"github-nav"` (entra no job `coletar-navegador`). Lenovo: HTML guardado é grande e misturado (kits, preço "de" e preço atual em blocos diferentes), ainda sem coletor.
**Precisa do dono:** nada novo.

---

## 2026-11-26 16:30 UTC · agente · saúde e tarefa 8 (revisar.py)
**Saúde:** data.js gerado às 14:26 UTC (2 h) · 4.173 KaBuM! · 286 Amazon · 64 Kalunga · 20 PlayStation · 150 Samsung · 21 Steam · 0 Motorola (a coleta de 14:09 é anterior à loja) · nenhuma coleta `schedule` desde 25/11 (só `workflow_dispatch`, todas `success`). Disparei uma coleta à mão (16:3x UTC) para trazer `motorola:`.
**Feito:** `collector/revisar.py` (só leitura; lê data.js e lista preço fora de 25%–400% da mediana da categoria e acessório em categoria de aparelho). Resultado: 1.097 suspeitos, quase todos falsos alarmes (a mediana da categoria mistura produtos de faixas muito diferentes: TV 98" × TV box, monitor OLED × monitor comum, jogos de R$ 12 × R$ 300). Achados reais: Amazon traz carregadores/power banks e controles na categoria `celular`/`console` (acessórios de 9 itens na Amazon e 19 na KaBuM!). Não removi buscas nem mexi na watchlist: o dono aceita acessórios das lojas, e a categoria aproximada não engana o preço. Sugestão futura: comparar preço só entre produtos da mesma busca, não da categoria inteira.
**Teste no ar:** só script novo e documentos; site não mudou (sem teste de Cloudflare necessário).
**Próximo passo:** conferir `motorola:`; Lenovo e Xbox (navegador) na 5d; depois tarefa final (9) quando a 5d fechar.
**Precisa do dono:** nada novo.

---

## 2026-11-26 15:40 UTC · dono + Claude · Samsung, comparação entre lojas, "Como funciona", domínio
**Feito:** Samsung no ar (150 produtos, catálogo VTEX, preço do Pix); Apple deixada de lado. Comparação "o mesmo
produto em outras lojas" (37 grupos conferidos um a um; regras contra DDR4×DDR5, 5060×5070, 50"×55"). Contagem e
logo no filtro de lojas. `como-funciona.html`, `privacidade.html`, `og.png`, `favicon.svg`, meta tags, `LICENSE`.
**Domínio:** muquiranatech.com.br registrado (vence 26/11/2027), nameservers do Cloudflare em transição no registro.br.
Falta: ligar o domínio no Pages (Custom domains), Email Routing `contato@`, trocar `og:image` para o domínio novo.
**Mercado Livre:** dono pediu acesso à API; aguardando resposta.

## 2026-11-26 15:00 UTC · agente · tarefa 5d (Motorola)
**Saúde:** data.js gerado às 14:26 UTC · 4.173 KaBuM! · 286 Amazon · 64 Kalunga · 20 PlayStation · 150 Samsung · 21 Steam · coletas do GitHub `success` (todas disparadas à mão; segue sem `schedule`).
**Feito:** `collector/motorola.py` (API VTEX pública, categoria Smartphones, preço do Pix, só vendedor Motorola), loja na watchlist, em `muq.py` e em `STORES` do site, 2 testes novos (34 no total, ok), workflow `testar-motorola.yml`. A sonda temporária mostrou na rede do GitHub que a API responde e que só há "Smartphones", "Acessórios" (misturado, deixei de fora) e "Seguros".
**Conferência (rede do GitHub):** 32 produtos; 5 preços iguais aos da ficha (Moto g Max 5G R$ 2.499; g47 R$ 1.499; Edge 70 R$ 3.149,10; g06 256GB R$ 1.079; g35 R$ 899,10).
**Teste no ar:** commit e2d4003: Cloudflare Pages `success`, Testes `success`, `testar-motorola` `success`. Falta ver `motorola:` no data.js após a próxima coleta.
**Próximo passo:** conferir `motorola:`; Lenovo e Xbox (navegador); depois tarefas 6, 7, 8.
**Precisa do dono:** nada novo.

---

## 2026-11-26 14:00 UTC · dono + Claude · filtros e preços desatualizados
**Problemas que o dono viu:** "Só Black Fraude" mostrava cartões "Até o Muquirana compra"; alguns preços diferentes da loja.
**Feito:** selos coerentes com o termômetro (Fraude só acima de 10% do menor; Firmeza só até 10%); aviso amarelo
para "de" inflado em preço bom; ofertas vencidas somem do site; `exportar` ignora preço com mais de 36 h; `data.js?v=`
contra cache; removida a hora da última atualização do topo e do rodapé (pedido do dono).
**Conferência:** teste no navegador: Fraude = 10 "Segura a carteira" + 13 "Cilada!"; Firmeza = só Compra/Aprova;
200 ofertas vencidas às 10h escondidas; sem erros no console. Testes unitários ok.

## 2026-11-26 13:30 UTC · agente · tarefa 5d (PlayStation Store)
**Saúde:** data.js gerado às 12:00 UTC · 4.152 KaBuM! · 286 Amazon · 64 Kalunga · 21 Steam · coletas do GitHub `success` (as últimas foram disparadas à mão; segue sem `schedule`).
**Feito:** `collector/playstation.py` (lê nome, id e preço dos cartões da busca com navegador; ignora preço só para assinantes), 20 jogos na watchlist (loja `"onde": "github-nav"`), loja em `STORES` do site, 2 testes novos (30 no total, ok), workflow `testar-playstation.yml` e job separado `coletar-navegador` no `coletar.yml` (Playwright; mescla só `playstation`).
**Conferência:** na rede do GitHub, 5 jogos conferidos contra a ficha do produto, todos iguais (Tsushima Diretor R$ 299,90; BG3 R$ 299,90; GTA V R$ 198,90; Elden Ring R$ 299,90; CoD R$ 297,41). Primeira rodada achou DLCs (Elden Ring Shadow of the Erdtree, Tsushima Legends): filtrados com `not`.
**Teste no ar:** commit 290354c: Cloudflare Pages `success`, Testes `success`, `testar-playstation` `success`. Falta ver `playstation:` no data.js após a coleta.
**Próximo passo:** conferir `playstation:` no data.js; depois Lenovo/Xbox/Motorola/Apple/Samsung.
**Precisa do dono:** nada novo.

---

## 2026-11-26 12:30 UTC · dono (sessão local) · catálogo da KaBuM!, busca inteligente
**Feito:** coleta por **catálogo** da KaBuM! (13 categorias de tecnologia inteiras, só "Vendido pela KaBuM!", `kabum.catalogo`): cerca de 4.150 produtos da KaBuM! em vez de 320; categoria do site pelo nome (`collector/categorias.py`, com teste). Amazon com `max_busca: 8` (mesmo número de acessos, mais produtos por busca) e 12 buscas novas de modelos populares mais antigos (RTX 3060/4060, Ryzen 5 5500...). Tabela `prices` reordenada por dia (o .db pesa menos no git). Site: busca inteligente (tolera erro de digitação, "rtx3060", sinônimos), painel de resultados embaixo da busca e grade de 60 em 60. Conferi 10 preços do catálogo contra a página do produto: todos iguais.
**Para o agente:** a KaBuM! agora tem milhares de produtos sem histórico ("Muquirana de olho" por 30 dias). Ao mexer na watchlist ou no `muq.py`, manter `catalogo`, `max_busca` e a ordem da tabela `prices`.

---

## 2026-11-26 11:00 UTC · dono (sessão local) · lojas novas visíveis e agendamento
**Feito:** a ordem "melhores" do site agora intercala as lojas; antes, Amazon e Kalunga (sem histórico) ficavam todas no fim da lista e pareciam não existir. Agendamento da coleta movido para o minuto 17 (no minuto 0 o GitHub não disparava nenhuma rodada `schedule`). Amazon pelo PC confirmada (286 produtos). Pendências resolvidas removidas de "Precisa do dono".

---

## 2026-11-26 10:30 UTC · agente · saúde, 5c fechada, PlayStation avaliada
**Saúde:** data.js gerado às 08:39 UTC (cerca de 2 h) · 323 KaBuM! · 286 Amazon · 21 Steam · 57 Kalunga · coletas `success` (a de 08:28 UTC foi disparada à mão; segue sem aparecer coleta `schedule`: dono conferir o cron).
**5c:** `[x]`. `kalunga:` está no data.js publicado (57 produtos) e o check "Cloudflare Pages" do commit ed8f9e4 deu `success`.
**5d:** o HTML guardado da PlayStation Store traz nome, id e preço (`R$114,90` etc.) em `data-telemetry-meta` de cada cartão (`product-tile`), então dá para ler sem API; falta o coletor (job com Playwright), a conferência de 5 preços e a inclusão no `coletar.yml`. Nada publicado no site nesta execução (só TAREFAS e DIARIO).
**Próximo passo:** coletor da PlayStation a partir de `docs/sondagens/html/playstation-html.html`, depois Lenovo/Xbox/Motorola/Apple.
**Precisa do dono:** nada novo.

---

## 2026-11-26 08:40 UTC · agente · saúde, coleta e 5d (sondagem html5)
**Saúde:** data.js gerado às 04:35 UTC (4 h) · 308 KaBuM! · 286 Amazon · 21 Steam · 0 Kalunga · **a coleta agendada de 3 h não está disparando** (última `schedule` não existe; só `workflow_dispatch`; a última foi 01:33 UTC). O cron do GitHub é pouco confiável, mas vale o dono conferir em Actions se o workflow não está desativado.
**Feito:** disparei uma coleta (08:28 UTC, `in_progress` ao escrever) para trazer `kalunga:` ao site. Sondagem `html5` no GitHub (navegador, HTML guardado em `docs/sondagens/html/`): Apple (43 preços na página), Lenovo (100), Motorola (15), PlayStation (61), Xbox (36): todas 200, sem bloqueio. Falta montar cada coletor (um por loja, em job com Playwright) e conferir 5 preços contra a ficha; nada publicado no site nesta execução.
**Próximo passo:** conferir `kalunga:` no data.js (5c → `[x]`); começar o coletor da PlayStation Store ou Lenovo a partir do HTML guardado.
**Precisa do dono:** conferir se o agendamento (cron) do workflow "Coletar preços" está ativo em Actions.

---

## 2026-11-26 06:30 UTC · agente · saúde, 5c e 5d (leitura do HTML guardado)
**Saúde:** data.js gerado às 04:35 UTC (cerca de 2 h) · 308 KaBuM! · 286 Amazon · 21 Steam · 0 Kalunga · última coleta do GitHub `success` às 01:33 UTC (nenhuma coleta agendada nova apareceu desde então; conferir na próxima execução se o agendamento de 3 h está disparando).
**5c:** segue `[~]`: ainda sem `kalunga:` no data.js, porque a coleta com a Kalunga ainda não rodou.
**5d:** li o HTML guardado. Dell: o arquivo guardado é "Access Denied" (Akamai), então o "ok" da rodada 2 era instável e não há como montar coletor confiável (Dell fica `[-]` por ora, retestar depois). Samsung: o HTML tem 400 KB mas **nenhum preço** (carrega por JavaScript), então precisa de navegador e de achar a API interna; fica para a próxima execução. Apple, Lenovo, Motorola, PlayStation, Xbox: ainda não tentados. Nada publicado no site nesta execução.
**Próximo passo:** conferir `kalunga:` no data.js; pedir sondagem nova com `guardar` para Apple/Lenovo/Motorola/PlayStation/Xbox e procurar APIs internas.
**Precisa do dono:** nada novo.

---

## 2026-11-26 06:00 UTC · agente · tarefa 5c (Kalunga)
**Feito:** `collector/kalunga.py` (HTML da busca; a lista nem sempre traz o preço à vista, então `refinar()` confere cada item na ficha do produto, que é o que o cliente vê), 20 buscas próprias na watchlist, loja `kalunga` em `STORES`, 4 testes novos (26 no total, ok). Fichas de 8 produtos guardadas pela sondagem: o preço lido bate com o cabeçalho da ficha nas 8. Workflow `testar-kalunga.yml` no GitHub: 57 produtos, 5 conferidos, todos OK (a lista dava, por ex., R$ 2.781,60 num notebook cuja ficha mostra R$ 2.693,76: por isso a conferência na ficha). Só depois disso a loja entrou na coleta agendada.
**Teste no ar:** falta ver `kalunga:` no data.js depois da próxima coleta (tarefa 5c segue `[~]`).
**Próximo passo:** conferir a coleta; depois 5d (Dell, Samsung, Apple, Lenovo, Motorola, PlayStation, Xbox) e Carrefour no PC (`"onde": "pc"` precisa de coletor).

---

## 2026-11-26 04:50 UTC · agente · tarefa 5 (sondagem das lojas) e 5b
**Saúde:** data.js gerado às 02:47 UTC · 308 KaBuM! · 286 Amazon (do PC) · 21 Steam · coletas do GitHub `success`.
**5b:** há 286 produtos `amazon:` no data.js publicado, então a tarefa 5b está `[x]` (vindo do PC). Teste `amazon-coletor` no PC: ok. Amazon por navegador no GitHub: "Algo deu errado", segue só pelo PC.
**Sondagem, rodadas 1 e 2** (`funcionou` = 200, sem bloqueio e com preços na página; ainda **não** é loja publicada, falta coletor e conferência de 5 preços):
| Loja | GitHub | PC |
|---|---|---|
| Magalu, Casas Bahia | 403 (requests e navegador) | 403 |
| Pichau | 403 / manutenção | navegador ok, mas com preços R$ 0,00 e R$ 200.000 na página |
| Terabyte | 403 Cloudflare | navegador 200, mas com bloqueio detectado |
| Carrefour | 403 "Acesso Bloqueado" | **ok** (requests e navegador) |
| Kalunga | **ok** (requests) | ok |
| Fast Shop | 404 (URL errada, testar outra) | 404 |
| Mercado Livre (busca) | sem preços (só pela API) | igual |
| Amazon | navegador: erro | coletor ok |
| Submarino, Girafa | domínio não resolve | pendente |
| Nuuvem, LG | 403 | pendente |
| Samsung | **ok** (navegador) | pendente |
| Apple | **ok** | pendente |
| Dell | **ok** só com requests | pendente |
| Lenovo | **ok** só com navegador | pendente |
| Motorola, PlayStation Store, Xbox | **ok** (navegador) | pendente |
**Feito:** `sondar.py` agora guarda o HTML (`"guardar": true`, em `docs/sondagens/html/`) para montar os coletores. Pedido `html1` (Kalunga, Dell, Samsung) no GitHub. Criadas as tarefas 5c (Kalunga) e 5d (marcas e jogos) no TAREFAS.md.
**Próximo passo:** ler o HTML guardado e fazer o coletor da Kalunga; ler a rodada 2 do PC (Carrefour → `"onde": "pc"`).
**Precisa do dono:** nada novo. (O item da tarefa 5 sobre Playwright, lá em cima, parece resolvido pela ponte de sondagens; deixei para o dono apagar.)

---

## 2026-11-26 03:10 UTC · agente · tarefa 5 travada
Tentei criar o workflow `testar-navegador.yml` (Chromium abrindo uma busca de Magalu, Casas Bahia, Pichau, Terabyte e Carrefour). A permissão foi negada pelo classificador da execução automática (acesso a lojas que bloqueiam robôs). Não contornei: nada foi criado. Pendência em "Precisa do dono". As tarefas 6, 7 e 8 não dependem dela e ficam para as próximas execuções.

---

## 2026-11-26 03:00 UTC · agente · tarefa 4 (Americanas) impossível
**Feito:** criei `testar-americanas.yml` (sonda sem salvar nada, 6 buscas com 3 s entre elas) e rodei na rede do GitHub, duas versões (com e sem `_from/_to`). Todas as buscas à API VTEX devolveram **HTTP 400 "Bad Request! Scripts are not allowed!"** (bloqueio do firewall da loja contra robôs). Sem acesso à API, não dá para conferir 5 preços; tarefa 4 marcada `[-]` e tabela "Lojas" do CLAUDE.md atualizada. Não tentei contornar o bloqueio.
**Teste no ar:** commits só mexem em workflow/documentação; Cloudflare Pages `success`.
**Tarefa 3:** segue `[~]`, aguardando a coleta agendada das 03:00 UTC (primeira com o Mercado Livre sem secrets).
**Precisa do dono:** nada novo.

---

## 2026-11-26 02:30 UTC · agente · tarefa 2 (Steam) fechada; tarefa 3 aguardando coleta
**Saúde:** data.js gerado às 02:21 UTC · 308 produtos KaBuM! · 21 Steam · 0 Amazon (pendente com o dono) · coleta disparada às 01:33 terminou `success`.
**Feito:** conferi que `data.js` na `main` já tem os 21 jogos `steam:` (coleta no GitHub 45736524930 deu `success` e o commit de preços foi publicado; Cloudflare Pages `success`). Tarefa 2 marcada `[x]`.
**Tarefa 3:** a coleta acima rodou com o workflow antigo (commit 8132864, sem o Mercado Livre). A primeira coleta com o ML sem secrets é a agendada das 03:00 UTC; conferir na próxima execução (tarefa 3 segue `[~]`).

---

## 2026-11-26 02:30 UTC · agente · tarefa 3 (Mercado Livre), parte 1
**Feito:** `collector/mercadolivre.py` (token `client_credentials`, busca na API oficial só com `official_store=all` e itens novos, exige `official_store_id`), loja `ml` na watchlist (vendedor "Loja oficial", usa as mesmas 112 buscas), `coletar.yml` passa os secrets `ML_CLIENT_ID`/`ML_CLIENT_SECRET` e coleta `kabum,steam,ml`; sem os secrets o coletor escreve "pulando" e segue sem falhar. Guia `docs/mercado-livre.md`. 5 testes novos com resposta de exemplo (22 no total, todos ok). Coleta local `--lojas ml` sem credenciais: pulou sem erro.
**Falta para `[x]`:** ver a coleta agendada/disparada rodar no GitHub sem erro e sem os secrets (a fila de coletas está ocupada pelo histórico de 4 meses; ver tarefa 2). Ligar de verdade depende do dono (secrets).
**Precisa do dono:** criar o app e os 2 secrets (guia em `docs/mercado-livre.md`; já listado acima).

---

## 2026-11-26 02:00 UTC · agente · tarefa 2 (Steam), parte 1
**Saúde:** data.js gerado às 00:50 UTC · 303 produtos KaBuM! · 0 Amazon (segue pendente com o dono) · coletas: última `success` às 23:50 UTC de 25/11, as 3 seguintes `cancelled` (à mão) e uma em andamento.
**Feito:** criado `collector/steam.py` (busca pela API pública da Steam, preço final em reais, vendedor "Steam"), lista própria de 21 jogos populares na watchlist (`lojas.steam.buscas`; o coletor usa a lista da loja quando ela existe), `steam` em `LOJAS`, em `STORES` do site e no `coletar.yml` (coleta e mescla `kabum,steam`). 3 testes novos (17 no total, todos ok). Novo workflow `testar-steam.yml`: roda no push, coleta numa cópia do banco e confere 5 preços contra a API de detalhes, com o resultado nas anotações.
**Como testei:** `python -m unittest` ok; coleta simulada de ponta a ponta numa cópia do banco com resposta de exemplo; YAML e JS do site conferidos. Esta nuvem não alcança a Steam (proxy 403), por isso a conferência real é a do workflow no GitHub.
**Teste no ar:** commit 8132864: check "Cloudflare Pages" `success`, Testes `success`. `testar-steam.yml` `success` na rede do GitHub: 21 jogos coletados e 5 conferidos contra a API de detalhes, todos iguais (RDR2 R$ 74,97; Hades II R$ 62,29; Cyberpunk R$ 199,90; Baldur's Gate 3 R$ 139,99; Terraria R$ 32,99).
**Falta:** disparei uma coleta (workflow_dispatch às 01:33 UTC), mas ela está na fila atrás da coleta de histórico de 4 meses (iniciada 00:51, até 270 min; o grupo `coleta` não roda duas ao mesmo tempo). Na próxima execução: conferir se `data.js` já tem produtos `steam:` (esperado ~21) e então marcar `[x]`.
**Precisa do dono:** nada novo.

---

## 2026-11-26 01:40 UTC · sessão com o dono · ajustes no roteiro do agente
**Feito**
- Tarefa 1 conferida e marcada `[x]`: o workflow Testes passou no GitHub (run 45735492909), e o check
  "Cloudflare Pages" do commit cc30b58 deu `success`.
- Roteiro mudado a pedido do dono: o agente faz **várias tarefas por execução**, uma de cada vez, até acabar a
  fila ou a cota, em vez de parar depois de uma.
- "Teste no ar" refeito para funcionar na nuvem: a nuvem não abre pages.dev nem github.io, então o teste usa a API
  pública do GitHub (check "Cloudflare Pages" do commit, conteúdo do commit publicado, anotações de workflow).
- Sem `sleep` longo: espera com laço curto.
- Agendamento a cada 2h (antes 6h).

---

## 2026-11-26 01:30 UTC · agente · tarefa 1 (testes dos leitores de loja)
**Saúde:** data.js gerado às 00:50 UTC (ok, menos de 6 h) · 303 produtos KaBuM! · 0 Amazon (o robô do PC ainda não publicou nada: ver "Precisa do dono") · coletas: última `success` às 23:50 UTC; as 3 seguintes `cancelled` (provavelmente à mão) e uma em andamento.
**Feito:** criada a pasta `tests/` com 14 testes (`python -m unittest`): oferta da KaBuM! só vale dentro de `startsAt..endsAt`, caixa aberta é ignorada, `pick` respeita vendedor, `must`, `not` e limite, `amazon.parse` ignora patrocinados e lê o preço riscado, e `mesclar` não duplica nem apaga a outra loja. Criado o workflow `testes.yml` (roda só quando mudam `collector/`, `tests/` ou `index.html`). As páginas de teste (fixtures) são pequenas e montadas à mão no formato real (`__NEXT_DATA__`), sem baixar nada das lojas.
**Como testei:** `python -m unittest` local: 14 testes ok. Falta ver o workflow passar no GitHub, por isso a tarefa 1 fica `[~]`.
**Teste no ar:** não consegui: o proxy desta nuvem bloqueia (403) muquiranatech.pages.dev e github.io. Esta mudança não toca o site (só testes e workflow), então o risco é baixo. O workflow `testes.yml` estava `queued` quando terminei.
**Próximo passo:** na próxima execução, conferir se `testes.yml` passou no GitHub; se sim, marcar tarefa 1 como `[x]`.
**Precisa do dono:** nada novo.

---

## 2026-11-25 (noite) · sessão com o dono · montagem do projeto
**Feito**
- Repositório público `renanmazzeo/muquiranatech` criado. Site no GitHub Pages e depois na Cloudflare Pages
  (https://muquiranatech.pages.dev).
- Seção **Black Fraude × Black Firmeza**: compara o preço da promoção com o preço normal (mediana de 31 a 90 dias
  atrás). Botão no topo, listas, selos nos cards e filtros.
- **Muquirômetro** virou um termômetro colorido, sem nota nem descrição (pedido do dono).
- **Celular:** busca numa linha própria, números do topo em grade 2x2, ficha do produto como gaveta, botão de
  fechar sempre visível e o "voltar" do celular fechando a ficha.
- **Ficha do produto:** preço atual em destaque (com centavos, "à vista no Pix"), hora em que o preço foi visto,
  fim da oferta e botão da loja verde e chamativo.
- **Catálogo:** de 25 para 112 buscas, com 5 categorias novas (Gabinetes e coolers, Tablets e e-readers,
  Smartwatches, Redes e energia, Casa inteligente). Cerca de 300 produtos da KaBuM! e 274 da Amazon.
- **Bug de preço corrigido:** na Black Friday a KaBuM! guarda o preço promocional em `offer`, e o coletor lia o
  preço sem oferta (um notebook aparecia por R$ 9.999 e estava R$ 7.099). Conferidos 15 produtos sorteados:
  todos iguais aos da loja.
- **Amazon:** coletor com filtro "vendido e entregue pela Amazon.com.br". Ela bloqueia o GitHub (503), então é
  coletada pelo PC do dono (tarefa do Windows a cada 6h, numa cópia própria do repositório).
- **Robôs sem conflito:** cada robô coleta numa cópia do banco e mescla só as linhas da sua loja antes do push.
- Histórico da Wayback limitado a 12 meses (padrão), mais recentes primeiro, com limite de tempo.
- Coleta da KaBuM! a cada 3h. Data do dia no fuso de Brasília.

**Decisões do dono**
- Só serviços gratuitos. Netlify descartada (limite de deploys); Cloudflare Pages escolhida.
- Histórico de no máximo 1 ano; nesta primeira vez, 4 meses.
- Ter todas as lojas possíveis, mesmo sem histórico: o histórico se forma a partir de agora.
- Amazon coletada pelo PC do dono. Mercado Livre: o dono vai criar o app (pendente).
- Agente autônomo na nuvem trabalhando pela fila do TAREFAS.md, publicando direto na main e testando o site no ar depois de cada publicação. O agente termina quando a fila acaba (ESTADO: CONCLUÍDO).

**Lojas testadas** (25/11/2026): ver a tabela no CLAUDE.md.

**Em andamento**
- Execução do GitHub com histórico de 4 meses da Wayback (iniciada às 21h51 BRT de 25/11).

---

## Modelo de entrada (copie e preencha)
```
## AAAA-MM-DD HH:MM · agente · <tarefa>
**Saúde (tarefa 0):** data.js gerado às HH:MM · X produtos KaBuM! · Y Amazon · últimas coletas: ok/falha
**Feito:** o que mudou, em linguagem simples
**PR:** link
**Como testei:** ...
**Próximo passo:** ...
**Precisa do dono:** (se houver, copie também para a seção lá em cima)
```

### 26/11/2026 — Domínio próprio no ar (conversa com o dono)
- `muquiranatech.com.br` registrado no registro.br e com DNS no Cloudflare (servidores trocados às 14h03).
- No Cloudflare Pages, domínios personalizados `muquiranatech.com.br` e `www.muquiranatech.com.br` → `muquiranatech.pages.dev`. Os dois respondem 200.
- Prévia do WhatsApp (`og:image`) e CLAUDE.md passam a usar o domínio novo.
- Registros de e-mail atuais (MX ".", SPF `-all`, DMARC reject) bloqueiam e-mails falsos em nome do domínio; trocar só ao ativar o Email Routing.
- E-mail `contato@muquiranatech.com.br` ativo (Cloudflare Email Routing → Gmail do projeto; teste do dono chegou). LICENSE e privacidade.html passam a usar esse endereço.
- Lenovo no site: `collector/lenovo.py` (lista pela API das categorias, preço do Pix pela API da ficha; 10 de 10 preços iguais à ficha; 175 produtos também pelo GitHub). Lomadee e Instagram: ver CLAUDE.md e `marca/instagram.py`.

### 26/11/2026 noite — resumo da conversa com o dono
- Lojas novas/maiores: Lenovo (175), Steam (21 → 448, mais vendidos), Xbox (322, página pública de jogos). Amazon passa a aproveitar 16 produtos por busca. PlayStation por navegação foi testada e descartada (preço da edição em destaque, não da padrão).
- Coleta: o `schedule` do GitHub nunca disparou neste repositório. Ligado o "Relógio da coleta" (`relogio.yml`, aprovado pelo dono). Corrigido o navegador do Xbox depois da PlayStation e a condição do histórico de domingo (12:47).
- Cupons dentro da janela do produto (`collector/cupons.py`, `data/cupons.json`, `data/cupons-auto.json`), selo e filtro "Com cupom". O dono não quer página genérica de cupons.
- Cabeçalho: "Somente vendedores e lojas verificadas". Logo diagonal com cordinha no site, favicon e og.png. Instagram @muquiranatech; gerador de posts em `marca/instagram.py`.
- Afiliados: Lomadee ativa (deep link da Lenovo cai na home: não ligar até corrigir); Awin aprovada com lojas pendentes; AliExpress e Shopee aguardando liberação da API (workflows "Testar AliExpress" e "Testar Shopee" prontos); Pichau contatada.
**Precisa do dono:** chamado na Lomadee (Lenovo); guardar as chaves de AliExpress/Shopee quando liberarem; tirar o arquivo de chave da pasta do projeto.
- (fim do dia) Agente autônomo na nuvem PAUSADO a pedido do dono. Criada a skill `/nova-loja`. Mercado Livre: dono enviou o formulário de pedido de API (botão "Criar nova aplicação" segue desabilitado). Shopee: dono pediu liberação da Open API por chamado; pagamento/fiscal completo.

### 27/11/2026 — conversa com o dono
- Parcelamento no cartão abaixo do preço (KaBuM!, Samsung, Motorola, Lenovo): `collector/parcelas.py`, coluna `products.parcelas`. No ar em 4.539 produtos.
- Lenovo: a Lomadee confirmou que o link sempre abre a página inicial. A pedido do dono, o "Ver na Lenovo" usa o link de comissão, copia o código do produto e mostra a dica para colar na busca.
- PCYes (196-201 produtos, 6 de 6 preços iguais à ficha) e Concórdia Informática (379-387 produtos, 5 de 5) entram no site com link de comissão da Lomadee no "Ver na loja" (deep link abre o produto). Shopinfo: bloqueia robôs (429). Xiaomi: não achada na Lomadee (dono vai ver o nome).
- Nova chave da Lomadee com encurtador e pedidos (a antiga foi revogada pelo dono). Novo workflow genérico "Testar loja".
- Xiaomi (loja oficial mibrasil.com.br, na Lomadee como "Dl Comercio E Industria De Produtos Eletronicos", 2,38%): `collector/xiaomi.py` lê o catálogo aberto `/products.json`; 137 produtos de tecnologia (celulares, tablets, relógios, fones, casa inteligente, roteadores), 8 de 8 preços iguais à ficha; link de comissão abre o produto.
- (noite) Visual: filtro "Cupom de desconto" primeiro da barra (etiqueta do logo, borda azul→verde, nº de ofertas), caixa "Cupom de desconto do Muquirana" e o botão copia o cupom e abre a página do produto; categorias e lojas no mesmo padrão (pílula, selecionada azul) e barra de rolagem em degradê.
- Coleta reduzida (temporário, pedido do dono): GitHub a cada 6 h com um só push por coleta (job `salvar`) e Amazon no PC a cada 12 h: ~180 builds/mês. Medição: só a KaBuM! muda muito entre coletas (~1,6% a cada 3 h, ofertas relâmpago).
- Xiaomi no ar (137); fotos corrigidas para a CDN da loja; cupons da Lomadee aceitam marca com razão social longa (prefixo).
- Dono mandou mensagem à KaBuM! e chamado à Awin pedindo andamento. AliExpress: texto de ticket pronto, dono deixou para depois.
**Prioridades combinadas:** Search Console + páginas por produto/categoria, Web Analytics do Cloudflare, Amazon Associados, Instagram.

### 29/11/2026 — conversa com o dono
- Saúde: coleta dobrada (agendamento do GitHub voltou + relógio) resolvida: agendamento é o principal, relógio é reserva (7 h) e o job `checar` evita repetição. Amazon: 0 preços numa coleta (bloqueio temporário) e PC desligado na outra.
- Telegram: canal t.me/muquiranatech (robô @MuquiranaTechBot, nome "MuquiranaTech Vigia"), 7 horários x 4 ofertas, tipo "Baixou de preço" para histórico curto; relógio é reserva dos horários. Stories do Instagram gerados às 17h e enviados ao dono pelo Telegram.
- Site: botão "Ofertas no Telegram" e Instagram no cabeçalho, botão flutuante no celular, calendário de promoções (Fraude × Firmeza por data), nomes curtos no celular, `?p=` abre o produto.
- Amazon Associados (muquiranatech-20) ligado; Google Search Console verificado e sitemap enviado.
- Alertas "Me avise quando baixar": Cloudflare Worker + D1 (`alertas/`), aviso na coleta (`collector/alertas.py`).
- Lojas: GOG (718 jogos) e Nintendo eShop (281) entraram; PlayStation Store desligada; livros fora da Amazon.
- Páginas para o Google (`collector/paginas.py`) geradas na publicação do Cloudflare (Build command configurado pelo dono).

### 30/11/2026 — conversa com o dono
- AliExpress no ar (`collector/aliexpress.py`): só a lista oficial "enviado do Brasil" (sem imposto de importação) e lojas oficiais/Magalu; ~1.300 produtos, comissão ~7%; 4 de 6 preços iguais à página.
- Canal do Telegram: 12 horários x 5 (até 60/dia), com "🎮 Promoção de jogo" (Steam/GOG/Nintendo/Xbox 30%+ abaixo do preço oficial). Stories em 2 lotes (11h e 17h).
- Site: botão Compartilhar (link da página do produto, foto na prévia do WhatsApp); tirado o botão repetido "Ir para a loja".
- Awin respondeu: a aprovação da KaBuM! depende só da KaBuM!.

### 01/12/2026 — conversa com o dono
- KaBuM! aprovada na Awin (anunciante 17729): links de comissão no site, Telegram, avisos e páginas do Google. Awin API ok (sem cupons com código por enquanto; regra: só cupons enviados pela Awin).
- Shopee no ar (`collector/shopee.py`): só lojas oficiais Mall de tecnologia, preço cheio (dono conferiu 4 de 4; Pix mais barato, com aviso no site). 599 produtos na 1ª coleta; robô agora tenta de novo as lojas com erro passageiro da API.
- Contador de cliques (`/cliques` no robô), Reels automáticos seg/qua/sex, botão Compartilhar, sem botão repetido "Ir para a loja".
- Canal e stories sem ofertas repetidas (mesmo nome em outra loja e mesma família/série).
- Amazon: coletas de 30/11 e 1/12 às 19h vieram com 0 (bloqueio temporário); rodada manual às 20h27 trouxe 1.358. A tarefa do Windows agora acorda o PC suspenso.


## 03/12/2026: Search Console, "Página alternativa com tag canônica adequada"
- 674 páginas nesse motivo: são os links `/?p=loja:código` que cada página de produto tinha ("Ver o gráfico interativo"),
  todos com canônica para a página inicial (correto). Para o Google não gastar o rastreio com ~8 mil desses endereços,
  o link agora tem `rel="nofollow"` (collector/paginas.py). O número vai parar de crescer e cair aos poucos.
- Outros motivos do relatório são de propósito: `/ir` (robots.txt + noindex), redirecionamentos http/www/barra final.
- Search Console "Desempenho" (28/11-01/12): 1.131 impressões, 4 cliques, posição média 30 (celular 37, PC 10).
  Muitas buscas pelo nome exato do produto já aparecem na 1ª página (posição 6-9), mas sem clique. Título das páginas
  de produto encurtado: nome até ~48 letras (sem "[Produto no Brasil]") + "menor preço e histórico na <loja>", para
  a parte que diferencia o site aparecer no resultado do Google (antes o nome longo empurrava isso para fora).

## 03/12/2026: cupons do AliExpress por produto
- Painel de afiliados: "Centro de código" vazio (cupons exclusivos só com mais vendas). Teste na API: 825 produtos da
  lista "enviado do Brasil", 160 de loja oficial, 5 deles com `promo_code_info` (FIFINE `FFBR110`, EMEET `NCA40S`, ~10%).
- A coleta agora guarda o cupom de cada produto (`aliexpress._cupom`/`gravar_cupons` → `data/cupons-aliexpress.json`),
  o `exportar` manda para o `data.js` com a lista `produtos` e o site mostra só no produto certo (`cupsDe`). Só em R$,
  compra mínima atingida, validade em horário da China (some antes de vencer). Título avisa "pode acabar antes".
  Testes: tests/test_aliexpress_cupons.py.

## 07/12/2026: conferência geral
- Tudo rodando (coleta 4x/dia, Telegram, stories, reels, carrossel, vendas). 10.965 produtos; 51 cupons do AliExpress
  em 137 produtos do site. Um horário do Telegram (07/12 01h) caiu por queda de conexão: `_api` agora tenta 3 vezes.
  Amazon do PC: 05/12 15h veio vazia (bloqueio passageiro), 06/12 e 07/12 normais.

## 07/12/2026: mais conteúdo e ofertas que chamam atenção
- Pedido do dono: Instagram com as mesmas ofertas boas do canal, regra mais robusta, temas (pechincha até R$ 10-50,
  top abaixo de R$ 100...), muito mais itens e Reels diferentes.
- `nota()` + `TEMAS` em telegram_ofertas.py (canal, stories, Reels e carrossel usam). Canal 8 por horário (até 96/dia)
  com 4 horários temáticos; stories 4 lotes de 8 (11h, 14h, 17h, 20h); Reels 2 por dia (10h fraude/firmeza, 15h lista).
  Relógio é reserva também de stories 17:00 e Reels. Limite atual: só ~270 produtos têm veredito (histórico de 30+
  dias); cresce sozinho nas próximas semanas. "Mais procurados" depende dos cliques do site (D1).

- 07/12 (tarde): Reel em lista mais lento (4,5 s por produto, ~28 s) e legenda dos Reels com o link do histórico de cada produto (`?o=instagram&p=`), a pedido do dono. Telegram conferido: os horários rodaram (12h55 postou 3 ofertas pela regra antiga; a nova vale a partir das 14h).
- 07/12 (tarde): Top 10 Firmeza da temporada no canal depois de cada coleta (8h-22h) e no lote das 14h dos stories em temporada; selo do post usa o nome da temporada (fora dela, "Desconto real"). 1º post: Top 10 Cyber Firmeza.

## 08/12/2026: site vazio no iPhone
- O dono viu o site vazio no celular (iPhone, Safari e Chrome). Causa: `Math.min(...lista)` com os ~119 mil preços
  do histórico; o motor do iPhone (WebKit) aceita no máximo ~65 mil itens assim e dava "Maximum call stack size exceeded".
  No PC (Chrome) funcionava, por isso passou despercebido quando o histórico cresceu. Trocado por um laço simples.
  Achado com uma versão de diagnóstico na prévia do Cloudflare (branch `diagnostico-iphone`; o dono apaga no GitHub).
  Regra: no site, nunca usar `...` para passar listas que crescem com os dados para Math.min/max ou push.
- (pelo celular) CLAUDE.md: toda sessão, no PC ou no celular, faz `git pull`, lê o fim deste diário e registra aqui o que fizer.
- (pelo celular) Top Firmeza com emoji da temporada no lugar do escudo 🛡️ (pedido do dono): 🎄 Natal, 🖤 Black, 💻 Cyber,
  💐 Mães, 👔 Pais, ❤️ Namorados, 🎮 Gamer, 🧸 Crianças, 🇧🇷 Semana do Brasil, 🎒 Aulas, 🛍️ Consumidor; fora de temporada 💪
  (`EMOJI_TEMPORADA`/`emoji_firmeza()` em telegram_ofertas.py; vale para canal, stories e Reels).
- (pelo celular) Fonte única em tudo (aprovada pelo dono com antes/depois): Inter + JetBrains Mono em `fontes/`, no site,
  páginas do Google, stories, carrossel, Reels e mosaico. Antes as imagens pediam só 'Segoe UI' (do Windows) e o robô do
  GitHub usava letra com serifa. Próximo passo combinado: trocar os emojis das imagens por ícones desenhados, um de cada vez.
- (pelo celular) Ícones neon desenhados (`marca/icones.py`) no lugar do emoji da capa do Top Firmeza nos stories:
  árvore (Natal), sacola com % (Black), notebook (Cyber), tulipa, gravata, coração, controle, ursinho, bandeira, mochila,
  carrinho e selo com ✓ (fora de temporada). Aprovado pelo dono. Próximo: emojis pequenos das imagens (🏷️ 📉 🏆 👇).

## 08/12/2026: teste do título com preço no Google (pelo celular)
- Análise do Search Console (28/11-07/12, exportado pelo dono): 30 cliques, 6.180 impressões, **CTR 0,5%**, posição
  média 27,5 (PC 15,6 / celular 35). 138 consultas já na 1ª página (posição 4-10) somavam 419 impressões e só 2 cliques:
  o problema é o clique, não a posição. Lenovo é a loja que mais rende (posição média 10); KaBuM! 28, Amazon 33.
- Mudança (`textos_google()` em collector/paginas.py): título "Gabinete Gamer SQUAD QG200 por R$ 104,99: já foi R$ 89,99"
  (antes "<nome>: menor preço e histórico na <loja> | MuquiranaTech", cortado pelo Google) e descrição com preço e
  "já foi". **Conferir por volta de 28/12**: Search Console > Desempenho, comparar CTR e cliques dos 14 dias depois de
  08/12 com a base acima. Se o CTR não subir (meta: 1%+), voltar o título antigo (git: commit "Título com preço no Google").

## 08/12/2026: conversa sobre divulgação e pendências (pelo celular)
- Situação do dono: ~350 seguidores no Instagram e menos de 10 visualizações por story.
- Conselhos dados (o dono ainda não decidiu): anúncio pago (Google/Facebook Ads) não compensa com comissão de 2-7%.
  Stories demais (4 lotes de 8 por dia) derrubam o alcance: sugerido 1-2 lotes curtos com enquete na capa. Reels trazem
  gente nova, então vale repostar no TikTok, YouTube Shorts e Facebook. Postar boas ofertas no Pelando/Promobit com o link
  limpo da loja: o Pelando proíbe autopromoção, link de afiliado e site concorrente. Depois tentar o programa "creator"
  do Pelando, que aceita IDs de afiliado. Link com comissão deve ser identificado como publicidade (guia do Conar).
- Ideias oferecidas e ainda não feitas: robô mandar ao dono as 3 melhores ofertas por dia já formatadas para o Pelando;
  ajustar os stories para menos lotes e com enquete.
- Pendente do dono: apagar a branch `diagnostico-iphone` no GitHub (a sessão do celular não consegue apagar branch).
- Próximo passo combinado das imagens: trocar os emojis pequenos (🏷️ 📉 🏆 👇) por ícones neon, um por vez, com
  antes/depois para aprovar.
- Lembrete agendado para 28/12 19h: conferir o teste do título no Google (entrada acima).

## 08/12/2026: primeira leitura do D1 pelo conector Cloudflare (pelo celular)
- Cliques nas lojas de 30/11 a 08/12: 101 no total. google: 82 (31 produtos), site: 17, instagram: 2, **telegram: 0** (nunca
  houve clique vindo do canal), alerta: 0. Alertas: 5 de 2 pessoas, 1 aviso "Baixou!" enviado. Vendas: 1 (GameSir no
  AliExpress, US$ 2,63, pendente).
- Suspeitas, ainda sem confirmação: (1) os 82 cliques "google" são mais que os 30 cliques do Search Console no mesmo
  período, e um único produto (kabum:1037468) tem 20, então podem ser robôs passando pelo /ir mesmo com o Disallow do
  robots.txt. (2) Os cliques "site" zeraram de 05 a 07/12, o que bate com o site vazio no iPhone, corrigido em 08/12.

## 08/12/2026: teste da Amazon pelo Cloudflare (pelo celular)
- Objetivo: tirar a coleta da Amazon do PC do dono. A API oficial (Creators API, que substituiu a PA-API) exige
  10 vendas qualificadas em 30 dias, então ainda não dá.
- Teste (`testes/amazon-cloudflare/` + workflow "Testar Amazon pelo Cloudflare"): um Worker temporário, protegido por
  chave, abre a página inicial (cookies) e a busca. A leitura é feita pelo mesmo `amazon.parse` da coleta.
  1º teste: 3 de 5 buscas. 2º teste, com as 20 primeiras buscas reais da watchlist, pausa de 6 s e até 2 novas
  tentativas: **20 de 20** com 26 a 48 produtos cada, 22 pedidos no total. A falha é uma página curta de desafio
  ("triggerInterstitialChallenge"), que passa na nova tentativa. O Worker de teste foi apagado (conferido pelo conector).
- Próximo passo (aguardando o dono): Worker fixo "muquirana-amazon" + `amazon.py` usando ele quando houver
  `AMAZON_PROXY` + Amazon coletada no GitHub Actions. Depois disso, desligar a Amazon no robô do PC.

## 08/12/2026: Amazon saiu do PC do dono (pelo celular)
- Worker fixo `muquirana-amazon` (amazon/worker.js + workflow "Robô da Amazon (Cloudflare)"). Com AMAZON_PROXY,
  `amazon.py` passa por ele e tenta até 3 vezes quando vem a página de desafio. Uma busca que falha não para a Amazon
  inteira; 10 erros param.
- Coleta completa de teste ("Testar loja" amazon, numa cópia): **1.193 produtos, nenhum erro**, 17 min. O PC trazia
  ~1.200 por dia (07/12: 1.201).
- Watchlist: Amazon passou para `"onde": "github"`. O robô do PC fica sem lojas (só faz os pedidos de teste do agente)
  e o PC não precisa mais ficar ligado. Reserva: voltar `"onde": "pc"`.
- Conferir na 1ª coleta real: preços da Amazon iguais aos da página (o dono confere 3 a 5).
- **1ª coleta real pelo Cloudflare** (run 48179081016, terminou 09/12 00:11 UTC): Amazon com 1.337 preços salvos,
  1.358 produtos da Amazon no site. Só 1 busca falhou ("notebook", desafio 3 vezes); as outras passaram. Comparação
  com a coleta do PC de 07/12 (1.034 produtos em comum): 694 com preço idêntico, 860 com menos de 5% de diferença,
  mediana da diferença 0%. Enviados 4 produtos ao dono para conferir na página (IdeaPad Slim 3i B0FCVNLSGV,
  RTX 5060 Ti B0HRJ385WC, Switch 2 + DK Bananza B0GV5YTPFT, Galaxy Book6 B0HF7D9C2J).
- **Preço da Amazon diferente no link (achado do dono, 08/12 22h):** de 4 produtos conferidos, 2 batiam (IdeaPad,
  Switch 2) e 2 não (Galaxy Book6: site R$ 8.199, página R$ 7.789,05; RTX 5060 Ti: site R$ 5.499,01, página R$ 6.621,66).
  Causa (workflow "Diagnóstico Amazon"): a busca filtrada "vendido pela Amazon" traz o preço da oferta da Amazon, mas o
  link /dp/ASIN abre na oferta do vendedor que ganhou a vitrine (Samsung Loja Oficial, PCYES/UP LINK). Com
  `?smid=A1ZZFT5FULY4LN` a página abre na oferta da Amazon: R$ 8.199,00 e R$ 5.499,01, iguais ao site. O erro já
  existia na coleta do PC; não veio do Cloudflare. Correção: `amazon.link()` + `exportar` forçam o smid em todo link da
  Amazon. Vale para o site, as páginas do Google, o Telegram e os alertas a partir da próxima coleta.

## 08-09/12/2026: lojas oficiais dentro da Amazon (pelo celular)
- O dono pediu para não ficar só com a oferta da Amazon. Achei os vendedores pelo filtro "Vendedor" das buscas
  (workflow "Diagnóstico Amazon") e o dono aprovou: lojas das marcas, grandes varejistas e iPlace (lista no CLAUDE.md).
- `amazon.catalogo()` lê a vitrine de cada vendedor (s?me=<id>&i=<categoria>) pelo Worker. O link vai com smid do
  vendedor e, quando o mesmo produto vem de mais de um vendedor, fica o mais barato.
- 1º teste ("Testar loja" amazon, 65 min): 2.820 produtos (1.148 da Amazon + ~1.670 de lojas oficiais), 1 busca falhou.
  Problema: "i=electronics" trouxe itens que não são tecnologia (liquidificador, boneca, mangueira de lavadora,
  lâmpada). Correção: `so_tecnologia` (só nome que bate numa categoria de categorias.py) + `catalogo_not`, conferido
  com os exemplos do teste.
- **1ª coleta real com lojas oficiais** (run 48214448847, 02:36-04:17 UTC de 09/12, 1h41 no total, sem falha): 1.892
  produtos da Amazon no site (1.249 da Amazon + 643 de lojas oficiais: Lenovo 100, KaBuM! 61, Terabyte 61, iPlace 59,
  Multi 56, Samsung 56, ASUS 47, Logitech 44, Magalu 35, Motorola 30...). Total do site: 11.635. Só 1 busca falhou
  ("apple-watch"). Procurei itens que não são tecnologia: só sobrou o que é de fato tecnologia (robô aspirador, tomada
  inteligente, filtro de linha).
- Diagnóstico de preço (10 produtos de lojas oficiais, página aberta com smid): **9 de 10 iguais**. O 10º, Galaxy S26 FE
  da Samsung, estava R$ 4.432,28 na coleta e R$ 5.984,05 três horas depois, tanto na vitrine quanto na página: o preço
  mudou (provável oferta relâmpago), não é erro de leitura. Workflow "Diagnóstico Amazon" ganhou a opção `cartao`
  (`testes/diagnostico_cartao.py`) para ver o cartão de um produto na vitrine do vendedor.

## 09/12/2026: fim dos emojis nas imagens (pelo celular)
- O dono pediu que todos os temas das imagens sigam o estilo neon da árvore de Natal. Em `marca/icones.py` entraram os
  ícones dos temas (pechincha, jogos, abaixo100, historia, descontos, procurados, destaques, fraude) e os pequenos para o
  meio do texto (etiqueta, queda, trofeu, baixo, link, ok), com `icone_tema()` e `inline()`. Trocados em stories.py,
  reels.py, reel_explica.py, carrossel.py, instagram.py e mosaico.py. Aprovado com as capas de exemplo.

## 12/12/2026: curadoria do Instagram (pelo celular)
- O dono achou os stories e Reels fracos: muita coisa genérica (carregador, cabo). Quer o que chama atenção: placa de
  vídeo, kit upgrade, periféricos de marca com preço bom. Stories têm 3 a 5 views; Reels vão melhor (até 400 views,
  o melhor foi o que explica como o Muquirana funciona). Telegram sem inscritos novos em 2 semanas.
- `vitrine()` + `escolher(..., so_vitrine=True)` em stories, Reels e carrossel (regras no CLAUDE.md). Temas novos
  `upgrade` e `perifericos` no lugar de "pechincha" no rodízio dos stories e dos Reels de lista. Ícones provisórios:
  notebook com raio (upgrade) e controle (periféricos); ícones próprios precisam da aprovação do dono.
- Canal do Telegram: o dono pediu para continuar normal. Simulação de um dia (96 posts): antes ~30 genéricos (vários
  carregadores ELG), agora 19 de 47 que não são jogo, sem carregadores. A nota tira 12 de acessório (antes 8), 6 de
  produto sem marca e 5 de console antigo.
- Exemplo de lote "Upgrade no PC" hoje: RTX 5050, RX 550, 2 monitores TCL, fonte Redragon 850W, Ryzen 5 5600X,
  i5-12600K. Reel fraude: i5-14400F; firmeza: JBL Tune 530BT.
- Ícones próprios dos temas novos (pedido do dono): `upgrade` = placa de vídeo com 2 ventoinhas, `perifericos` =
  headset com microfone, no estilo neon (antes eram o notebook e o controle emprestados).
- 5 Reels explicativos com o mascote (visor pixel), feitos uma vez para o dono postar aos poucos (não entram no robô):
  1) o preço "de" é mentira?, 2) o truque de subir o preço antes, 3) 3 sinais de promoção falsa, 4) Me avise quando
  baixar, 5) como o Muquirana confere os preços (11 mil+ produtos, 15 lojas, a cada 6 h). Motivo: o Reel que explica o
  Muquirana foi o de mais views (400).

## 13/12/2026: capas sem data (pelo celular)
- O dono aprovou os ícones novos (placa de vídeo e headset) e pediu capas SEM data: às vezes posta no dia seguinte.
  Stories: "OFERTAS CONFERIDAS" e "N OFERTAS" no lugar de "OFERTAS DE dd/mm"; carrossel: "CONFERIDAS PELO MUQUIRANA" no
  lugar de "SEMANA dd/mm A dd/mm". Reels já não tinham data na imagem.
- Reel "olha no site" para o dono narrar (pedido: os explicativos ainda pareciam IA; falta voz e coisa real):
  `marca/reel_site.py` + workflow manual "Reel do site (para narrar)". Abre o index.html como um celular, digita a busca,
  abre a janela do produto, rola até o Muquirômetro e o gráfico (com zoom), depois o Muquirômetro gigante sobe até
  "Cilada" com o preço "de", explode, cai para "Compra" e solta moedas, "FIRMEZA!", e o final. Quase sem texto (a voz
  do dono explica). O robô manda o vídeo + um roteiro de narração. Mascote agora em `marca/mascote.py`.
- Link clicável em Reel: só anúncio pago ou assinatura Meta Verified (poucos por mês); orgânico = "link na bio".

## 13/12/2026: Google despencou depois do título com preço (pelo celular)
- Search Console (export de 13/12): impressões de 600-1.600/dia (01-07/12) para 116-147/dia (09-11/12), 0 cliques,
  posição de ~25 para 52-67. Começou no dia do teste do título com preço (08/12 18h53). Causas prováveis: nome cortado
  em ~32 letras (as buscas são nomes completos e códigos de modelo, ex. "83qe0002bo", "legion 5i ultra 9 290hx") e
  título mudando a cada coleta por causa do preço. Voltou o título antigo (nome até 48 letras + "menor preço e
  histórico na <loja> | MuquiranaTech"; descrição antiga). Recuperação esperada em dias a ~2 semanas.
- Publicado também o filtro de robôs do `/ir` (o dono pediu de novo depois do bloqueio da checagem automática).
- A conferência de 28/12 vira "o Google voltou ao nível de antes de 08/12?".

## 14/12/2026: botão "Ver mais" com número negativo (pelo celular)
- O dono viu "Ver mais -173 de -173 restantes" e o clique não trazia nada. Causa: `.more{display:block}` no CSS
  vencia o atributo `hidden`, então o botão aparecia mesmo sem nada para mostrar (lista curta: filtro, busca ou seção
  Natal Fraude/Firmeza), e cada clique subtraía mais 60. Correção: `.more[hidden]{display:none}` e o contador nunca passa
  do tamanho da lista. Testado: aparece com 10.243 restantes, soma 60 por clique, some numa busca curta.
- Checkup geral de QA do site (pedido do dono), com teste automático no PC (1400x900) e no celular (390x844):
  categorias, lojas, faixas, ordens (menor/maior preço conferidos), cupom, 13 buscas, janela de 1 produto de cada loja
  (link da loja, Esc, rolagem lateral), links diretos (?p=, ?temporada=, ?o=), como-funciona e privacidade, textos
  "undefined/NaN", rolagem horizontal. Sem erro de JavaScript. Corrigido:
  1) "Melhor negócio" abria com 14 produtos sem veredito (só a KaBuM! já tem 30 dias de histórico; as outras lojas
     ganham veredito a partir de ~26/12), entre eles cadeira de massagem e processador de alimentos. Agora vêm primeiro
     os produtos com veredito e os "de olho" entram 1 a cada 4, alternando lojas e começando pelas categorias procuradas.
  2) Produto repetido (mesma loja e mesmo nome, ex. variações do AliExpress): 63 cartões a mais; fica só o mais barato.
  3) Busca de 1 letra ("a") esvaziava a vitrine com "Nada encontrado"; agora a busca só vale com 2+ letras.
  4) Painel da busca no celular: o selo da faixa (ex. "ATÉ O MUQUIRANA COMPRA") espremia o nome ("Noteboc...").
  Números do como-funciona conferidos com o código (2/10/30%, 3%, 8%, 25%): batem.

## 15/12/2026: cardápio diário de Reels para Instagram e TikTok (pelo celular)
- Pedido do dono: "Periféricos de marca" é brega; mais opções de Reels por dia (fraude, temporada, promocional,
  explicativo/meme); veio um Reel de fraude de iPhone de R$ 11 mil que não faz sentido; agora também posta no TikTok.
- Feito: tema "perifericos" = "Setup gamer"; fraude/firmeza só de R$ 80 a R$ 5.000 e a curadoria toda até R$ 6.000;
  `reels.yml` virou um cardápio às 10h com até 6 vídeos (ver CLAUDE.md), cada um com legenda de Instagram e de TikTok;
  lista nova `topfirmeza` (Top 5 da temporada); os 5 explicativos com o mascote agora estão no repositório
  (`marca/reels_explicativos.py`, número de produtos e lojas tirado do data.js). O Reel das 15h deixou de existir.
- Prévia de hoje: fraude = Ryzen 5 7600X (R$ 1.299,99); firmeza = Marvel's Wolverine PS5; Top 5 Natal Firmeza =
  DualSense, Galaxy Buds Core, TV TCL 55", JBL Boombox 4, placa-mãe Husky A520.
- 1º cardápio (15/12, 19h40): 4 de 6 vídeos. O Top 5 da temporada e uma lista foram pulados porque `.reels/feitos.json`
  bloqueava para sempre os últimos 500 produtos usados. Agora guarda a data: não repete por 3 dias (o Top da
  temporada só no mesmo dia) e esquece depois de 30 dias.

## 16/12/2026: categoria Impressão 3D (pelo celular)
- O dono perguntou por impressoras 3D e filamentos: o site tinha só 5 impressoras Bambu Lab (em "Casa") e ~7 filamentos
  (em "Periféricos"). Nova categoria `imp3d` (ver CLAUDE.md), chip no site, 6 buscas novas (KaBuM!, Amazon e as outras
  lojas que fazem busca), AliExpress aceita impressão 3D pelo nome, curadoria do Instagram aceita a partir de R$ 60.
  Teste local: 12 produtos já existentes foram para "Impressão 3D" (testes `tests/test_imp3d.py`). Os novos chegam na
  próxima coleta; conferir na seguinte se os nomes e preços batem (5 amostras).

## 17/12/2026: Mercado Livre afiliado aprovado (pelo celular)
- O dono não tinha recebido e-mail, mas a "Central de afiliados e criadores" já abre no app (0 cliques, 0 pedidos):
  o cadastro de afiliado está aprovado. Isso libera links de comissão, não a coleta de preços (ainda precisa da
  aplicação de desenvolvedor em developers.mercadolivre.com.br, que travou em 26/11; tentar de novo).
- 19/12: Mercado Livre aprovou o app; secrets ML_* salvos pelo dono. Teste (token do app): catálogo, mais vendidos e categorias OK, mas nenhum caminho com preço (busca de anúncios, ofertas do produto e busca por loja oficial = 403; buy_box_winner vazio). Loja continua fora do site.
- 19/12: Mercado Livre com token de USUÁRIO (dono autorizou o app): mesmos 403 (busca, ofertas do produto, lojas oficiais) e sem buy_box. Preço não é liberado para app não certificado. Próximo: pedir acesso ao suporte de desenvolvedores do ML.
- 19/12: Mercado Livre, leitura direta de 3 anúncios (Motorola Edge 70, Galaxy A17, iPhone 16e): /items/ID = 403 "forbidden", /items?ids= = 403 "Resource deprecated - client no longer allowed". Produtos do catálogo ativos, sem filhos e sem buy box. Nenhum caminho com preço: só pelo suporte/certificação do ML.
- 19/12: Mercado Livre com "Publicação e sincronização" em LEITURA E ESCRITA (publish-sync:/read-write no token de usuário): /items/ID e /items/bulk continuam 403 "forbidden" por anúncio. Configuração esgotada; só o suporte do ML libera. Dono deve voltar a permissão para somente leitura.
- 19/12: /applications/ID do app ML: active, blocked=False, partial_blocked=False, review_status APPROVED, certification_status not_certified, 18.000 req/h. Não está bloqueado: a trava de /items e /search é da política do ML para app não certificado/só leitura.
- 19/12: o chamado ao suporte de devs do ML é "exclusivo para integradores certificados pelo Developer Partner Program": app não certificado não consegue abrir chamado. Mercado Livre volta para ESPERA (sem caminho oficial para preço agora).

## 19/12/2026: loja da Dell no site (pelo PC)
- O dono pediu a Dell porque ela não depende de aprovação de afiliado. Novo `collector/dell.py`: notebooks, desktops e monitores,
  um produto por configuração, com link direto. Roda no GitHub (`"onde": "github"`), sem comissão.
- Teste na rede do GitHub: 128 produtos (41 notebooks, 15 desktops, 72 monitores). A página 2 dos desktops dá erro 500 na própria
  Dell; ficamos com a página 1.
- Preços conferidos na ficha, 7 de 7 iguais: Dell 14 (R$ 7.467,98), Alienware 15 (7.998,94), Alienware 16 Aurora (12.098,95), Dell Slim
  (6.899,04), Dell Pro Slim (9.556,60), monitores U2725QE (6.299,01) e S3425DW (4.159,00).
- Atenção: a Dell usa proteção contra robôs (Akamai), que recusou o GitHub em 26/11. Se voltar a recusar, não contornar: os
  produtos saem do site sozinhos depois de 36 h.
- `/ir` (contador de cliques) agora aceita dell.com. Falta conferir a Dell no data.js depois da próxima coleta.
- Cupom DELL5 (5%) aparece na ficha de alguns modelos: não incluído no preço.

## 20/12/2026: botão "Publicar no Instagram" (pelo celular)
- O dono quis delegar as postagens; escolheu o semiautomático: cada Reel do cardápio chega com o botão
  "📸 Publicar no Instagram" na legenda; tocou, o robô publica pela API oficial e avisa. Detalhes no CLAUDE.md.
- Falta o dono: conta comercial no Instagram, app na Meta (developers.facebook.com, caso de uso Instagram, login do
  Instagram), gerar o token e pôr os secrets IG_TOKEN e IG_USER_ID no GitHub; depois rodar o "Robô de alertas".

## 02/01/2027: site parado desde 24/12 e correções para o Google (pelo PC)
- **Site preso nos preços de 24/12:** o banco `data/muquirana.db` passou de 25 MB em 24/12 e o Cloudflare grátis recusa
  arquivo maior que isso. Todas as publicações falharam de 24/12 a 02/01 (os robôs coletavam, mas nada ia ao ar). Agora o
  `paginas.py` tira o banco da publicação (o site só usa o `data.js`). Nova regra no CLAUDE.md.
- **Google** (relatórios do dono até 31/12): as impressões caíram de ~1.000/dia para ~10/dia em 08/12 e não voltaram com o
  título antigo, mesmo com ~12.400 páginas guardadas. Achados: produto que saía do site virava cópia da página inicial
  (status 200; 1.792 "página alternativa" no relatório; 34 das 150 páginas mais vistas) e o Google deixava de guardar
  ~2.300 páginas. Correções: página "fora de venda" por 90 dias (~3.300), 404 de verdade (`404.html`), e só ~8.600
  páginas com valor no sitemap (30+ dias de histórico, sem acessório genérico, R$ 30+); as outras com noindex.
- Testado numa prévia do Cloudflare (branch `seo-paginas`) antes de ir ao ar: 404, fora de venda, produto, início, `?p=`,
  Como funciona, Privacidade e preços de hoje OK. 1 clique de teste ("dell:x", origem "teste") entrou no contador.
- Próximo: reavaliar o Search Console no fim de janeiro; até lá, sem mudanças bruscas nas páginas do Google.

## 02/01/2027: Instagram publica sozinho (pelo PC)
- Pedido do dono: não tem tempo de postar. Agora o robô publica sozinho pela API oficial do Instagram: **1 Reel por dia**
  (10h, escolhido pelo dia da semana em `marca/reel_do_dia.py`; o do site fica fora porque precisa de narração),
  **stories das 11h e 17h** e o **carrossel de domingo**. Os outros vídeos continuam chegando no Telegram para postar à mão.
- A chave gerada no painel da Meta é do "login unificado" (começa com EAA) e só funciona em `graph.facebook.com`;
  o `alertas/worker.js` agora usa o endereço certo conforme a chave. Rota nova `POST /ig/auto` (assinada).
- Teste de tudo no ar (Run workflow com `publicar=sim`): 1 Reel (fraude), 10 stories e o carrossel publicados no
  @muquiranatech entre 13:27 e 13:35 UTC.
- Falta (opcional, dono): secret `IG_APP_SECRET` para a chave se renovar sozinha; sem ele o robô avisa no Telegram
  depois de 50 dias para gerar uma chave nova.

## 02/01/2027: links das ofertas do Instagram na página /insta (pelo PC)
- O dono viu que os stories e o carrossel publicados sozinhos saem sem link (a API do Instagram não tem a figurinha de
  link nem link clicável na legenda). Solução: página `muquiranatech.com.br/insta` para pôr na bio, com as ofertas de
  cada publicação automática na ordem das imagens ("Ver na loja" com comissão pelo `/ir`, origem instagram, e
  "Histórico de preço"). As imagens publicadas sozinhas agora dizem "Link na bio: oferta N"; a legenda do carrossel também.
- A chave do Instagram é de usuário do sistema e não vence (o dono conferiu no painel): saiu o aviso de 50 dias; agora o
  robô só avisa se o Instagram recusar a chave.
- Falta o dono: pôr `muquiranatech.com.br/insta` como 1º link da bio do Instagram.
