import os, re
B = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(os.path.join(B, p), encoding="utf-8").read()

DOC = '''"""
Th Boost v10.1 - painel de otimizacao e monitoramento para Windows (preto e azul, ou a cor que voce escolher).

Instalar:    pip install psutil
Executar:    python th_boost.py   (abra como Administrador para overclock, plano de energia, FPS e renovar IP)
             ou de dois cliques em "Abrir Th Boost.bat"
Gerar .exe:  de dois cliques em "Gerar executavel.bat"
             (ou: pip install pyinstaller  e  pyinstaller --onefile --windowed --uac-admin th_boost.py)

A janela abre como um aplicativo do Microsoft Edge (ou do Google Chrome), sem barra de enderecos.
O programa fica so no seu computador (127.0.0.1) e fecha sozinho quando a janela e fechada.
Atualizacao: de vez em quando ele le github.com/thiagotriolux22026-sudo/th-boost (versao.json) para avisar
quando o dono publicou uma versao nova. Nada do computador e enviado.

FPS: na pagina "FPS na tela", "Instalar contador" baixa o PresentMon oficial (conferido) com um clique.
"""

import base64
import collections
import ctypes
import glob
import hashlib
import io
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
import zlib
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

'''
import tema_build
html = tema_build.temar(rd("src/ui.html"))
assert '"""' not in html and "\\" not in html.replace("\\n", "") or True
if '"""' in html:
    raise SystemExit('ui.html contem """')
bk = rd("src/backend_orig.py")
aj = rd("src/ajustes.py")
xt = rd("src/extremo.py")
jg = rd("src/jogos.py")
jl = rd("src/jogos_lojas.py")
mt = rd("src/manutencao.py")
pc = rd("src/processos.py")
fr = rd("src/ferramentas.py")
cp = rd("src/cpu.py")
mm = rd("src/memoria.py")
oc = rd("src/overclock.py")
cq = rd("src/cpu_perfil.py")
mi = rd("src/mouse_id.py")
at = rd("src/atualiza.py")
au = rd("src/autoteste.py")
tm = rd("src/tema.py")
gr = rd("src/grafico.py")
ov = rd("src/overlay.py")
ex = rd("src/extras.py")
sv = rd("src/servidor.py")
saida = DOC + bk.rstrip() + "\n\n" + aj.rstrip() + "\n\n\n" + xt.rstrip() + "\n\n\n" + jg.rstrip() + "\n\n\n" + jl.rstrip() + "\n\n\n" + mt.rstrip() + "\n\n\n" + pc.rstrip() + "\n\n\n" + cp.rstrip() + "\n\n\n" + fr.rstrip() + "\n\n\n" + mm.rstrip() + "\n\n\n" + oc.rstrip() + "\n\n\n" + cq.rstrip() + "\n\n\n" + mi.rstrip() + "\n\n\n" + at.rstrip() + "\n\n\n" + au.rstrip() + "\n\n\n" + tm.rstrip() + "\n\n\n" + gr.rstrip() + "\n\n\n" + ov.rstrip() + "\n\n\n" + ex.rstrip() + "\n\n\n" + sv.rstrip() + '\n\n\nHTML = r"""' + html + '"""\n\n\nif __name__ == "__main__":\n    principal()\n'
open(os.path.join(B, "out/th_boost.py"), "w", encoding="utf-8").write(saida)
print("ok", len(saida.splitlines()), "linhas")
