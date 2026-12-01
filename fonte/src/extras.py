# ---------------- v10.1: aviso de temperatura, limpeza automática semanal e teste de desempenho ----------------


def segundos_parado():
    """Há quantos segundos ninguém mexe no mouse ou no teclado (0 se não der para saber)."""
    if not IS_WIN:
        return 0.0

    class _Ultimo(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

    u = _Ultimo(ctypes.sizeof(_Ultimo), 0)
    try:
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u)):
            return 0.0
        agora = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
        return ((agora - u.dwTime) & 0xFFFFFFFF) / 1000.0
    except (OSError, AttributeError):
        return 0.0


# ----- aviso de temperatura -----
# Limites de alerta (graus). Processador: a "zona térmica" do Windows (precisa de Administrador). Placa: NVIDIA pela NVML.
TEMP_CPU_ALERTA, TEMP_GPU_ALERTA, TEMP_FOLGA = 92, 88, 6
TEMP_DICAS = ["Confira se as saídas de ar não estão tapadas (no notebook, use numa mesa, não na cama ou no colo).",
              "Na página Resfriamento, o perfil “Fresco” baixa vários graus quase sem perder desempenho.",
              "Limite o FPS do jogo ao Hz do monitor: a placa trabalha menos e esquenta menos.",
              "Se o PC tem mais de 2 anos, uma limpeza interna e pasta térmica nova costumam baixar bastante."]


def temp_avaliar(cpu, gpu, ativo):
    """Função pura: devolve o alerta novo ({'cpu','gpu','texto','curto'}) ou None. 'ativo' é o alerta atual:
    ele só some quando a temperatura cai TEMP_FOLGA graus abaixo do limite (não fica piscando)."""
    q_cpu = cpu is not None and cpu >= (TEMP_CPU_ALERTA - (TEMP_FOLGA if ativo and ativo.get("cpu") else 0))
    q_gpu = gpu is not None and gpu >= (TEMP_GPU_ALERTA - (TEMP_FOLGA if ativo and ativo.get("gpu") else 0))
    if not (q_cpu or q_gpu):
        return None
    partes = []
    if q_cpu:
        partes.append(f"processador em {cpu:.0f}°C")
    if q_gpu:
        partes.append(f"placa de vídeo em {gpu:.0f}°C")
    curto = " e ".join(partes)
    curto = curto[0].upper() + curto[1:] + "."
    return {"cpu": cpu if q_cpu else None, "gpu": gpu if q_gpu else None, "curto": curto,
            "texto": curto + " Acima disso o PC corta a velocidade para não esquentar mais (e pode travar).",
            "dicas": TEMP_DICAS}


class ExtrasMixin:

    def extras_iniciar_estado(self):
        self.temp_alerta = None
        self.bench = {"estado": "nunca", "fase": "", "fracao": 0.0, "erro": ""}
        threading.Thread(target=self._vigiar_temp, daemon=True).start()
        threading.Thread(target=self._vigiar_limpeza, daemon=True).start()

    # ----- temperatura -----

    def _vigiar_temp(self):
        time.sleep(15)
        ultimo_msg = 0.0
        while not self.fechando:
            try:
                if CONFIG.get("temp_aviso", True):
                    cpu = temperatura_zona_windows()[0] if e_admin() else None
                    g = ler_gpu() or {}
                    novo = temp_avaliar(cpu, g.get("temp"), self.temp_alerta)
                    if novo and not self.temp_alerta and time.time() - ultimo_msg > 900:
                        self.msg("Temperatura alta: " + novo["curto"])
                        ultimo_msg = time.time()
                    self.temp_alerta = novo
                else:
                    self.temp_alerta = None
            except Exception:
                pass
            time.sleep(30)

    # ----- limpeza automática semanal -----

    def limpeza_auto_estado(self):
        c = CONFIG.get("limpeza_auto") if isinstance(CONFIG.get("limpeza_auto"), dict) else {}
        return {"ligada": c.get("ligada", True), "ultima": c.get("ultima"), "mb": c.get("mb")}

    def limpeza_auto_definir(self, ligar):
        if not isinstance(ligar, bool):
            raise ValueError("pedido inválido")
        c = dict(self.limpeza_auto_estado())
        c["ligada"] = ligar
        CONFIG["limpeza_auto"] = c
        salvar_config()
        self.msg("Limpeza automática semanal ligada." if ligar else "Limpeza automática semanal desligada.")

    def _limpeza_pode(self):
        return not (self.mon.jogando or self.sessao or self.otim["ativo"] or self.ext["ativo"]
                    or self.pre["ativo"] or self.bench["estado"] == "rodando")

    def _vigiar_limpeza(self):
        time.sleep(120)  # deixa o PC terminar de ligar
        while not self.fechando:
            try:
                c = self.limpeza_auto_estado()
                if c["ligada"]:
                    if not isinstance(c.get("ultima"), (int, float)):
                        CONFIG["limpeza_auto"] = dict(c, ultima=time.time())  # 1ª vez: conta a semana a partir de agora
                        salvar_config()
                    elif (time.time() - c["ultima"] >= 7 * 86400 and segundos_parado() >= 180
                          and self._limpeza_pode()):
                        total = 0
                        for g in ("temp", "win"):  # só lixo de verdade: nada de cache de navegador nem ajustes
                            total += limpar_grupo(g, parar=lambda: self.fechando or not self._limpeza_pode())["bytes"]
                        CONFIG["limpeza_auto"] = dict(c, ultima=time.time(), mb=round(total / 1048576, 1))
                        salvar_config()
                        self.estat_limpeza(total)
                        self.msg(f"Limpeza automática da semana: ~{tam_texto(total)} de lixo apagados.")
            except Exception:
                pass
            time.sleep(300)

    # ----- teste de desempenho -----

    def bench_snapshot(self):
        hist = CONFIG.get("bench") if isinstance(CONFIG.get("bench"), list) else []
        return dict(self.bench, historico=hist[-8:])

    def bench_iniciar(self):
        if self.bench["estado"] == "rodando":
            return
        if self.otim["ativo"] or self.ext["ativo"]:
            return self.msg("Espere a otimização terminar para fazer o teste.")
        self.bench = {"estado": "rodando", "fase": "Preparando...", "fracao": 0.0, "erro": ""}
        threading.Thread(target=self._bench_rodar, daemon=True).start()

    def _bench_rodar(self):
        B = self.bench
        passos = [("Processador (1 núcleo)", "cpu1", bench_cpu_um), ("Processador (todos os núcleos)", "cpun", bench_cpu_todos),
                  ("Memória RAM", "mem", bench_memoria), ("Disco", "disco", bench_disco),
                  ("Tempo de resposta do Windows", "resp", bench_resposta)]
        res = {}
        try:
            for i, (nome, chave, fn) in enumerate(passos):
                if self.fechando:
                    return
                B["fase"], B["fracao"] = nome + "...", i / len(passos)
                res[chave] = fn()
            B["fracao"] = 1.0
            r = bench_resultado(res)
            r["quando"] = datetime.now().strftime("%d/%m/%Y %H:%M")
            r["t"] = time.time()
            hist = CONFIG.get("bench") if isinstance(CONFIG.get("bench"), list) else []
            if hist and isinstance(hist[-1].get("t"), (int, float)) and r["t"] - hist[-1]["t"] < 180:
                r["seguido"] = True  # o processador ainda estava quente do teste anterior
            CONFIG["bench"] = (hist + [r])[-8:]
            salvar_config()
            B.update(estado="pronto", fase="Pronto")
            self.msg(f"Teste de desempenho: nota {r['nota']}.")
        except Exception as erro:
            B.update(estado="erro", fase="", erro=f"O teste parou: {erro}")


# ----- medidas do teste (cada uma leva ~2 s; números maiores são melhores, menos o tempo de resposta) -----

def _dados_teste(tam):
    """Dados meio repetidos (como arquivos de verdade): a compressão dá trabalho de verdade ao processador."""
    base = bytes(range(256)) * 64 + os.urandom(16384)
    return (base * (tam // len(base) + 1))[:tam]


_BLOCO = None


def _bloco():
    global _BLOCO
    if _BLOCO is None:
        _BLOCO = _dados_teste(1 << 20)
    return _BLOCO


def _comprimir_por(segundos, parar=None):
    """Comprime blocos de 1 MB por 'segundos'. Devolve MB processados."""
    bloco, n, fim = _bloco(), 0, time.perf_counter() + segundos
    while time.perf_counter() < fim and not (parar and parar()):
        zlib.compress(bloco, 6)
        n += 1
    return n


# v10.1: cada parte é medida 3 vezes em rodadas curtas e fica a MELHOR. Um clique, uma notificação ou o antivírus
# no meio de uma rodada não derrubam a nota, e dois testes seguidos dão quase o mesmo número.

def _melhor_de(rodadas, fn):
    return max(fn() for _ in range(rodadas))


def bench_cpu_um():
    _comprimir_por(0.3)  # aquece (o processador sai do modo econômico)

    def rodada():
        t0 = time.perf_counter()
        mb = _comprimir_por(0.7)
        return mb / (time.perf_counter() - t0)
    return round(_melhor_de(3, rodada), 1)  # MB/s


def bench_cpu_todos():
    n = max(1, psutil.cpu_count(logical=True) or 1)

    def rodada():
        total = [0] * n

        def trab(i):
            total[i] = _comprimir_por(0.8)  # o zlib solta o GIL: as threads rodam de verdade em paralelo
        ths = [threading.Thread(target=trab, args=(i,)) for i in range(n)]
        t0 = time.perf_counter()
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        return sum(total) / (time.perf_counter() - t0)
    return round(_melhor_de(3, rodada), 1)  # MB/s


def bench_memoria():
    tam = 64 << 20
    a, b = bytearray(tam), bytearray(tam)
    mv_a, mv_b = memoryview(a), memoryview(b)
    mv_b[:] = mv_a  # aquece

    def rodada():
        n, t0 = 0, time.perf_counter()
        while time.perf_counter() - t0 < 0.5:
            mv_b[:] = mv_a
            n += 1
        return n * tam / (time.perf_counter() - t0) / 1024 ** 3
    gbps = _melhor_de(3, rodada)
    mv_a.release()
    mv_b.release()
    return round(gbps, 2)  # GB/s copiados (os 128 MB de teste são soltos ao sair da função)


def bench_disco():
    """Grava 256 MB (sequencial) e 300 blocos de 4 KB com confirmação (como o Windows e os jogos salvam).
    Devolve {'seq': MB/s, 'iops': gravações pequenas por segundo}. O arquivo de teste é apagado no fim."""
    pasta = tempfile.gettempdir()
    if psutil.disk_usage(pasta).free < 2 * 1024 ** 3:
        return {"seq": None, "iops": None}
    arq = os.path.join(pasta, f"thboost_teste_{os.getpid()}.tmp")
    bloco = _dados_teste(4 << 20)
    try:
        t0 = time.perf_counter()
        with open(arq, "wb", buffering=0) as f:
            for _ in range(64):
                f.write(bloco)
            os.fsync(f.fileno())
        seq = 256 / (time.perf_counter() - t0)
        peq = os.urandom(4096)
        with open(arq, "r+b", buffering=0) as f:
            t0, n = time.perf_counter(), 0
            while n < 300 and time.perf_counter() - t0 < 3:
                f.seek((n * 7919 % 60000) * 4096)
                f.write(peq)
                os.fsync(f.fileno())
                n += 1
            iops = n / (time.perf_counter() - t0)
        return {"seq": round(seq), "iops": round(iops)}
    finally:
        try:
            os.remove(arq)
        except OSError:
            pass


def bench_resposta():
    """Quanto o Windows atrasa para acordar um programa que pediu 1 ms (o "engasgo" que se sente no mouse e nos jogos).
    Devolve {'media': ms (mediana), 'pior': ms dos 5% piores}. Mediana e 5% (e não 1%): um engasgo isolado não
    muda a nota."""
    atrasos = []
    for _ in range(400):
        t0 = time.perf_counter()
        time.sleep(0.001)
        atrasos.append((time.perf_counter() - t0) * 1000 - 1.0)
    atrasos.sort()
    return {"media": round(max(0.0, atrasos[len(atrasos) // 2]), 2), "pior": round(max(0.0, atrasos[int(len(atrasos) * 0.95)]), 2)}


# Nota 1000 em cada parte = PC gamer médio atual (6 núcleos/12 threads, DDR4 rápida, SSD NVMe). Notebook de
# escritório de alguns anos fica perto de 400-600; PC gamer topo de linha passa de 1500.
BENCH_REF = {"cpu1": 40.0, "cpun": 300.0, "mem": 10.0, "seq": 1000.0, "iops": 2000.0, "resp": 1.0}
BENCH_PESOS = {"cpu1": 0.25, "cpun": 0.25, "mem": 0.15, "disco": 0.2, "resp": 0.15}


def bench_resultado(res):
    """Função pura: medidas -> notas (1000 = PC médio) e a nota geral (média geométrica ponderada)."""
    d = res.get("disco") or {}
    p = {"cpu1": res["cpu1"] / BENCH_REF["cpu1"] * 1000, "cpun": res["cpun"] / BENCH_REF["cpun"] * 1000,
         "mem": res["mem"] / BENCH_REF["mem"] * 1000}
    if d.get("seq") and d.get("iops"):
        p["disco"] = math.sqrt(d["seq"] / BENCH_REF["seq"] * d["iops"] / BENCH_REF["iops"]) * 1000
    r = res.get("resp") or {}
    atraso = max(0.05, (r.get("media") or 0) * 0.6 + (r.get("pior") or 0) * 0.4)
    p["resp"] = BENCH_REF["resp"] / atraso * 1000
    p = {k: max(1, min(5000, round(v))) for k, v in p.items()}
    soma_pesos = sum(BENCH_PESOS[k] for k in p)
    nota = math.exp(sum(BENCH_PESOS[k] * math.log(v) for k, v in p.items()) / soma_pesos)
    return {"nota": round(nota), "partes": p, "medidas": {"cpu1": res["cpu1"], "cpun": res["cpun"], "mem": res["mem"],
                                                        "disco": d, "resp": r}}
