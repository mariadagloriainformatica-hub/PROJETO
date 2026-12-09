/*ROOM WORKFLOW - JAVASCRIPT*/
document.addEventListener("DOMContentLoaded", function () {

    /*1. CONFIRMAÇÃO DE AÇÕES*/
    const elementosConfirmacao = document.querySelectorAll("[data-confirm]");

    elementosConfirmacao.forEach(function (elemento) {
        elemento.addEventListener("click", function (event) {
            const mensagem = elemento.dataset.confirm;

            if (mensagem && !confirm(mensagem)) {
                event.preventDefault();
            }
        });
    });


    /*2. CONFIRMAÇÃO DE ENVIO DE FORMULÁRIOS*/

    const formulariosConfirmacao = document.querySelectorAll(
        "form[data-confirm]"
    );

    formulariosConfirmacao.forEach(function (formulario) {
        formulario.addEventListener("submit", function (event) {
            const mensagem = formulario.dataset.confirm;

            if (mensagem && !confirm(mensagem)) {
                event.preventDefault();
            }
        });
    });


    /*3. OCULTAR MENSAGENS AUTOMATICAMENTE*/

    const mensagens = document.querySelectorAll(".mensagem");

    mensagens.forEach(function (mensagem) {
        setTimeout(function () {
            mensagem.style.transition = "opacity 0.5s ease";
            mensagem.style.opacity = "0";

            setTimeout(function () {
                mensagem.style.display = "none";
            }, 500);

        }, 5000);
    });


    /*4. EVITAR ENVIO DUPLICADO*/

    const formularios = document.querySelectorAll("form");

    formularios.forEach(function (formulario) {
        formulario.addEventListener("submit", function () {

            const botao = formulario.querySelector(
                'button[type="submit"], input[type="submit"]'
            );

            if (!botao) {
                return;
            }

            if (formulario.dataset.enviado === "true") {
                return;
            }

            formulario.dataset.enviado = "true";
            botao.disabled = true;

            if (botao.tagName === "BUTTON") {
                botao.dataset.textoOriginal = botao.textContent;
                botao.textContent = "Enviando...";
            } else {
                botao.dataset.textoOriginal = botao.value;
                botao.value = "Enviando...";
            }
        });
    });


    /*5. MOSTRAR E OCULTAR SENHA*/

    const botoesSenha = document.querySelectorAll("[data-toggle-password]");

    botoesSenha.forEach(function (botao) {
        botao.addEventListener("click", function () {

            const campoId = botao.dataset.togglePassword;
            const campo = document.getElementById(campoId);

            if (!campo) {
                return;
            }

            if (campo.type === "password") {
                campo.type = "text";
                botao.textContent = "Ocultar";
            } else {
                campo.type = "password";
                botao.textContent = "Mostrar";
            }
        });
    });


    /*6. MARCAR NOTIFICAÇÕES COMO LIDAS*/

    const notificacoes = document.querySelectorAll(
        ".card-notificacao.nao-lida"
    );

    notificacoes.forEach(function (notificacao) {

        notificacao.addEventListener("click", function (event) {

            // Não altera a notificação ao clicar em links ou botões.
            if (event.target.closest("a, button")) {
                return;
            }

            notificacao.classList.add("visualizada");
        });
    });

    /*7. FILTROS DE TABELAS*/
const pesquisaUsuarios = document.querySelector("[data-user-search]");
const filtroStatus = document.getElementById("filtroStatus");
const filtroPerfil = document.getElementById("filtroPerfil");
const tabelaUsuarios = document.getElementById("tabelaUsuarios");

if (pesquisaUsuarios && filtroStatus && filtroPerfil && tabelaUsuarios) {

    function normalizar(texto) {
        return texto
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");
    }

    function filtrarUsuarios() {

        const pesquisa = normalizar(pesquisaUsuarios.value);
        const statusSelecionado = filtroStatus.value;
        const perfilSelecionado = filtroPerfil.value;

        const linhas = tabelaUsuarios.querySelectorAll("tbody tr");

        linhas.forEach(function (linha) {

            const colunas = linha.querySelectorAll("td");

            if (colunas.length < 6) return;

            const nome = normalizar(colunas[0].textContent);
            const status = normalizar(colunas[1].textContent);
            const matricula = normalizar(colunas[2].textContent);
            const perfil = normalizar(colunas[3].textContent);
            const email = normalizar(colunas[4].textContent);

            const correspondePesquisa =
                nome.includes(pesquisa) ||
                matricula.includes(pesquisa) ||
                email.includes(pesquisa);

            const correspondeStatus =
                !statusSelecionado ||
                status.includes(statusSelecionado);

            const correspondePerfil =
                !perfilSelecionado ||
                perfil.includes(perfilSelecionado);

            linha.style.display =
                correspondePesquisa &&
                correspondeStatus &&
                correspondePerfil ? "" : "none";
        });
    }

    pesquisaUsuarios.addEventListener("input", filtrarUsuarios);
    filtroStatus.addEventListener("change", filtrarUsuarios);
    filtroPerfil.addEventListener("change", filtrarUsuarios);
}

    /*8. LIMPAR CAMPOS DE PESQUISA*/
    const botoesLimpar = document.querySelectorAll("[data-clear-search]");

    botoesLimpar.forEach(function (botao) {

        botao.addEventListener("click", function () {

            const campoId = botao.dataset.clearSearch;
            const campo = document.getElementById(campoId);

            if (campo) {
                campo.value = "";
                campo.dispatchEvent(new Event("input"));
            }
        });
    });


    /*9. VALIDAÇÃO DE CAMPOS OBRIGATÓRIOS*/

    const camposObrigatorios = document.querySelectorAll(
        "input[required], select[required], textarea[required]"
    );

    camposObrigatorios.forEach(function (campo) {

        campo.addEventListener("invalid", function () {
            campo.classList.add("campo-invalido");
        });

        campo.addEventListener("input", function () {
            if (campo.checkValidity()) {
                campo.classList.remove("campo-invalido");
            }
        });
    });

});
