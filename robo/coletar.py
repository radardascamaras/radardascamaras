#!/usr/bin/env python3
"""Robô do Radar das Câmaras: procura informativos novos dos Tribunais de Contas.

Uso:  python3 robo/coletar.py            (a partir da raiz do repositório)
Saída: robo/saida/relatorio.json e robo/saida/<sigla>_<id>.txt (texto + trechos sobre câmaras).
Não altera robo/vistos.json; depois de analisar, rode  python3 robo/coletar.py --marcar

Outros modos:
  --baixar DIR   (hospedagem) só baixa os documentos novos e os pedidos para DIR, sem extrair texto
  --extrair      (nuvem) traz a coleta da hospedagem (ramo "coleta" do GitHub) e gera robo/saida
  --aguardar     (nuvem) espera até 9 min a hospedagem atender robo/pedidos.json
"""
import json, os, re, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, 'saida')
VISTOS = os.path.join(AQUI, 'vistos.json')
UA = 'Mozilla/5.0 (compatible; RadarDasCamaras/1.0; +https://radardascamaras.com.br)'
CHAVE = re.compile(r'c[âa]mara municipal|vereador|vereança|legislativo municipal|poder legislativo|duod[ée]cimo|presidente da c[âa]mara|subs[íi]dio d', re.I)

def vistos():
    return json.load(open(VISTOS, encoding='utf-8'))

def salvar_vistos(v):
    json.dump(v, open(VISTOS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def curl(url, saida=None, head=False, t=40):
    cmd = ['curl', '-sL', '-m', str(t), '-A', UA, '-w', '\n%{http_code}']
    if head: cmd += ['-I', '-o', '/dev/null']
    elif saida: cmd += ['-o', saida]
    for tentativa in range(3):
        r = subprocess.run(cmd + [url], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, errors='ignore')
        linhas = r.stdout.rsplit('\n', 1)
        cod = linhas[-1].strip() if linhas else '000'
        corpo = linhas[0] if len(linhas) > 1 else ''
        if cod not in ('000', '429', '502', '503', '504'):
            return cod, corpo
        time.sleep(3)
    return cod, corpo

def acessivel(home):
    cod = curl(home, head=True, t=30)[0]
    if cod in ('403', '405', '501'):  # alguns sites recusam HEAD; tenta GET
        cod = curl(home, saida=os.devnull, t=30)[0]
    return cod

# ---- descoberta por tribunal -------------------------------------------
def mg_seq(v):
    n = v['TCE-MG']['ultimo'] + 1; achados = []
    while True:
        u = f'https://www.tce.mg.gov.br/IMG/InformativoJurisprudencia/IJ%20{n}.pdf'
        if curl(u, head=True)[0] != '200': break
        achados.append((str(n), f'Informativo de Jurisprudência n. {n}', u)); n += 1
    return achados

def es_seq(v):
    n = v['TCE-ES']['ultimo'] + 1; achados = []
    while True:
        base = 'https://www.tcees.tc.br/wp-content/uploads/formidable/44/Informativo-de-Jurisprudencia-'
        ok = None
        for var in (f'{n}', f'n.-{n}', f'n-{n}', f'no-{n}'):
            if curl(base + var + '.pdf', head=True)[0] == '200': ok = base + var + '.pdf'; break
        if not ok: break
        achados.append((str(n), f'Informativo de Jurisprudência n. {n}', ok)); n += 1
    return achados

def sp_lista(v):
    cod, html = curl('https://www.tce.sp.gov.br/boletim-de-jurisprudencia/publicacoes')
    eds = sorted(set(re.findall(r'(?:https://www\.tce\.sp\.gov\.br)?/(?:boletim-de-jurisprudencia/)?publicacoes/(boletim-jurisprudencia-edicao-(\d+)[a-z0-9-]*)', html)), key=lambda x: int(x[1]))
    achados = []
    for slug, n in eds:
        if int(n) <= v['TCE-SP']['ultimo']: continue
        _, pg = curl(f'https://www.tce.sp.gov.br/boletim-de-jurisprudencia/publicacoes/{slug}')
        pdf = re.search(r'href="([^"]+\.pdf)"', pg)
        if pdf:
            mes = slug.split(f'-{n}-')[-1]
            achados.append((n, f'Boletim de Jurisprudência n. {n} ({mes})', pdf.group(1)))
    return achados

def go_wpapi(v):
    achados = []
    for pag in range(1, 4):
        cod, j = curl(f'https://www.tcmgo.tc.br/site/wp-json/wp/v2/media?search=AC-CON&per_page=50&page={pag}&orderby=date')
        try: itens = json.loads(j)
        except Exception: break
        if not isinstance(itens, list) or not itens: break
        for m in itens:
            u = m.get('source_url', '')
            mm = re.search(r'ac-con-0*(\d+)-(\d\d)\.pdf$', u, re.I)
            if mm and int(mm.group(2)) >= 25 and u not in v['TCM-GO']['urls']:
                achados.append((f'{mm.group(1)}/20{mm.group(2)}', f'Acórdão-Consulta n. {mm.group(1)}/20{mm.group(2)}', u))
    return achados

def es_prejulgados(v):
    achados = []
    for pg in ('prejulgado', 'sumula-de-jurisprudencia'):
        _, html = curl(f'https://www.tcees.tc.br/jurisprudencia/{pg}/')
        for u in sorted(set(re.findall(r'href="([^"]+\.pdf)"', html, re.I))):
            m = re.search(r'(PREJULGADO|S%C3%9AMULA|SÚMULA)-N[^-]*-0*(\d+)', u, re.I)
            if m and u not in v['TCE-ES-jurisprudencia']['urls']:
                tipo = 'Prejulgado' if m.group(1).upper().startswith('P') else 'Súmula'
                achados.append((('pre' if tipo == 'Prejulgado' else 'sum') + m.group(2), f'{tipo} n. {m.group(2)}', u))
    return achados

def sp_sumulas(v):
    n = v['TCE-SP-sumulas']['ultimo'] + 1; achados = []
    while True:
        u = f'https://www.tce.sp.gov.br/legislacao/resolucao/resolucao-052019/sumula-{n}'
        cod, html = curl(u)
        if cod != '200' or f'SÚMULA Nº {n}' not in html: break
        achados.append((f'sum{n}', f'Súmula n. {n}', u)); n += 1
    return achados

METODOS = {'es_prejulgados': es_prejulgados, 'sp_sumulas': sp_sumulas, 'mg_seq': mg_seq, 'es_seq': es_seq, 'sp_lista': sp_lista, 'go_wpapi': go_wpapi}

def texto(arq):
    if arq.endswith('.html'):
        import html as H
        t = open(arq, encoding='utf-8', errors='ignore').read()
        t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
        return H.unescape(re.sub(r'<(br|p|div|li|h\d)[^>]*>', '\n\n', re.sub(r'</?(span|a|strong|em|b|i)[^>]*>', '', t))).replace('\r', '')
    if arq.endswith('.docx'):
        import docx
        return '\n'.join(p.text for p in docx.Document(arq).paragraphs)
    return subprocess.run(['pdftotext', arq, '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, errors='ignore').stdout

def trechos(t):
    blocos = [b.strip() for b in re.split(r'\n\s*\n', t) if b.strip()]
    hits = [i for i, b in enumerate(blocos) if CHAVE.search(b)]
    sel = sorted({j for i in hits for j in (i - 1, i, i + 1) if 0 <= j < len(blocos)})
    return len(hits), '\n\n'.join(blocos[j] for j in sel)

ENTRADA = os.path.join(AQUI, 'entrada')     # cópia local do ramo "coleta" (gerado pela hospedagem)
PEDIDOS = os.path.join(AQUI, 'pedidos.json')  # endereços que a hospedagem deve baixar

def pedidos():
    try: return json.load(open(PEDIDOS, encoding='utf-8'))
    except Exception: return []

def ext_de(url):
    u = url.lower().split('?')[0]
    return '.docx' if u.endswith('.docx') else ('.pdf' if u.endswith('.pdf') else '.html')

def git(*args):
    return subprocess.run(['git'] + list(args), cwd=os.path.dirname(AQUI), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)

def coletar(destino, extrair=True):
    """Visita os tribunais, baixa os documentos novos e os pedidos. Com extrair=False (hospedagem) não extrai texto."""
    os.makedirs(destino, exist_ok=True)
    v = vistos(); trib = json.load(open(os.path.join(AQUI, 'tribunais.json'), encoding='utf-8'))
    rel = {'gerado_em': time.strftime('%Y-%m-%d %H:%M'), 'tribunais': []}
    ped = pedidos()
    for t in trib:
        cod = acessivel(t['home'])
        item = {'sigla': t['sigla'], 'metodo': t['metodo'], 'home': t['home'], 'http': cod,
                'acesso': 'ok' if cod.startswith(('2', '3')) else ('recusado pelo site' if cod in ('401', '403') else 'bloqueado/sem resposta'),
                'novos': []}
        if t.get('dica'): item['dica'] = t['dica']
        mets = t['metodo'] if isinstance(t['metodo'], list) else [t['metodo']]
        achados = []
        if item['acesso'] == 'ok':
            for met in [m for m in mets if m in METODOS]:
                try:
                    achados += [(met, a, b, c) for a, b, c in METODOS[met](v)]
                except Exception as ex:
                    item['erro'] = repr(ex)
        achados += [('pedido', p['id'], p.get('fonte', p['id']), p['url']) for p in ped if p.get('sigla') == t['sigla']]
        for met, ident, nome, url in achados:
            base = os.path.join(destino, '%s_%s' % (t['sigla'], re.sub(r'[^0-9A-Za-z]+', '-', ident)))
            arq = base + ext_de(url)
            c, _ = curl(url, saida=arq, t=120)
            novo = {'metodo': met, 'id': ident, 'fonte': nome, 'url': url, 'http': c, 'arquivo': os.path.basename(arq)}
            if c == '200' and extrair:
                novo.update(extrair_texto(arq))
            item['novos'].append(novo)
        rel['tribunais'].append(item)
        print('%-7s %-22s novos=%d' % (t['sigla'], item['acesso'], len(item['novos'])), flush=True)
    json.dump(rel, open(os.path.join(destino, 'relatorio.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return rel

def extrair_texto(arq):
    base = os.path.splitext(arq)[0]
    tx = texto(arq); n, tr = trechos(tx)
    open(base + '.txt', 'w', encoding='utf-8').write(tx)
    open(base + '.camaras.txt', 'w', encoding='utf-8').write(tr)
    return {'trechos_camara': n, 'arquivo_texto': base + '.txt', 'arquivo_trechos': base + '.camaras.txt'}

def buscar_coleta():
    """Traz o ramo 'coleta' do GitHub para robo/entrada. Devolve o relatório ou None."""
    if git('fetch', '-q', 'origin', 'coleta').returncode != 0: return None
    import shutil, tarfile, io
    shutil.rmtree(ENTRADA, ignore_errors=True); os.makedirs(ENTRADA)
    tar = subprocess.run(['git', 'archive', 'FETCH_HEAD'], cwd=os.path.dirname(AQUI), stdout=subprocess.PIPE).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(ENTRADA)
    try: return json.load(open(os.path.join(ENTRADA, 'relatorio.json'), encoding='utf-8'))
    except Exception: return None

def extrair():
    """Na nuvem: usa a coleta feita pela hospedagem e gera robo/saida como antes."""
    rel = buscar_coleta()
    if not rel:
        print('ATENÇÃO: ramo "coleta" indisponível; coletando daqui mesmo.'); return coletar(SAIDA)
    import shutil
    shutil.rmtree(SAIDA, ignore_errors=True); os.makedirs(SAIDA)
    for t in rel['tribunais']:
        for n in t['novos']:
            if n['http'] != '200': continue
            orig = os.path.join(ENTRADA, n['arquivo']); dest = os.path.join(SAIDA, n['arquivo'])
            if os.path.exists(orig):
                shutil.copy(orig, dest); n.update(extrair_texto(dest))
        print('%-7s %-22s novos=%d' % (t['sigla'], t['acesso'], len(t['novos'])))
    idade = (time.time() - time.mktime(time.strptime(rel['gerado_em'], '%Y-%m-%d %H:%M'))) / 3600
    rel['idade_horas'] = round(idade, 1)
    print('Coleta da hospedagem feita em %s (há %.0f h).' % (rel['gerado_em'], idade))
    if idade > 48: print('ATENÇÃO: a coleta da hospedagem está desatualizada; verifique o cron.')
    json.dump(rel, open(os.path.join(SAIDA, 'relatorio.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return rel

def aguardar(minutos=9):
    """Espera a hospedagem atender os pedidos pendentes (consulta o ramo 'coleta' a cada minuto)."""
    urls = {p['url'] for p in pedidos()}
    fim = time.time() + minutos * 60
    while True:
        rel = buscar_coleta()
        feitos = {n['url'] for t in (rel or {}).get('tribunais', []) for n in t['novos']} if rel else set()
        falta = urls - feitos
        if not falta:
            print('Pedidos atendidos.'); return 0
        if time.time() > fim:
            print('Ainda faltam %d pedidos.' % len(falta)); return 1
        time.sleep(60)

def marcar():
    """Depois de analisar tudo: registra como vistos os novos do relatório e limpa os pedidos atendidos."""
    v = vistos(); rel = json.load(open(os.path.join(SAIDA, 'relatorio.json'), encoding='utf-8'))
    atendidos = set()
    for t in rel['tribunais']:
        for n in t['novos']:
            if n['http'] != '200': continue
            s = t['sigla']; met = n.get('metodo', t['metodo'])
            if met == 'pedido':
                v.setdefault(s, {}).setdefault('urls', [])
                if n['url'] not in v[s]['urls']: v[s]['urls'].append(n['url'])
                atendidos.add(n['url'])
            elif met == 'go_wpapi': v['TCM-GO']['urls'].append(n['url'])
            elif met == 'es_prejulgados': v['TCE-ES-jurisprudencia']['urls'].append(n['url'])
            elif met == 'sp_sumulas': v['TCE-SP-sumulas']['ultimo'] = max(v['TCE-SP-sumulas']['ultimo'], int(n['id'][3:]))
            elif s in v: v[s]['ultimo'] = max(v[s]['ultimo'], int(n['id']))
    salvar_vistos(v)
    resto = [p for p in pedidos() if p['url'] not in atendidos]
    json.dump(resto, open(PEDIDOS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('vistos.json atualizado; pedidos pendentes: %d' % len(resto))

def main():
    a = sys.argv[1:]
    if '--marcar' in a: return marcar()
    if '--extrair' in a: return extrair()
    if '--aguardar' in a: sys.exit(aguardar())
    if '--baixar' in a: return coletar(a[a.index('--baixar') + 1], extrair=False)
    coletar(SAIDA)

if __name__ == '__main__':
    main()
