"""Cliente gráfico Tkinter para consultas por turma ou professor."""
import json
import ssl
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
CERTIFICADO = BASE / "certificados" / "certificado-local.pem"
URL = "https://localhost:8443"
DIAS = ["Todos os dias", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]


def consultar(caminho, parametros=None):
    if not CERTIFICADO.exists():
        raise RuntimeError("Certificado não encontrado. Inicie servidor.py antes do cliente.")
    contexto = ssl.create_default_context(cafile=str(CERTIFICADO))
    endereco = URL + caminho
    if parametros:
        endereco += "?" + urlencode(parametros)
    try:
        with urlopen(endereco, context=contexto, timeout=5) as resposta:
            return json.load(resposta)
    except HTTPError as erro:
        try:
            detalhe = json.load(erro).get("erro", "Erro HTTP")
        except Exception:
            detalhe = f"Erro HTTP {erro.code}"
        raise RuntimeError(detalhe) from erro
    except (URLError, TimeoutError, ssl.SSLError) as erro:
        raise RuntimeError("Não foi possível conectar. Verifique se o servidor está aberto e o certificado é válido.") from erro


class Aplicacao(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Consulta de Horários Escolares")
        self.geometry("960x610")
        self.minsize(760, 480)
        self.configure(bg="#edf3f9")
        tema = ttk.Style(self)
        if "clam" in tema.theme_names():
            tema.theme_use("clam")
        tema.configure("TNotebook.Tab", padding=(16, 10), font=("Arial", 11))
        tema.configure("Treeview", font=("Arial", 10), rowheight=29)
        tema.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        topo = tk.Frame(self, bg="#18365b", pady=18)
        topo.pack(fill="x")
        tk.Label(topo, text="Sistema de Consulta de Horários Escolares", font=("Arial", 19, "bold"), fg="white", bg="#18365b").pack()
        tk.Label(topo, text="Projeto Integrador III-A • Turno vespertino", font=("Arial", 10), fg="#d7e6f5", bg="#18365b").pack(pady=(5, 0))
        self.status = tk.StringVar(value="Conectando ao servidor HTTPS...")
        self.abas = ttk.Notebook(self)
        self.abas.pack(fill="both", expand=True, padx=22, pady=(18, 10))
        self.paineis = {}
        for tipo, titulo in [("turma", "Consultar por turma"), ("professor", "Consultar por professor")]:
            self.criar_aba(tipo, titulo)
        tk.Label(self, textvariable=self.status, anchor="w", bg="#dce8f3", fg="#18365b", padx=14, pady=9).pack(fill="x", side="bottom")
        self.after(100, self.carregar)

    def criar_aba(self, tipo, titulo):
        aba = ttk.Frame(self.abas, padding=18)
        self.abas.add(aba, text=titulo)
        faixa = ttk.Frame(aba)
        faixa.pack(fill="x", pady=(0, 14))
        ttk.Label(faixa, text="Turma:" if tipo == "turma" else "Professor:").grid(row=0, column=0, sticky="w")
        selecao = ttk.Combobox(faixa, state="readonly", width=28)
        selecao.grid(row=1, column=0, padx=(0, 15), pady=(5, 0), sticky="ew")
        ttk.Label(faixa, text="Dia da semana:").grid(row=0, column=1, sticky="w")
        dia = ttk.Combobox(faixa, state="readonly", values=DIAS, width=20)
        dia.current(0)
        dia.grid(row=1, column=1, padx=(0, 15), pady=(5, 0), sticky="ew")
        ttk.Button(faixa, text="Consultar horários", command=lambda t=tipo: self.buscar(t)).grid(row=1, column=2, pady=(5, 0), sticky="ew")
        faixa.columnconfigure(0, weight=1)
        faixa.columnconfigure(1, weight=1)
        colunas = ("dia", "aula", "inicio", "fim", "turma", "disciplina", "professor")
        area = ttk.Frame(aba)
        area.pack(fill="both", expand=True)
        tabela = ttk.Treeview(area, columns=colunas, show="headings", height=12)
        titulos = {"aula": "Aula", "dia": "Dia", "inicio": "Início", "fim": "Fim", "turma": "Turma", "disciplina": "Disciplina", "professor": "Professor(a)"}
        tamanhos = {"aula": 45, "dia": 120, "inicio": 65, "fim": 65, "turma": 75, "disciplina": 135, "professor": 165}
        for coluna in colunas:
            tabela.heading(coluna, text=titulos[coluna])
            tabela.column(coluna, width=tamanhos[coluna], minwidth=65, stretch=True)
        barra = ttk.Scrollbar(area, orient="vertical", command=tabela.yview)
        tabela.configure(yscrollcommand=barra.set)
        tabela.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.paineis[tipo] = (selecao, dia, tabela)

    def carregar(self):
        try:
            info = consultar("/api/info")
            for tipo, caminho in [("turma", "/api/turmas"), ("professor", "/api/professores")]:
                itens = consultar(caminho)["itens"]
                caixa = self.paineis[tipo][0]
                caixa.configure(values=itens)
                if itens:
                    caixa.current(0)
            self.status.set(f"Conectado com segurança (HTTPS/TLS) • {info['escola']} • {info['aviso']}")
        except (RuntimeError, KeyError, ValueError, json.JSONDecodeError) as erro:
            self.status.set("Sem conexão com o servidor.")
            messagebox.showerror("Conexão", str(erro))

    def buscar(self, tipo):
        selecao, dia, tabela = self.paineis[tipo]
        nome = selecao.get()
        if not nome:
            messagebox.showwarning("Seleção", "Selecione uma turma ou professor.")
            return
        parametros = {"nome": nome}
        if dia.get() != "Todos os dias":
            parametros["dia"] = dia.get()
        try:
            resultado = consultar("/api/horarios/" + tipo, parametros)
            for item in tabela.get_children():
                tabela.delete(item)
            for aula in resultado["itens"]:
                tabela.insert("", "end", values=tuple(aula[c] for c in ("dia", "aula", "inicio", "fim", "turma", "disciplina", "professor")))
            self.status.set(f"{len(resultado['itens'])} aula(s) encontrada(s) • conexão HTTPS protegida")
        except (RuntimeError, KeyError, ValueError) as erro:
            messagebox.showerror("Erro na consulta", str(erro))

if __name__ == "__main__":
    Aplicacao().mainloop()
