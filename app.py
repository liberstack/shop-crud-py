import csv
import io
import secrets
import webbrowser
from datetime import date
from threading import Timer

from flask import Flask, Response, request, session

import database

SENHA = "admin"  # senha de demonstração

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
database.iniciar()


@app.before_request
def exigir_login():
    if request.path.startswith(("/pedidos", "/exportar")) and not session.get("logado"):
        return {"erro": "Faça login novamente."}, 401


@app.get("/")
def inicio():
    return app.send_static_file("index.html")


@app.post("/login")
def login():
    dados = request.get_json(silent=True) or {}
    session["logado"] = dados.get("token") == SENHA
    return {"ok": session["logado"]}


@app.post("/logout")
def logout():
    session.clear()
    return {"ok": True}


@app.get("/pedidos")
def listar():
    return database.listar()


@app.post("/pedidos")
def criar():
    return _salvar(None)


@app.put("/pedidos/<int:pedido_id>")
def atualizar(pedido_id):
    return _salvar(pedido_id)


@app.delete("/pedidos/<int:pedido_id>")
def excluir(pedido_id):
    database.excluir(pedido_id)
    return {"ok": True}


def _salvar(pedido_id):
    try:
        dados = request.get_json()
        cliente = str(dados.get("cliente", "")).strip()
        itens = [
            (
                str(i.get("produto", "")).strip(),
                int(i.get("quantidade") or 0),
                round(float(i.get("preco") or 0) * 100),
            )
            for i in dados.get("itens", [])
        ]
        if not cliente or not itens or any(not p or q < 1 or v < 0 for p, q, v in itens):
            return {"erro": "Informe o cliente e, em cada item, produto, quantidade e preço."}, 400
        database.salvar(pedido_id, cliente, itens)
    except (AttributeError, TypeError, ValueError, OverflowError):
        return {"erro": "Não foi possível salvar. Confira os dados."}, 400
    return {"ok": True}


def _reais(centavos):
    return f"{centavos / 100:.2f}".replace(".", ",")


def _texto(valor):
    """Impede que o Excel interprete o texto digitado como fórmula."""
    return "'" + valor if valor.startswith(("=", "+", "-", "@")) else valor


@app.get("/exportar")
def exportar():
    arquivo = io.StringIO()
    saida = csv.writer(arquivo, delimiter=";")
    saida.writerow(["Pedido", "Cliente", "Produto", "Quantidade",
                    "Preço unitário", "Subtotal", "Total do pedido"])
    for p in reversed(database.listar()):
        for i in p["itens"]:
            saida.writerow([
                p["id"], _texto(p["cliente"]), _texto(i["produto"]), i["quantidade"],
                _reais(i["preco_centavos"]),
                _reais(i["quantidade"] * i["preco_centavos"]),
                _reais(p["total_centavos"]),
            ])
    nome = f"relatorio_pedidos_{date.today():%Y-%m-%d}.csv"
    return Response(
        arquivo.getvalue().encode("utf-8-sig"),  # acentos certos no Excel
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nome}"},
    )


if __name__ == "__main__":
    Timer(1, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    app.run(port=5000)
