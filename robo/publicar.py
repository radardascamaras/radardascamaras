#!/usr/bin/env python3
"""Revisão humana antes da publicação.

O robô semanal grava as decisões novas em data/pendentes.json (fora do site).
Só depois que o Carlos aprova é que elas passam para data/decisoes.json.

  python3 robo/publicar.py --listar            mostra as pendentes em texto corrido (para mandar ao Carlos)
  python3 robo/publicar.py --todas             publica todas as pendentes
  python3 robo/publicar.py SLUG [SLUG ...]     publica só estas
  python3 robo/publicar.py --descartar SLUG    tira uma pendente sem publicar
Depois de publicar, rode python3 build.py e faça commit e push.
"""
import json, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEND = os.path.join(BASE, 'data', 'pendentes.json')
DEC = os.path.join(BASE, 'data', 'decisoes.json')

def ler(p):
    return json.load(open(p, encoding='utf-8'))

def gravar(p, d):
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(p, 'a', encoding='utf-8').write('\n')

def main():
    a = sys.argv[1:]
    pend = ler(PEND)
    if not a or a[0] == '--listar':
        if not pend: print('Nenhuma decisão aguardando revisão.'); return
        for i, d in enumerate(pend, 1):
            print('%d. %s\n   %s — %s %s, rel. %s, %s %s\n   Tese: %s\n   Contexto: %s\n   Assuntos: %s | Escopo: %s\n   Fonte: %s — %s\n   slug: %s\n' % (
                i, d['titulo'], d['tribunal'], d['tipo'], d['numero'], d['relator'], d['data_tipo'], d['data'],
                d['tese'], d['contexto'], ', '.join(d['assuntos']), d['escopo'], d['fonte'], d['fonte_url'], d['slug']))
        return
    if a[0] == '--descartar':
        fora = set(a[1:]); gravar(PEND, [d for d in pend if d['slug'] not in fora])
        print('Descartadas: %s' % ', '.join(sorted(fora))); return
    quais = {d['slug'] for d in pend} if a[0] == '--todas' else set(a)
    desconhecidas = quais - {d['slug'] for d in pend}
    if desconhecidas: sys.exit('Não estão pendentes: %s' % ', '.join(sorted(desconhecidas)))
    dec = ler(DEC); existentes = {d['slug'] for d in dec}
    novas = [d for d in pend if d['slug'] in quais and d['slug'] not in existentes]
    gravar(DEC, dec + novas)
    gravar(PEND, [d for d in pend if d['slug'] not in quais])
    print('Publicadas %d decisões; total no site: %d' % (len(novas), len(dec) + len(novas)))
    for d in novas: print('https://radardascamaras.com.br/decisao/%s.html' % d['slug'])

if __name__ == '__main__':
    main()
