#!/usr/bin/env python3
"""Gera dashboard/src/baggio_monitor_v0.15.html a partir da v0.14 (arquivada).

v0.15: retirado o bloqueio de 5 s apos 3 erros de senha (nao foi pedido). Senha errada so mostra "Senha incorreta." e pode
tentar de novo na hora. O resto da trava (senha com PLC real ao vivo) segue igual.
Uso: python3 -B -I dashboard/gerador/gerar_monitor_v0.15.py   (aborta se o destino existir, se a v0.14 mudou ou se o historico nao tem a versao)
"""
import json, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
VERSAO = "0.15"
ORIG = RAIZ / "dashboard/arquivo/baggio_monitor_v0.14.html"
DEST = RAIZ / f"dashboard/src/baggio_monitor_v{VERSAO}.html"
if DEST.exists() and "--forcar" not in sys.argv:
    sys.exit(f"ABORTA: {DEST.name} ja existe (versao nova, nunca sobrescrever)")
HIST = json.loads((RAIZ / "docs/historico_versoes.json").read_text(encoding="utf-8"))
if HIST["atual"] != VERSAO or HIST["versoes"][0]["v"] != VERSAO:
    sys.exit(f"ABORTA: docs/historico_versoes.json nao esta atualizado para a v{VERSAO}")
s = ORIG.read_text(encoding="utf-8")

def troca(velho, novo, n=1):
    global s
    if s.count(velho) != n:
        sys.exit(f"ABORTA: trecho da v0.14 mudou ({s.count(velho)}x): {velho[:90]!r}")
    s = s.replace(velho, novo)

troca('<meta name="app-version" content="0.14">', f'<meta name="app-version" content="{VERSAO}">')
troca('  BAGGIO MONITOR v0.14  (SOMENTE LEITURA)', f'  BAGGIO MONITOR v{VERSAO}  (SOMENTE LEITURA)')
troca('    v0.14 Senha na engrenagem', f'    v{VERSAO} Sem bloqueio de 5 s apos erros de senha.\n    v0.14 Senha na engrenagem')
troca('const VERSAO = "0.14";', f'const VERSAO = "{VERSAO}";')
a = s.find("const HIST_VERSOES = "); b = s.find(";\n", a)
s = s[:a] + "const HIST_VERSOES = " + json.dumps(HIST, ensure_ascii=False) + s[b:]

troca('      if (Date.now() < this.ate) { msg.textContent = "Aguarde alguns segundos."; return; }\n', '')
troca('else { this.erros++; if (this.erros>=3) { this.ate = Date.now()+5000; this.erros = 0; } msg.textContent', 'else { msg.textContent')
troca('SAL:', 'SAL:', 1)
troca(', erros:0, ate:0, liberar:null', ', liberar:null')
troca('const f = this.liberar; this.erros = 0; this.fechar();', 'const f = this.liberar; this.fechar();')
DEST.write_text(s, encoding="utf-8")
print("ok", DEST.relative_to(RAIZ), len(s)//1024, "KB")
