"""Monta uma versão nova do Th Boost para publicar no GitHub.

Uso (na pasta do repositório):   python fonte/publicar.py "texto da novidade 1" "novidade 2" ...

O que ele faz:
  1) roda o fonte/build.py (gera fonte/out/th_boost.py);
  2) lê a versão (VERSAO = "vX.Y") de dentro do th_boost.py;
  3) cria download/Th-Boost-vX.Y.zip (completo) e download/atualizacao/Th-Boost-vX.Y-atualizacao.zip
     com os arquivos de fonte/pacote (LEIAME, ícone e .bat) + o th_boost.py novo;
  4) escreve o versao.json com a impressão digital (SHA-256) do ZIP de atualização.
Depois é só fazer commit e push: quem estiver usando o Th Boost recebe o aviso "O dono atualizou".
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REPO = "thiagotriolux22026-sudo/th-boost"
COMPLETO = ("th_boost.py", "Th Boost.ico", "Abrir Th Boost.bat", "Criar atalho na area de trabalho.bat",
            "Encerrar Th Boost.bat", "Gerar executavel.bat", "LEIAME.txt")
ATUALIZACAO = ("th_boost.py", "LEIAME.txt", "Th Boost.ico")
DATA_FIXA = (2026, 1, 1, 0, 0, 0)  # data igual em todos os arquivos: o mesmo conteúdo gera sempre o mesmo ZIP


def arquivo(nome):
    pasta = os.path.join(AQUI, "out") if nome == "th_boost.py" else os.path.join(AQUI, "pacote")
    with open(os.path.join(pasta, nome), "rb") as f:
        return f.read()


def gravar_zip(destino, nomes):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nome in nomes:
            info = zipfile.ZipInfo(nome, DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, arquivo(nome))
    with open(destino, "rb") as f:
        dados = f.read()
    return hashlib.sha256(dados).hexdigest(), len(dados)


def principal():
    novidades = [n.strip()[:160] for n in sys.argv[1:] if n.strip()][:8]
    subprocess.run([sys.executable, os.path.join(AQUI, "build.py")], check=True, cwd=AQUI)
    texto = arquivo("th_boost.py").decode("utf-8")
    compile(texto, "th_boost.py", "exec")
    versao = re.search(r'^VERSAO = "(v[\d.]+)"', texto, re.M).group(1)
    completo = os.path.join(RAIZ, "download", f"Th-Boost-{versao}.zip")
    atual = os.path.join(RAIZ, "download", "atualizacao", f"Th-Boost-{versao}-atualizacao.zip")
    gravar_zip(completo, COMPLETO)
    sha, tam = gravar_zip(atual, ATUALIZACAO)
    info = {"versao": versao,
            "zip": f"https://github.com/{REPO}/raw/main/download/atualizacao/Th-Boost-{versao}-atualizacao.zip",
            "sha256": sha, "tamanho": tam, "data": datetime.date.today().isoformat(), "novidades": novidades}
    with open(os.path.join(RAIZ, "versao.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Pronto: {versao}\n  {completo}\n  {atual}\n  sha256 {sha} ({tam} bytes)")


if __name__ == "__main__":
    principal()
