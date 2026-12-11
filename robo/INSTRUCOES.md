# Robô semanal do Radar das Câmaras — roteiro de cada execução

Objetivo: achar decisões novas dos Tribunais de Contas sobre a gestão e a rotina de **câmaras municipais**
e publicá-las em radardascamaras.com.br.

## 1. Coletar (a hospedagem já fez)
A coleta é feita pela hospedagem do Carlos (cPanel, `/home/caesocom/radar`), que acessa muito mais tribunais do que a nuvem.
Todo dia, a partir das 3h, o cron dela roda `robo/hospedagem.py`: baixa os documentos novos e publica tudo no ramo `coleta` do GitHub
(o ramo é sobrescrito a cada coleta). Aqui, traga essa coleta e extraia os textos:
```
python3 robo/coletar.py --extrair
```
Isso gera `robo/saida/relatorio.json`, com o status de acesso de cada tribunal **visto da hospedagem**, e os documentos novos:
o texto completo (`*.txt`) e os trechos que mencionam câmara, vereador, duodécimo etc. (`*.camaras.txt`).
- Se aparecer "ramo coleta indisponível", o script coleta daqui mesmo (menos tribunais). Avise no resumo que a hospedagem falhou.
- Se aparecer "coleta da hospedagem está desatualizada", avise no resumo que o cron da hospedagem pode ter parado.

Além de informativos, os métodos automáticos acompanham prejulgados e súmulas do TCE-ES, súmulas do TCE-SP e acórdãos-consulta do TCM-GO.

## 2. Tribunais com método "manual" e acesso "ok"
Use WebSearch/WebFetch para achar o informativo, boletim ou ementário de jurisprudência mais recente do tribunal.
O TCE-PR, por exemplo, publica o "Boletim Informativo de Jurisprudência" (lista em www.tce.pr.gov.br/fiscalizado/informativos-do-tcepr/boletim-informativo-de-jurisprudencia/).

Só processe números maiores que o `ultimo` registrado em `robo/vistos.json`. Para um tribunal sem registro, processe só os 3 mais recentes.

Para baixar:
- Tente primeiro com curl daqui, salvando em `robo/manual/` (pasta ignorada pelo git; não use `robo/saida`, que é apagada pelo `--extrair`).
- Se o site não abrir daqui (bloqueado pela rede da nuvem), peça à hospedagem: acrescente em `robo/pedidos.json` um item
  `{"sigla": "TCE-PE", "id": "informativo-17", "fonte": "Informativo de Jurisprudência n. 17", "url": "https://..."}`
  para cada arquivo, e publique só esse arquivo:
  ```
  git add robo/pedidos.json && git commit -m "Robô: pedidos de download" && git push
  ```
  A hospedagem confere os pedidos a cada 15 minutos. Rode `python3 robo/coletar.py --aguardar` (espera até 9 min) quantas vezes for
  preciso, até no máximo 5, e depois `python3 robo/coletar.py --extrair` de novo: os arquivos pedidos aparecem em `robo/saida/`
  com `"metodo": "pedido"`. Se a hospedagem não atender a tempo, deixe os pedidos no arquivo: eles entram na próxima coleta.

Depois, registre em `robo/vistos.json` o `ultimo` número de cada tribunal manual analisado e as `urls` que você baixou daqui
(as baixadas por pedido o `--marcar` registra sozinho).

Se a busca for bem-sucedida e o padrão de URL for estável, você pode escrever um método automático em `coletar.py`
(mantenha compatível com Python 3.6, que é a versão da hospedagem: nada de `capture_output`, `text=True` ou `:=`).

## 3. Selecionar e redigir
Entra no site só o que trata da câmara municipal como órgão ou dos vereadores. Exemplos de temas:
- subsídio
- verbas indenizatórias
- duodécimo
- controle interno
- pessoal da câmara
- licitações da câmara
- transparência
- julgamento das contas do prefeito
- separação de Poderes
- emendas
- patrimônio

Não entra uma decisão sobre a prefeitura só porque um vereador fez a denúncia.

**Nada é publicado sem a aprovação do Carlos** (o site afirma que cada novo resumo passa por revisão humana).
Cada decisão vira uma entrada em **`data/pendentes.json`** (nunca direto em `data/decisoes.json`), com o mesmo esquema das publicadas:
- `slug`: único (não pode repetir nenhum de `decisoes.json` nem de `pendentes.json`)
- `tribunal`, `tipo`, `numero`, `processo`, `orgao`, `relator`
- `data`: no formato AAAA-MM-DD
- `data_tipo`
- `titulo`: uma pergunta prática
- `tese`: 2 a 4 frases, em linguagem clara
- `contexto`: de que câmara e de que tipo de processo se trata
- `assuntos`: só slugs da lista `ASSUNTOS` do `build.py`
- `escopo`: `especifica` (tema próprio de câmara/vereadores) ou `aplicavel` (regra geral que também vale para a câmara)
- `fonte`, `fonte_url`

Regras:
- Em todo tribunal (não só nos manuais), vale procurar também consultas, prejulgados e súmulas novas quando houver página pública para isso.
- Não inclua entendimento já revogado ou superado (ex.: notas "Revogada pela..." nos ementários).
- Escreva com suas palavras. Não cite nomes de pessoas físicas, exceto o relator.
- Não invente dado que não esteja no documento.
- Se o tribunal for novo, inclua-o no dicionário `TRIBUNAIS` do `build.py`.

## 4. Guardar para revisão
```
python3 robo/coletar.py --marcar        # registra como vistos os documentos coletados e limpa os pedidos atendidos
git add -A && git commit -m "Robô: N decisões para revisão (AAAA-MM-DD)" && git push
```
Não rode `build.py` nesta etapa: o site só muda depois da aprovação.
Faça o commit e o push mesmo quando não houver decisão nova, porque o `vistos.json` mudou.

## 5. Mensagem ao Carlos (SendUserMessage)
- Se houver pendentes, comece com "N decisões aguardando sua revisão" e cole o texto completo de cada uma, como sai de
  `python3 robo/publicar.py --listar` (inclui as que sobraram de semanas anteriores). Termine pedindo que ele responda
  "pode publicar", ou diga quais números publicar, descartar ou ajustar (e como).
- Depois: quantos documentos foram analisados; o total de decisões publicadas no site; a data da coleta da hospedagem e a
  lista dos tribunais sem acesso a partir dela ("recusado pelo site" ou "bloqueado/sem resposta");
- e qualquer falha: hospedagem sem coleta recente, pedidos não atendidos, erro no git push.

## 6. Quando o Carlos responder
A resposta chega nesta mesma sessão. Atualize o repositório (`git pull`) e:
- ajustes pedidos: edite a entrada em `data/pendentes.json` exatamente como ele pediu (sem inventar dado que não esteja na fonte);
- publicar: `python3 robo/publicar.py --todas` (ou os slugs aprovados); descartar: `python3 robo/publicar.py --descartar SLUG`;
- `python3 build.py`, commit ("Publica N decisões revisadas (AAAA-MM-DD)") e push;
- responda com o título e o link de cada decisão publicada (https://radardascamaras.com.br/decisao/<slug>.html) e o novo total.
Se ele aprovar sem ressalvas algo que você mesmo duvidar, publique, mas comente a dúvida na resposta.
