import sqlite3
from contextlib import closing
from pathlib import Path

BANCO = Path(__file__).resolve().parent / "crud.db"


def _conectar():
    con = sqlite3.connect(BANCO)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return closing(con)


def iniciar():
    with _conectar() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS itens (
                id INTEGER PRIMARY KEY,
                pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
                produto TEXT NOT NULL,
                quantidade INTEGER NOT NULL,
                preco_centavos INTEGER NOT NULL
            );
        """)


def listar():
    with _conectar() as con:
        pedidos = {
            p["id"]: {**p, "itens": [], "total_centavos": 0}
            for p in con.execute("SELECT id, cliente FROM pedidos ORDER BY id DESC")
        }
        for item in con.execute("SELECT * FROM itens ORDER BY id"):
            pedido = pedidos[item["pedido_id"]]
            pedido["itens"].append(dict(item))
            pedido["total_centavos"] += item["quantidade"] * item["preco_centavos"]
    return list(pedidos.values())


def salvar(pedido_id, cliente, itens):
    """itens: lista de tuplas (produto, quantidade, preco_centavos)."""
    with _conectar() as con, con:  # tudo ou nada
        if pedido_id:
            cursor = con.execute("UPDATE pedidos SET cliente = ? WHERE id = ?", (cliente, pedido_id))
            if not cursor.rowcount:
                raise ValueError("Este pedido não existe mais.")
            con.execute("DELETE FROM itens WHERE pedido_id = ?", (pedido_id,))
        else:
            pedido_id = con.execute("INSERT INTO pedidos (cliente) VALUES (?)", (cliente,)).lastrowid
        con.executemany(
            "INSERT INTO itens (pedido_id, produto, quantidade, preco_centavos) VALUES (?, ?, ?, ?)",
            [(pedido_id, *item) for item in itens],
        )


def excluir(pedido_id):
    with _conectar() as con, con:
        con.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
