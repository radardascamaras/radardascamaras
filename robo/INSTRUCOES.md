# Robô semanal do Radar das Câmaras — roteiro de cada execução

Objetivo: achar decisões novas dos Tribunais de Contas sobre a gestão e a rotina de **câmaras municipais**
e publicá-las em radardascamaras.com.br.

## 1. Coletar
```
python3 robo/coletar.py
```
Gera `robo/saida/relatorio.json`, com o status de acesso de cada tribunal e os documentos novos.
Além de informativos, o robô acompanha prejulgados e súmulas do TCE-ES, súmulas do TCE-SP e acórdãos-consulta do TCM-GO.
Para cada documento novo há o texto completo (`*.txt`) e os trechos que mencionam câmara, vereador, duodécimo etc. (`*.camaras.txt`).

## 2. Tribunais com método "manual" e acesso "ok"
Use WebSearch/WebFetch para achar o informativo, boletim ou ementário de jurisprudência mais recente do tribunal.
Baixe os arquivos com curl. O TCE-PR, por exemplo, publica o "Boletim Informativo de Jurisprudência" em .docx.

Só processe números maiores que o `ultimo` registrado em `robo/vistos.json`. Para um tribunal sem registro, processe só os 3 mais recentes.
Depois, registre em `robo/vistos.json` o `ultimo` número e as `urls` que você analisou.

Se a busca for bem-sucedida e o padrão de URL for estável, você pode escrever um método automático em `coletar.py`.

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

Cada decisão vira uma entrada em `data/decisoes.json`, com o mesmo esquema das existentes:
- `slug`: único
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

## 4. Publicar
```
python3 build.py
python3 robo/coletar.py --marcar        # registra como vistos os documentos dos métodos automáticos
git add -A && git commit -m "Robô: N decisões novas (AAAA-MM-DD)" && git push
```
Faça o commit e o push mesmo quando não houver decisão nova, porque o `vistos.json` mudou.

## 5. Resumo por e-mail
O resumo deve conter:
- quantas decisões novas entraram, com título e link de cada uma (https://radardascamaras.com.br/decisao/<slug>.html);
- quantos documentos foram analisados;
- o total de decisões no site;
- a lista dos tribunais sem acesso ("recusado pelo site" ou "bloqueado/sem resposta"), lembrando que o usuário pode liberar os domínios em Configurações → Recursos → Domínios adicionais permitidos.
