#!/usr/bin/env python3
"""Parte do robô que roda na hospedagem (cPanel). Chamado por iniciar.py a cada 15 minutos.

Faz a coleta completa uma vez por dia (a partir das 3h) ou quando houver pedidos novos em robo/pedidos.json.
Baixa os documentos com coletar.py --baixar e publica o resultado no ramo "coleta" do GitHub
(ramo sobrescrito a cada vez, para não acumular PDFs no histórico).
Compatível com Python 3.6. Variáveis de ambiente: RADAR_BASE, RADAR_GIT_URL (com a chave).
"""
import json, os, re, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ['RADAR_BASE']

def chave():
    """Lê o .token tolerando BOM, aspas, espaços e quebras de linha deixados pelo editor do cPanel."""
    bruto = open(os.path.join(BASE, '.token'), encoding='utf-8-sig', errors='ignore').read()
    m = re.search(r'(github_pat_[A-Za-z0-9_]+|gh[pousr]_[A-Za-z0-9]+)', bruto)
    return m.group(1) if m else bruto.strip().strip('"\'')

TOKEN = chave()
URL = 'https://x-access-token:%s@github.com/radardascamaras/radardascamaras.git' % TOKEN
ESTADO = os.path.join(BASE, 'estado.json')
DESTINO = os.path.join(BASE, 'coleta')

def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode != 0:
        dica = ''
        if 'Authentication failed' in r.stdout or 'Invalid username or token' in r.stdout:
            dica = ('\nDIAGNÓSTICO DA CHAVE: começa com "%s", tem %d caracteres (o normal é github_pat_ com 93). '
                    'Gere uma chave nova se estiver diferente, vencida ou revogada.' % (TOKEN[:11], len(TOKEN)))
        raise RuntimeError('falhou: %s\n%s%s' % (' '.join(cmd).replace(URL, 'URL'), r.stdout.replace(TOKEN, '***'), dica))
    return r.stdout

def main():
    try: est = json.load(open(ESTADO))
    except Exception: est = {}
    try: ped = json.load(open(os.path.join(AQUI, 'pedidos.json'), encoding='utf-8'))
    except Exception: ped = []
    pendentes = [p['url'] for p in ped if p['url'] not in est.get('pedidos_atendidos', [])]
    hoje = time.strftime('%Y-%m-%d')
    diaria = est.get('ultima_coleta') != hoje and int(time.strftime('%H')) >= 3
    if diaria and time.time() - est.get('ultima_tentativa', 0) < 3 * 3600:
        diaria = False  # a última tentativa falhou há pouco: espera 3 h antes de visitar os tribunais de novo
    if not (diaria or pendentes or '--forcar' in sys.argv):
        return
    est['ultima_tentativa'] = time.time()
    json.dump(est, open(ESTADO, 'w'), ensure_ascii=False, indent=1)
    print('Coleta iniciada (%s; pedidos pendentes: %d)' % ('diária' if diaria else 'pedidos', len(pendentes)), flush=True)
    shutil.rmtree(DESTINO, ignore_errors=True)
    run([sys.executable, os.path.join(AQUI, 'coletar.py'), '--baixar', DESTINO])
    with open(os.path.join(DESTINO, 'LEIAME.txt'), 'w', encoding='utf-8') as f:
        f.write('Coleta automática feita pela hospedagem em %s. Ramo sobrescrito a cada coleta.\n' % time.strftime('%Y-%m-%d %H:%M'))
    run(['git', 'init', '-q'], DESTINO)
    run(['git', 'add', '-A'], DESTINO)
    run(['git', '-c', 'user.name=Radar das Câmaras (hospedagem)', '-c', 'user.email=radardascamaras@users.noreply.github.com',
         'commit', '-q', '-m', 'Coleta da hospedagem %s' % time.strftime('%Y-%m-%d %H:%M')], DESTINO)
    run(['git', 'push', '-q', '-f', URL, 'HEAD:refs/heads/coleta'], DESTINO)
    rel = json.load(open(os.path.join(DESTINO, 'relatorio.json'), encoding='utf-8'))
    ok = sum(1 for t in rel['tribunais'] if t['acesso'] == 'ok')
    novos = sum(len(t['novos']) for t in rel['tribunais'])
    est['ultima_coleta'] = hoje
    est['pedidos_atendidos'] = [p['url'] for p in ped]
    est['ultimo_resultado'] = '%s: %d tribunais acessíveis, %d documentos baixados' % (rel['gerado_em'], ok, novos)
    json.dump(est, open(ESTADO, 'w'), ensure_ascii=False, indent=1)
    print(est['ultimo_resultado'])

if __name__ == '__main__':
    main()
