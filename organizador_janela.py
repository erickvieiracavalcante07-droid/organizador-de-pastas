"""
Organizador de Pastas 0.2 (beta) - Windows
Separa os arquivos soltos de uma pasta em subpastas.

Novidades da 0.2:
  - Separar por data (ano e mês), além de por tipo
  - Regras próprias (nome contém X -> pasta Y)
  - Modo claro e escuro, com visual novo
  - Barra de progresso e resumo por categoria
"""

import json
import os
import re
import shutil
import sys
import tkinter as tk
from collections import Counter
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

VERSAO = "0.2 beta"
NOME_APP = "Organizador de Pastas"

CATEGORIAS = {
    "Imagens": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"},
    "Musicas": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"},
    "Documentos": {".pdf", ".doc", ".docx", ".txt", ".xls", ".xlsx",
                   ".ppt", ".pptx", ".csv", ".odt"},
    "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Programas": {".exe", ".msi", ".bat"},
}
IGNORAR_EXT = {".crdownload", ".part", ".tmp"}
IGNORAR_NOMES = {"desktop.ini", "thumbs.db"}

MODOS = ["Por tipo", "Por tipo e data (ano/mês)", "Só por data (ano/mês)"]

CLARO = dict(
    bg="#f5f7fb", card="#ffffff", fg="#0f172a", muted="#64748b", borda="#dbe3ee",
    acento="#2563eb", acento_hover="#1d4ed8", acento_fg="#ffffff", entrada="#ffffff",
    log_bg="#ffffff", log_fg="#0f172a", ok="#15803d", erro="#dc2626", info="#2563eb",
)
ESCURO = dict(
    bg="#0b1220", card="#111b2e", fg="#e8eefc", muted="#9fb0cc", borda="#23324d",
    acento="#3b82f6", acento_hover="#60a5fa", acento_fg="#07101f", entrada="#16233b",
    log_bg="#0e1728", log_fg="#e8eefc", ok="#4ade80", erro="#f87171", info="#60a5fa",
)

if getattr(sys, "frozen", False):
    ESTE_ARQUIVO = Path(sys.executable).resolve()
else:
    ESTE_ARQUIVO = Path(__file__).resolve()


# ---------------------------------------------------------------- utilidades
def recurso(nome: str) -> Path:
    """Acha um arquivo junto do programa (funciona como .py e como .exe)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / nome


def pasta_config() -> Path:
    base = os.environ.get("APPDATA")
    raiz = Path(base) if base else Path.home() / ".config"
    return raiz / "OrganizadorDePastas"


def nome_pasta_valido(nome: str) -> str:
    nome = re.sub(r'[<>:"/\\|?*]', "", nome).strip().rstrip(". ")
    return nome[:60]


def carregar_config() -> dict:
    cfg = {"tema": "auto", "pasta": str(Path.home() / "Downloads"),
           "modo": MODOS[0], "regras": []}
    try:
        dados = json.loads((pasta_config() / "config.json").read_text(encoding="utf-8"))
        if isinstance(dados, dict):
            if dados.get("tema") in ("auto", "claro", "escuro"):
                cfg["tema"] = dados["tema"]
            if isinstance(dados.get("pasta"), str) and dados["pasta"]:
                cfg["pasta"] = dados["pasta"]
            if dados.get("modo") in MODOS:
                cfg["modo"] = dados["modo"]
            if isinstance(dados.get("regras"), list):
                for r in dados["regras"]:
                    if (isinstance(r, dict) and isinstance(r.get("contem"), str)
                            and isinstance(r.get("pasta"), str)):
                        pasta = nome_pasta_valido(r["pasta"])
                        if r["contem"].strip() and pasta:
                            cfg["regras"].append({"contem": r["contem"].strip(), "pasta": pasta})
    except Exception:
        pass  # sem configuração salva, usa os padrões
    return cfg


def salvar_config(cfg: dict) -> None:
    try:
        pasta = pasta_config()
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "config.json").write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def sistema_escuro() -> bool:
    try:
        import winreg
        chave = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except Exception:
        return False


# ------------------------------------------------------------------- lógica
def categoria_do_arquivo(arquivo: Path) -> str:
    ext = arquivo.suffix.lower()
    for nome, extensoes in CATEGORIAS.items():
        if ext in extensoes:
            return nome
    return "Outros"


def destino_livre(destino: Path) -> Path:
    """Se já existir um arquivo com o mesmo nome, adiciona (1), (2)..."""
    if not destino.exists():
        return destino
    n = 1
    while True:
        novo = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        if not novo.exists():
            return novo
        n += 1


def destino_relativo(arquivo: Path, data: datetime, modo: str, regras: list) -> tuple:
    """Devolve (subpasta relativa, rótulo para o resumo).

    As regras próprias valem primeiro. Sem regra, usa a categoria por tipo.
    No modo "Só por data", arquivos sem regra vão direto para ano/mês.
    """
    nome = arquivo.name.lower()
    base = None
    for r in regras:
        if r["contem"].lower() in nome:
            base = r["pasta"]
            break
    if base is None and modo != MODOS[2]:
        base = categoria_do_arquivo(arquivo)

    data_rel = Path(f"{data.year}") / f"{data.month:02d}"
    if modo == MODOS[0]:
        return Path(base), base
    if modo == MODOS[1]:
        return Path(base) / data_rel, base
    # só por data
    if base is None:
        return data_rel, data_rel.as_posix()
    return Path(base) / data_rel, base


def planejar(pasta: Path, modo: str, regras: list) -> list:
    """Lista (origem, subpasta relativa, rótulo) dos arquivos soltos da pasta."""
    plano = []
    for item in sorted(pasta.iterdir(), key=lambda p: p.name.lower()):
        if not item.is_file():
            continue
        if item.suffix.lower() in IGNORAR_EXT or item.name.lower() in IGNORAR_NOMES:
            continue
        if item.name.startswith("."):
            continue
        try:
            if item.resolve() == ESTE_ARQUIVO:
                continue  # não mover o próprio programa
            data = datetime.fromtimestamp(item.stat().st_mtime)
        except OSError:
            continue
        rel, rotulo = destino_relativo(item, data, modo, regras)
        plano.append((item, rel, rotulo))
    return plano


def mover(origem: Path, pasta_destino: Path, criadas: list) -> Path:
    """Move o arquivo e anota as pastas que foram criadas no caminho."""
    faltando = []
    p = pasta_destino
    while not p.exists():
        faltando.append(p)
        p = p.parent
    pasta_destino.mkdir(parents=True, exist_ok=True)
    criadas.extend(reversed(faltando))  # pai primeiro
    destino = destino_livre(pasta_destino / origem.name)
    shutil.move(str(origem), str(destino))
    return destino


# ---------------------------------------------------------- janela de regras
class DialogoRegras(tk.Toplevel):
    def __init__(self, app: "App") -> None:
        super().__init__(app)
        self.app = app
        c = app.cores
        self.title("Regras próprias")
        self.transient(app)
        self.resizable(False, False)
        self.configure(bg=c["bg"], padx=20, pady=16)
        try:
            self.iconbitmap(str(recurso("organizador_icone.ico")))
        except Exception:
            pass

        ttk.Label(self, text="Regras próprias", style="Titulo.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(self, text="Valem antes das pastas por tipo. Maiúsculas e minúsculas não importam.",
                  style="Muted.TLabel").grid(row=1, column=0, columnspan=3, sticky="w")

        ttk.Label(self, text="Se o nome contiver").grid(row=2, column=0, sticky="w", pady=(14, 2))
        ttk.Label(self, text="Mover para a pasta").grid(row=2, column=1, sticky="w", pady=(14, 2), padx=(10, 0))
        self.e_contem = ttk.Entry(self, width=24)
        self.e_contem.grid(row=3, column=0, sticky="ew")
        self.e_pasta = ttk.Entry(self, width=24)
        self.e_pasta.grid(row=3, column=1, sticky="ew", padx=(10, 0))
        ttk.Button(self, text="Adicionar", style="Acento.TButton", command=self.adicionar).grid(
            row=3, column=2, padx=(10, 0))

        self.lista = tk.Listbox(
            self, height=8, width=62, activestyle="none", relief="flat", highlightthickness=1,
            bg=c["entrada"], fg=c["fg"], selectbackground=c["acento"], selectforeground=c["acento_fg"],
            highlightbackground=c["borda"], highlightcolor=c["acento"], font=("Segoe UI", 10))
        self.lista.grid(row=4, column=0, columnspan=3, sticky="ew", pady=14)

        ttk.Button(self, text="Remover selecionada", command=self.remover).grid(row=5, column=0, sticky="w")
        ttk.Button(self, text="Fechar", command=self.destroy).grid(row=5, column=2, sticky="e")

        self._preencher()
        self.bind("<Return>", lambda _e: self.adicionar())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        self.geometry(f"+{app.winfo_x() + 60}+{app.winfo_y() + 60}")
        app._barra_titulo(app.escuro, self)
        self.e_contem.focus_set()
        self.grab_set()

    def _preencher(self) -> None:
        self.lista.delete(0, "end")
        for r in self.app.cfg["regras"]:
            self.lista.insert("end", f'{r["contem"]}   →   {r["pasta"]}')

    def adicionar(self) -> None:
        contem = self.e_contem.get().strip()
        pasta = nome_pasta_valido(self.e_pasta.get())
        if not contem or not pasta:
            messagebox.showwarning("Regra incompleta",
                                   "Preencha o trecho do nome e um nome de pasta válido.", parent=self)
            return
        self.app.cfg["regras"].append({"contem": contem, "pasta": pasta})
        salvar_config(self.app.cfg)
        self._preencher()
        self.e_contem.delete(0, "end")
        self.e_pasta.delete(0, "end")
        self.e_contem.focus_set()

    def remover(self) -> None:
        sel = self.lista.curselection()
        if not sel:
            return
        del self.app.cfg["regras"][sel[0]]
        salvar_config(self.app.cfg)
        self._preencher()


# ------------------------------------------------------------ janela principal
class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = carregar_config()
        self.escuro = (sistema_escuro() if self.cfg["tema"] == "auto"
                       else self.cfg["tema"] == "escuro")

        self.title(NOME_APP)
        escala = max(1.0, self.winfo_fpixels("1i") / 96)
        self.geometry(f"{int(780 * escala)}x{int(600 * escala)}")
        self.minsize(int(660 * escala), int(500 * escala))
        try:
            self.iconbitmap(str(recurso("organizador_icone.ico")))
        except Exception:
            pass  # sem ícone, o programa funciona igual

        self.pasta = tk.StringVar(value=self.cfg["pasta"])
        self.modo = tk.StringVar(value=self.cfg["modo"])
        self.historico: list = []        # (origem, destino, rótulo) da última organização
        self.pastas_criadas: list = []

        self._montar_tela()
        self._aplicar_tema()
        self.protocol("WM_DELETE_WINDOW", self._fechar)

    @property
    def cores(self) -> dict:
        return ESCURO if self.escuro else CLARO

    # ---------- interface ----------
    def _montar_tela(self) -> None:
        raiz = ttk.Frame(self, padding=(20, 16, 20, 12))
        raiz.pack(fill="both", expand=True)

        cab = ttk.Frame(raiz)
        cab.pack(fill="x")
        ttk.Label(cab, text=NOME_APP, style="Titulo.TLabel").pack(side="left")
        ttk.Label(cab, text=VERSAO, style="Muted.TLabel").pack(side="left", padx=(10, 0), pady=(6, 0))
        self.btn_tema = ttk.Button(cab, command=self.alternar_tema)
        self.btn_tema.pack(side="right")

        cartao = ttk.Frame(raiz, style="Card.TFrame", padding=14)
        cartao.pack(fill="x", pady=(14, 0))
        cartao.columnconfigure(1, weight=1)
        ttk.Label(cartao, text="Pasta", style="Card.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Entry(cartao, textvariable=self.pasta).grid(row=0, column=1, sticky="ew", padx=10)
        ttk.Button(cartao, text="Escolher...", command=self.escolher_pasta).grid(row=0, column=2)
        ttk.Label(cartao, text="Organizar", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=(10, 0))
        combo = ttk.Combobox(cartao, textvariable=self.modo, values=MODOS, state="readonly")
        combo.grid(row=1, column=1, sticky="ew", padx=10, pady=(10, 0))
        combo.bind("<<ComboboxSelected>>", lambda _e: (combo.selection_clear(), self._salvar()))
        ttk.Button(cartao, text="Regras...", command=self.abrir_regras).grid(row=1, column=2, pady=(10, 0))

        acoes = ttk.Frame(raiz)
        acoes.pack(fill="x", pady=(14, 0))
        self.b_simular = ttk.Button(acoes, text="Simular", command=self.simular)
        self.b_organizar = ttk.Button(acoes, text="Organizar", style="Acento.TButton", command=self.organizar)
        self.b_desfazer = ttk.Button(acoes, text="Desfazer", command=self.desfazer, state="disabled")
        self.b_simular.pack(side="left")
        self.b_organizar.pack(side="left", padx=8)
        self.b_desfazer.pack(side="left")
        ttk.Button(acoes, text="Limpar log", command=self.limpar_log).pack(side="right")

        self.barra = ttk.Progressbar(raiz, mode="determinate")
        self.barra.pack(fill="x", pady=(14, 0))

        area = ttk.Frame(raiz)
        area.pack(fill="both", expand=True, pady=(10, 0))
        self.log = tk.Text(area, wrap="word", state="disabled", height=10, relief="flat",
                           font=("Consolas", 10), padx=10, pady=8, highlightthickness=1)
        rolagem = ttk.Scrollbar(area, command=self.log.yview)
        self.log.configure(yscrollcommand=rolagem.set)
        self.log.pack(side="left", fill="both", expand=True)
        rolagem.pack(side="right", fill="y")

        self.status = ttk.Label(raiz, text="Pronto.", style="Muted.TLabel")
        self.status.pack(anchor="w", pady=(8, 0))

    def _aplicar_tema(self) -> None:
        c = self.cores
        s = ttk.Style(self)
        s.theme_use("clam")
        fonte = ("Segoe UI", 10)
        self.configure(bg=c["bg"])
        s.configure(".", background=c["bg"], foreground=c["fg"], font=fonte)
        s.configure("TFrame", background=c["bg"])
        s.configure("Card.TFrame", background=c["card"], bordercolor=c["borda"], relief="solid", borderwidth=1)
        s.configure("TLabel", background=c["bg"], foreground=c["fg"])
        s.configure("Card.TLabel", background=c["card"], foreground=c["fg"])
        s.configure("Muted.TLabel", background=c["bg"], foreground=c["muted"])
        s.configure("Titulo.TLabel", font=("Segoe UI Semibold", 16))
        s.configure("TButton", background=c["card"], foreground=c["fg"], bordercolor=c["borda"],
                    lightcolor=c["card"], darkcolor=c["card"], focuscolor=c["card"], padding=(14, 6))
        s.map("TButton", background=[("active", c["borda"]), ("disabled", c["bg"])],
              foreground=[("disabled", c["muted"])])
        s.configure("Acento.TButton", background=c["acento"], foreground=c["acento_fg"],
                    bordercolor=c["acento"], lightcolor=c["acento"], darkcolor=c["acento"],
                    focuscolor=c["acento"], font=("Segoe UI Semibold", 10))
        s.map("Acento.TButton", background=[("active", c["acento_hover"]), ("disabled", c["borda"])],
              foreground=[("disabled", c["muted"])])
        s.configure("TEntry", fieldbackground=c["entrada"], foreground=c["fg"], bordercolor=c["borda"],
                    lightcolor=c["borda"], darkcolor=c["borda"], insertcolor=c["fg"], padding=5)
        s.configure("TCombobox", fieldbackground=c["entrada"], background=c["entrada"], foreground=c["fg"],
                    arrowcolor=c["fg"], bordercolor=c["borda"], lightcolor=c["borda"],
                    darkcolor=c["borda"], padding=5)
        s.map("TCombobox", fieldbackground=[("readonly", c["entrada"])],
              foreground=[("readonly", c["fg"])], selectbackground=[("readonly", c["entrada"])],
              selectforeground=[("readonly", c["fg"])])
        self.option_add("*TCombobox*Listbox.background", c["entrada"])
        self.option_add("*TCombobox*Listbox.foreground", c["fg"])
        self.option_add("*TCombobox*Listbox.selectBackground", c["acento"])
        self.option_add("*TCombobox*Listbox.selectForeground", c["acento_fg"])
        s.configure("Horizontal.TProgressbar", troughcolor=c["borda"], background=c["acento"],
                    bordercolor=c["borda"], lightcolor=c["acento"], darkcolor=c["acento"], thickness=8)
        s.configure("Vertical.TScrollbar", background=c["card"], troughcolor=c["bg"],
                    bordercolor=c["bg"], arrowcolor=c["muted"], lightcolor=c["card"], darkcolor=c["card"])

        self.log.configure(bg=c["log_bg"], fg=c["log_fg"], insertbackground=c["fg"],
                           selectbackground=c["acento"], selectforeground=c["acento_fg"],
                           highlightbackground=c["borda"], highlightcolor=c["borda"])
        self.log.tag_configure("titulo", font=("Consolas", 10, "bold"), foreground=c["info"])
        self.log.tag_configure("ok", foreground=c["ok"])
        self.log.tag_configure("erro", foreground=c["erro"])
        self.log.tag_configure("muted", foreground=c["muted"])
        self.btn_tema.configure(text="Modo claro" if self.escuro else "Modo escuro")
        self._barra_titulo(self.escuro, self)

    def _barra_titulo(self, escuro: bool, janela: tk.Misc) -> None:
        """No Windows 10/11, deixa a barra de título escura junto com o tema."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            janela.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(janela.winfo_id())
            valor = ctypes.c_int(1 if escuro else 0)
            for atributo in (20, 19):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor))
        except Exception:
            pass

    def alternar_tema(self) -> None:
        self.escuro = not self.escuro
        self.cfg["tema"] = "escuro" if self.escuro else "claro"
        self._aplicar_tema()
        self._salvar()

    # ---------- utilidades de tela ----------
    def _salvar(self) -> None:
        self.cfg["pasta"] = self.pasta.get().strip()
        self.cfg["modo"] = self.modo.get()
        salvar_config(self.cfg)

    def _fechar(self) -> None:
        self._salvar()
        self.destroy()

    def escrever(self, texto: str = "", tag: str = "") -> None:
        self.log.configure(state="normal")
        self.log.insert("end", texto + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def limpar_log(self) -> None:
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def escolher_pasta(self) -> None:
        escolhida = filedialog.askdirectory(initialdir=self.pasta.get() or str(Path.home()))
        if escolhida:
            self.pasta.set(str(Path(escolhida)))

    def abrir_regras(self) -> None:
        DialogoRegras(self)

    def _ocupado(self, ocupado: bool) -> None:
        estado = "disabled" if ocupado else "normal"
        self.b_simular.configure(state=estado)
        self.b_organizar.configure(state=estado)
        self.b_desfazer.configure(state="disabled" if ocupado or not self.historico else "normal")
        self.update_idletasks()

    def _resumo(self, rotulos: list, verbo: str) -> None:
        contagem = Counter(rotulos)
        total = sum(contagem.values())
        self.escrever(f"{total} arquivo(s) {verbo}:", "titulo")
        for rotulo, n in sorted(contagem.items(), key=lambda x: (-x[1], x[0].lower())):
            self.escrever(f"   {rotulo}: {n}")
        self.escrever()
        self.status.configure(text=f"{total} arquivo(s) {verbo}.")

    # ---------- lógica ----------
    def _pasta_valida(self) -> Path | None:
        pasta = Path(self.pasta.get().strip().strip('"'))
        if not pasta.is_dir():
            messagebox.showerror("Pasta inválida", f"Não encontrei essa pasta:\n{pasta}")
            return None
        return pasta

    def _planejar(self, pasta: Path) -> list | None:
        modo = self.modo.get() if self.modo.get() in MODOS else MODOS[0]
        try:
            return planejar(pasta, modo, self.cfg["regras"])
        except OSError as e:
            messagebox.showerror("Não consegui ler a pasta", str(e))
            return None

    def simular(self) -> None:
        pasta = self._pasta_valida()
        if not pasta:
            return
        plano = self._planejar(pasta)
        if plano is None:
            return
        self._salvar()
        self.barra.configure(value=0)
        self.escrever(f"Simulação em {pasta}", "titulo")
        for origem, rel, _ in plano:
            self.escrever(f"{origem.name}  ->  {rel.as_posix()}/")
        self._resumo([r for _, _, r in plano], "seriam movidos")

    def organizar(self) -> None:
        pasta = self._pasta_valida()
        if not pasta:
            return
        plano = self._planejar(pasta)
        if plano is None:
            return
        if not plano:
            messagebox.showinfo("Nada a fazer", "Não há arquivos soltos nessa pasta.")
            return
        if not messagebox.askyesno(
            "Confirmar", f"Mover {len(plano)} arquivo(s) em:\n{pasta}\n\nContinuar?"
        ):
            return

        self._salvar()
        self.historico = []
        self.pastas_criadas = []
        erros = 0
        self.barra.configure(maximum=len(plano), value=0)
        self._ocupado(True)
        self.escrever(f"Organizando {pasta}", "titulo")
        for i, (origem, rel, rotulo) in enumerate(plano, 1):
            try:
                destino = mover(origem, pasta / rel, self.pastas_criadas)
                self.historico.append((origem, destino, rotulo))
                self.escrever(f"{origem.name}  ->  {rel.as_posix()}/")
            except Exception as e:  # arquivo em uso, sem permissão etc.
                erros += 1
                self.escrever(f"ERRO em {origem.name}: {e}", "erro")
            self.barra.configure(value=i)
            if i % 5 == 0 or i == len(plano):
                self.update_idletasks()
        self._ocupado(False)

        self._resumo([r for _, _, r in self.historico], "movidos")
        if erros:
            self.escrever(f"{erros} arquivo(s) com erro, veja acima.", "erro")
            self.status.configure(text=self.status.cget("text") + f" {erros} com erro.")

    def desfazer(self) -> None:
        if not self.historico:
            return
        if not messagebox.askyesno("Desfazer", "Devolver os arquivos aos lugares de origem?"):
            return
        self.barra.configure(maximum=len(self.historico), value=0)
        self._ocupado(True)
        self.escrever("Desfazendo", "titulo")
        devolvidos = 0
        for i, (origem, destino, _) in enumerate(reversed(self.historico), 1):
            try:
                if destino.exists():
                    shutil.move(str(destino), str(destino_livre(origem)))
                    devolvidos += 1
                    self.escrever(f"{destino.name}  <-  devolvido")
            except Exception as e:
                self.escrever(f"ERRO ao devolver {destino.name}: {e}", "erro")
            self.barra.configure(value=i)
            if i % 5 == 0 or i == len(self.historico):
                self.update_idletasks()

        for pasta in reversed(self.pastas_criadas):  # só as que criamos e ficaram vazias
            try:
                pasta.rmdir()
            except OSError:
                pass

        self.historico = []
        self.pastas_criadas = []
        self._ocupado(False)
        self.escrever(f"{devolvidos} arquivo(s) devolvidos.", "ok")
        self.escrever()
        self.status.configure(text=f"Desfeito: {devolvidos} arquivo(s).")


def main() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # texto nítido em telas de alta resolução
        except Exception:
            pass
    App().mainloop()


if __name__ == "__main__":
    main()