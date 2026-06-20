function bloquearDecimal(campo) {
    campo.value = campo.value.replace(/[^0-9.]/g, "");

    const partes = campo.value.split(".");

    if (partes.length > 2) {
        campo.value = partes[0] + "." + partes.slice(1).join("");
    }
}

function bloquearInteiro(campo) {
    campo.value = campo.value.replace(/[^0-9]/g, "");
}

function formatarTelefone(campo) {
    let valor = campo.value.replace(/\D/g, "").slice(0, 11);

    if (valor.length <= 2) {
        campo.value = valor;
        return;
    }

    if (valor.length <= 6) {
        campo.value = `(${valor.slice(0, 2)}) ${valor.slice(2)}`;
        return;
    }

    if (valor.length <= 10) {
        campo.value = `(${valor.slice(0, 2)}) ${valor.slice(2, 6)}-${valor.slice(6)}`;
        return;
    }

    campo.value = `(${valor.slice(0, 2)}) ${valor.slice(2, 7)}-${valor.slice(7)}`;
}

function validarEmailFormato(email) {
    const padrao = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
    return padrao.test(email);
}

function validarEmailCampo(campo) {
    if (campo.value.trim() === "") {
        campo.setCustomValidity("");
        return;
    }

    if (!validarEmailFormato(campo.value.trim())) {
        campo.setCustomValidity("Por favor, informe um e-mail válido.");
        campo.reportValidity();
    } else {
        campo.setCustomValidity("");
    }
}

function validarFormularioLeitor(form) {
    const telefone = form.telefone.value.trim();
    const email = form.email.value.trim();
    const padraoTelefone = /^\([0-9]{2}\)\s?[0-9]{4,5}-[0-9]{4}$/;

    if (telefone !== "" && !padraoTelefone.test(telefone)) {
        alert("Telefone inválido. Use o formato (44) 99999-9999 ou (44) 9999-9999.");
        form.telefone.focus();
        return false;
    }

    if (email !== "" && !validarEmailFormato(email)) {
        alert("E-mail inválido. Informe um e-mail real e no formato correto.");
        form.email.focus();
        return false;
    }

    return true;
}

function validarFormularioLivro(form) {
    const ano = form.ano.value.trim();
    const preco = form.preco.value.trim();
    const estoque = form.estoque.value.trim();
    const inteiro = /^[0-9]+$/;
    const decimal = /^[0-9]+(\.[0-9]{1,2})?$/;

    if (ano !== "" && !inteiro.test(ano)) {
        alert("Ano inválido. Informe apenas números inteiros.");
        form.ano.focus();
        return false;
    }

    if (preco === "" || !decimal.test(preco)) {
        alert("Preço inválido. Informe um valor numérico válido com até duas casas decimais.");
        form.preco.focus();
        return false;
    }

    if (Number(preco) < 0) {
        alert("Preço não pode ser negativo.");
        form.preco.focus();
        return false;
    }

    if (!inteiro.test(estoque)) {
        alert("Estoque inválido. Informe apenas números inteiros.");
        form.estoque.focus();
        return false;
    }

    if (Number(estoque) < 0) {
        alert("Estoque não pode ser negativo.");
        form.estoque.focus();
        return false;
    }

    return true;
}

async function copiarQr(url) {
    if (!navigator.clipboard || !window.ClipboardItem) {
        alert('Seu navegador não permite cópia direta de imagens. Você pode baixar o QR e colar manualmente.');
        return;
    }

    try {
        const resposta = await fetch(url);
        const blob = await resposta.blob();
        await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
        alert('QR Code copiado para a área de transferência.');
    } catch (erro) {
        console.error('Erro ao copiar QR:', erro);
        alert('Não foi possível copiar a imagem. Tente baixar o QR em vez disso.');
    }
}

function abrirQrModal(button) {
    const url = button.dataset.qr;
    const codigo = button.dataset.codigo || '';
    const titulo = button.dataset.titulo || 'Livro';

    const modalLabel = document.getElementById('qrModalLabel');
    const modalImage = document.getElementById('qrModalImage');
    const modalCode = document.getElementById('qrModalCode');
    const modalDownload = document.getElementById('qrModalDownload');
    const modalCopyButton = document.getElementById('qrModalCopyButton');
    const modalPlaceholder = document.getElementById('qrModalPlaceholder');
    const modalFooter = document.getElementById('qrModalFooter');

    modalLabel.textContent = `QR Code - ${titulo}`;
    modalImage.src = url;
    modalImage.alt = `QR Code do livro ${titulo}`;
    modalImage.classList.remove('d-none');
    modalPlaceholder.classList.add('d-none');
    modalCode.textContent = codigo ? `CÓDIGO: ${codigo}` : '';
    modalDownload.href = url;
    modalDownload.download = `qr_livro_${codigo || 'livro'}.png`;
    modalCopyButton.onclick = () => copiarQr(url);
    modalFooter.classList.remove('d-none');

    const modalElement = document.getElementById('qrModal');
    const modal = new bootstrap.Modal(modalElement);
    modal.show();
}

let deleteTargetUrl = null;

function abrirModalExclusao(url, mensagem) {
    deleteTargetUrl = url;
    const modalElement = document.getElementById('confirmDeleteModal');
    const deleteMessage = document.getElementById('confirmDeleteMessage');
    deleteMessage.textContent = mensagem || 'Tem certeza que deseja excluir este item?';

    const modal = new bootstrap.Modal(modalElement);
    modal.show();
    return false;
}

document.addEventListener('DOMContentLoaded', function () {
    const confirmDeleteButton = document.getElementById('confirmDeleteButton');
    if (confirmDeleteButton) {
        confirmDeleteButton.addEventListener('click', function () {
            if (deleteTargetUrl) {
                window.location.href = deleteTargetUrl;
            }
        });
    }
});