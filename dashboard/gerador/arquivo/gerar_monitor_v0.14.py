#!/usr/bin/env python3
"""Gera dashboard/src/baggio_monitor_v0.14.html a partir da v0.13 (arquivada).

v0.14: com o PLC REAL ao vivo (origem PLC, leitura atual ok, nao-demo) a engrenagem (e o chip de origem) so abrem as
opcoes depois da senha padrao. Com dados simulados, sem comunicacao ou Node-RED em demo, abre direto.
E trava de OPERACAO (evita trocar para dados simulados sem querer), nao seguranca: o HTML guarda so o hash da senha.
Entrega ja na configuracao Dados simulados + Moderno (arquivo aberto direto).
Uso: python3 -B -I dashboard/gerador/gerar_monitor_v0.14.py   (aborta se o destino existir, se a v0.13 mudou ou se o historico nao tem a versao)
"""
import json, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
VERSAO = "0.14"
SENHA, SAL = "baggio", "baggio-opc-v1"
ORIG = RAIZ / "dashboard/arquivo/baggio_monitor_v0.13.html"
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
        sys.exit(f"ABORTA: trecho da v0.13 mudou ({s.count(velho)}x): {velho[:90]!r}")
    s = s.replace(velho, novo)

# funcao de hash unica: a mesma no HTML e aqui (rodada pelo node) -> o hash gravado nunca diverge
HASH_JS = r'''const cyrb53=(str,seed=0)=>{let h1=0xdeadbeef^seed,h2=0x41c6ce57^seed;for(let i=0,ch;i<str.length;i++){ch=str.charCodeAt(i);h1=Math.imul(h1^ch,2654435761);h2=Math.imul(h2^ch,1597334677);}h1=Math.imul(h1^(h1>>>16),2246822507);h1^=Math.imul(h2^(h2>>>13),3266489909);h2=Math.imul(h2^(h2>>>16),2246822507);h2^=Math.imul(h1^(h1>>>13),3266489909);return (4294967296*(2097151&h2)+(h1>>>0)).toString(16);};'''
HASH = subprocess.run(["node", "-e", HASH_JS + f'process.stdout.write(cyrb53({SAL!r}+{SENHA!r}))'], capture_output=True, text=True, check=True).stdout.strip()

troca('<meta name="app-version" content="0.13">', f'<meta name="app-version" content="{VERSAO}">')
troca('  BAGGIO MONITOR v0.13  (SOMENTE LEITURA)', f'  BAGGIO MONITOR v{VERSAO}  (SOMENTE LEITURA)')
troca('    v0.13 Bomba 2 espelhada', f'    v{VERSAO} Senha na engrenagem quando o PLC real esta ao vivo.\n    v0.13 Bomba 2 espelhada')
troca('const VERSAO = "0.13";', f'const VERSAO = "{VERSAO}";')
a = s.find("const HIST_VERSOES = "); b = s.find(";\n", a)
s = s[:a] + "const HIST_VERSOES = " + json.dumps(HIST, ensure_ascii=False) + s[b:]

# 1) caixa de senha
troca('  <button class="btn" id="btnTela" type="button">Tela cheia</button>\n</div>\n',
 '''  <button class="btn" id="btnTela" type="button">Tela cheia</button>
</div>
<div id="senha" class="opc" role="dialog" aria-label="Senha das opções" hidden>
  <form id="senhaForm" autocomplete="off">
    <p style="margin:0 0 8px"><b>PLC ao vivo.</b> Digite a senha para abrir as opções.</p>
    <input id="senhaIn" type="password" autocomplete="off" aria-label="Senha" style="width:100%;box-sizing:border-box;padding:8px;font:inherit;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink)">
    <p id="senhaErro" role="alert" style="margin:6px 0 0;min-height:1.2em;color:var(--bad);font-weight:600"></p>
    <button class="btn" type="submit" style="margin:4px 0 0">Liberar</button><button class="btn" type="button" id="senhaCancela">Cancelar</button>
  </form>
</div>
''')

# 2) logica da trava
troca('/* painel de opcoes: origem dos dados, visual, animacao, tela cheia. Aberto pela engrenagem ou pelo chip de origem. */\nconst Opc = {\n  iniciar(){\n',
 '''/* TRAVA DA ENGRENAGEM: com o PLC real ao vivo, as opcoes (inclusive voltar para dados simulados) pedem a senha padrao.
   Trava de operacao, NAO e seguranca: o HTML so guarda o hash. Dados simulados / sem comunicacao / Node-RED em demo: abre direto. */
const Trava = {
  SAL:"%SAL%", HASH:"%HASH%", erros:0, ate:0, liberar:null,
  hash(s){ %HASHJS% return cyrb53(s); },
  ativa(){ return Dados.fonte==="cpu" && !!Dados.contrato && !!Dados.estado && !Dados.semCom && Dados.estado.origem!=="demo"; },
  pedir(alvo, liberar){
    const box = $("#senha"), r = alvo.getBoundingClientRect();
    $("#senhaIn").value = ""; $("#senhaErro").textContent = ""; this.liberar = liberar; box.hidden = false;
    box.style.top = (r.bottom+6)+"px"; box.style.right = Math.max(8, innerWidth-r.right)+"px"; $("#senhaIn").focus();
  },
  fechar(){ $("#senha").hidden = true; this.liberar = null; },
  iniciar(){
    $("#senhaForm").addEventListener("submit", e=>{ e.preventDefault();
      const msg = $("#senhaErro"), inp = $("#senhaIn");
      if (Date.now() < this.ate) { msg.textContent = "Aguarde alguns segundos."; return; }
      if (this.hash(this.SAL+inp.value.trim()) === this.HASH) { const f = this.liberar; this.erros = 0; this.fechar(); if (f) f(); }
      else { this.erros++; if (this.erros>=3) { this.ate = Date.now()+5000; this.erros = 0; } msg.textContent = "Senha incorreta."; inp.value = ""; inp.focus(); }
    });
    $("#senhaCancela").addEventListener("click", ()=>this.fechar());
    document.addEventListener("keydown", e=>{ if (e.key==="Escape" && !$("#senha").hidden) { this.fechar(); $("#btnOpc").focus(); } });
    document.addEventListener("click", e=>{ if (!$("#senha").hidden && !e.target.closest("#senha,#btnOpc,#pDados")) this.fechar(); });
  }
};
/* painel de opcoes: origem dos dados, visual, animacao, tela cheia. Aberto pela engrenagem ou pelo chip de origem. */
const Opc = {
  iniciar(){
    Trava.iniciar();
'''.replace("%SAL%", SAL).replace("%HASH%", HASH).replace("%HASHJS%", HASH_JS))
troca('e=>{ e.stopPropagation(); if (pop.hidden) abrir(b); else fechar(); }));',
      'e=>{ e.stopPropagation(); if (!pop.hidden) fechar(); else if (!$("#senha").hidden) Trava.fechar(); else if (Trava.ativa()) Trava.pedir(b, ()=>abrir(b)); else abrir(b); }));')
troca('window.Baggio = {Dados, Mapa, Alarmes, Overview, Anim, Opc,', 'window.Baggio = {Dados, Mapa, Alarmes, Overview, Anim, Opc, Trava,')
# dica da engrenagem
troca('    dd.className = "chip-h "+cl; dd.textContent = tx; dd.title = tt;',
      '    dd.className = "chip-h "+cl; dd.textContent = tx; dd.title = tt;\n    $("#btnOpc").title = Trava.ativa() ? "Opções (PLC ao vivo: pede senha)" : "Opções";')
DEST.write_text(s, encoding="utf-8")
print("ok", DEST.relative_to(RAIZ), len(s)//1024, "KB")
