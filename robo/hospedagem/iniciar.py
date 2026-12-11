#!/usr/bin/env python3
"""Radar das Câmaras - disparador da hospedagem. Fica em /home/caesocom/radar/iniciar.py.

O cron chama este arquivo a cada 15 minutos. Ele atualiza a cópia do repositório (pasta repo/)
e executa repo/robo/hospedagem.py, que decide se há coleta a fazer.
A chave do GitHub fica no arquivo .token, na mesma pasta (nunca dentro de public_html).
Registro das execuções: log.txt (mantém as últimas 1000 linhas).
"""
import fcntl, os, subprocess, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(BASE, 'repo')
LOG = os.path.join(BASE, 'log.txt')

def log(msg):
    linhas = []
    if os.path.exists(LOG):
        linhas = open(LOG, encoding='utf-8', errors='ignore').read().splitlines()[-999:]
    linhas.append(time.strftime('%Y-%m-%d %H:%M ') + msg.strip())
    open(LOG, 'w', encoding='utf-8').write('\n'.join(linhas) + '\n')

def main():
    trava = open(os.path.join(BASE, '.trava'), 'w')
    try:
        fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return  # execução anterior ainda em andamento
    tok = open(os.path.join(BASE, '.token')).read().strip()
    url = 'https://radar:%s@github.com/radardascamaras/radardascamaras.git' % tok
    def git(args, cwd=None):
        r = subprocess.run(['git'] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        if r.returncode != 0:
            raise RuntimeError('git %s: %s' % (args[0], r.stdout.replace(tok, '***')))
    try:
        if not os.path.isdir(os.path.join(REPO, '.git')):
            git(['clone', '-q', '--depth', '1', url, REPO])
            git(['remote', 'set-url', 'origin', 'https://github.com/radardascamaras/radardascamaras.git'], REPO)
            log('repositório clonado')
        else:
            git(['fetch', '-q', '--depth', '1', url, 'main'], REPO)
            git(['reset', '-q', '--hard', 'FETCH_HEAD'], REPO)
        env = dict(os.environ, RADAR_BASE=BASE, RADAR_GIT_URL=url)
        r = subprocess.run([sys.executable, os.path.join(REPO, 'robo', 'hospedagem.py')] + sys.argv[1:], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        saida = r.stdout.replace(tok, '***').strip()
        if saida: log(saida[-3000:])
    except Exception as ex:
        log('ERRO: ' + str(ex).replace(tok, '***')[-3000:])

if __name__ == '__main__':
    main()
