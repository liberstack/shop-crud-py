// Chamadas ao servidor Flask
async function chamar(rota, metodo = "GET", dados) {
  const resposta = await fetch(rota, {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: dados && JSON.stringify(dados),
  });
  if (resposta.status === 401) location.reload();
  return resposta.json();
}

const api = {
  entrar: async (token) => (await chamar("/login", "POST", { token })).ok,
  sair: () => chamar("/logout", "POST"),
  listar: () => chamar("/pedidos"),
  salvar: (p) => chamar(p.id ? `/pedidos/${p.id}` : "/pedidos", p.id ? "PUT" : "POST", p),
  excluir: (id) => chamar(`/pedidos/${id}`, "DELETE"),
};

const $ = (seletor) => document.querySelector(seletor);
const form = $("#form");
const itens = $("#itens");
const aviso = $("#aviso");
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const reais = (centavos) => moeda.format(centavos / 100);

function avisar(texto, erro = false) {
  aviso.textContent = texto;
  aviso.classList.toggle("erro", erro);
}

function botao(texto, acao) {
  const el = document.createElement("button");
  el.type = "button";
  el.textContent = texto;
  el.addEventListener("click", acao);
  return el;
}

function somar() {
  let centavos = 0;
  for (const linha of itens.children) {
    centavos += Number(linha.querySelector(".qtd").value) *
      Math.round(Number(linha.querySelector(".preco").value) * 100);
  }
  $("#total").textContent = reais(centavos);
}

function adicionarItem(item) {
  const linha = $("#modelo-item").content.firstElementChild.cloneNode(true);
  if (item) {
    linha.querySelector(".nome").value = item.produto;
    linha.querySelector(".qtd").value = item.quantidade;
    linha.querySelector(".preco").value = (item.preco_centavos / 100).toFixed(2);
  }
  linha.querySelector(".remover").addEventListener("click", () => {
    linha.remove();
    if (!itens.children.length) adicionarItem();
    somar();
  });
  itens.append(linha);
  somar();
  return linha;
}

// Preenche o formulário com um pedido, ou o deixa em branco
function preencher(pedido) {
  form.elements.id.value = pedido?.id ?? "";
  form.elements.cliente.value = pedido?.cliente ?? "";
  $("#titulo").textContent = pedido ? `Editando pedido nº ${pedido.id}` : "Novo pedido";
  itens.replaceChildren();
  if (pedido) pedido.itens.forEach(adicionarItem);
  else adicionarItem();
}

async function carregar() {
  const pedidos = await api.listar();
  $("#vazio").hidden = pedidos.length > 0;
  $("#lista").replaceChildren(...pedidos.map((p) => {
    const tr = document.createElement("tr");
    tr.insertCell().textContent = p.id;
    tr.insertCell().textContent = p.cliente;
    const produtos = tr.insertCell();
    for (const i of p.itens) {
      const div = document.createElement("div");
      div.textContent = `${i.quantidade} × ${i.produto} (${reais(i.preco_centavos)})`;
      produtos.append(div);
    }
    const total = tr.insertCell();
    total.className = "valor";
    total.textContent = reais(p.total_centavos);
    const acoes = tr.insertCell();
    acoes.className = "valor";
    acoes.append(
      botao("Editar", () => {
        preencher(p);
        avisar("");
        form.scrollIntoView();
        form.elements.cliente.focus();
      }),
      botao("Excluir", async () => {
        if (!confirm(`Excluir o pedido nº ${p.id} de "${p.cliente}"?`)) return;
        await api.excluir(p.id);
        if (form.elements.id.value === String(p.id)) preencher();
        avisar("Pedido excluído.");
        carregar();
      }),
    );
    return tr;
  }));
}

$("#adicionar").addEventListener("click", () => adicionarItem().querySelector(".nome").focus());
itens.addEventListener("input", somar);

form.addEventListener("reset", (evento) => {
  evento.preventDefault();
  preencher();
  avisar("");
});

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const salvar = form.querySelector(".acoes .primario");
  salvar.disabled = true; // evita pedido duplicado por clique duplo
  const resposta = await api.salvar({
    id: Number(form.elements.id.value) || null,
    cliente: form.elements.cliente.value,
    itens: [...itens.children].map((linha) => ({
      produto: linha.querySelector(".nome").value,
      quantidade: linha.querySelector(".qtd").value,
      preco: linha.querySelector(".preco").value,
    })),
  });
  salvar.disabled = false;
  if (resposta.erro) return avisar(resposta.erro, true);
  preencher();
  avisar("Pedido salvo.");
  carregar();
});

$("#exportar").addEventListener("click", () => {
  if (!$("#lista").children.length) return avisar("Não há pedidos para exportar.", true);
  location.href = "/exportar";
});

preencher();
const login = $("#login");

login.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (!(await api.entrar(login.elements.token.value))) {
    $("#erro-login").textContent = "Senha incorreta.";
    login.elements.token.select();
    return;
  }
  login.reset();
  $("#erro-login").textContent = "";
  login.hidden = true;
  $("#app").hidden = false;
  carregar();
});

$("#sair").addEventListener("click", () => {
  api.sair();
  preencher();
  avisar("");
  $("#lista").replaceChildren();
  $("#app").hidden = true;
  login.hidden = false;
  login.elements.token.focus();
});
