const dataAtualLocal = () => {
	const partes = new Intl.DateTimeFormat('en-CA', {
		timeZone: 'America/Maceio',
		year: 'numeric',
		month: '2-digit',
		day: '2-digit',
	}).formatToParts(new Date());
	const parte = (tipo) => partes.find((item) => item.type === tipo)?.value;
	return `${parte('year')}-${parte('month')}-${parte('day')}`;
};

const mensagemDeValidade = (campo) => {
	if (campo.validity.valueMissing) return 'Este campo é obrigatório.';
	if (campo.validity.badInput) return 'Informe um valor válido.';
	if (campo.validity.typeMismatch) return 'Informe um valor no formato solicitado.';
	if (campo.validity.rangeUnderflow) return `O valor mínimo permitido é ${campo.min}.`;
	if (campo.validity.rangeOverflow) return `O valor máximo permitido é ${campo.max}.`;
	if (campo.validity.stepMismatch) return 'Informe um número inteiro válido.';
	return campo.validationMessage || 'Revise o valor informado.';
};

const textoDoCampo = (campo) => campo.labels?.[0]?.textContent.trim() || 'Campo';

const obterErro = (campo) => {
	const id = `${campo.id}-erro`;
	let erro = document.getElementById(id);
	if (!erro) {
		erro = document.createElement('p');
		erro.className = 'field-error';
		erro.id = id;
		campo.insertAdjacentElement('afterend', erro);
	}
	return erro;
};

const validarCampo = (campo, formulario) => {
	campo.setCustomValidity('');
	const campos = formulario.elements;
	if (campo.name === 'data_fabricacao' && campo.value > dataAtualLocal()) {
		campo.setCustomValidity('A data de fabricação não pode estar no futuro.');
	}
	if (campo.name === 'data_validade') {
		const fabricacao = campos.namedItem('data_fabricacao');
		if (fabricacao?.value && campo.value && campo.value < fabricacao.value) {
			campo.setCustomValidity('A validade não pode ser anterior à fabricação.');
		}
	}
	if (campo.name === 'quantidade' && campo.value) {
		const quantidade = Number(campo.value);
		if (!Number.isInteger(quantidade) || quantidade < 1) {
			campo.setCustomValidity('A quantidade deve ser um número inteiro maior ou igual a 1.');
		}
		const tipo = campos.namedItem('tipo');
		const lote = campos.namedItem('lote');
		const opcao = lote?.selectedOptions?.[0];
		if (tipo?.value === 'saida' && opcao?.dataset.saldo && quantidade > Number(opcao.dataset.saldo)) {
			campo.setCustomValidity(`A saída não pode exceder o saldo atual de ${opcao.dataset.saldo}.`);
		}
	}

	const valido = campo.checkValidity();
	campo.setAttribute('aria-invalid', String(!valido));
	let descricoes = (campo.getAttribute('aria-describedby') || '')
		.split(/\s+/)
		.filter((id) => id && id !== `${campo.id}-erro`);
	if (valido) {
		document.getElementById(`${campo.id}-erro`)?.remove();
	} else {
		const erro = obterErro(campo);
		erro.textContent = `Erro: ${mensagemDeValidade(campo)}`;
		descricoes.push(erro.id);
	}
	if (descricoes.length) campo.setAttribute('aria-describedby', descricoes.join(' '));
	else campo.removeAttribute('aria-describedby');
	return valido;
};

const atualizarResumo = (formulario, invalidos) => {
	let resumo = formulario.querySelector('.form-error-summary');
	if (!invalidos.length) {
		resumo?.remove();
		return;
	}
	if (!resumo) {
		resumo = document.createElement('div');
		resumo.className = 'form-error-summary';
		resumo.setAttribute('role', 'alert');
		resumo.tabIndex = -1;
		formulario.prepend(resumo);
	}
	resumo.replaceChildren();
	const titulo = document.createElement('h2');
	titulo.textContent = 'Erro: revise os campos do formulário';
	resumo.append(titulo);
	const lista = document.createElement('ul');
	for (const campo of invalidos) {
		const item = document.createElement('li');
		const link = document.createElement('a');
		link.href = `#${campo.id}`;
		link.textContent = `${textoDoCampo(campo)}: ${mensagemDeValidade(campo)}`;
			item.append(link);
			lista.append(item);
	}
	resumo.append(lista);
};

for (const formulario of document.querySelectorAll('form')) {
	const campos = Array.from(formulario.querySelectorAll('input:not([type="hidden"]), select, textarea'));
	if (campos.length) formulario.noValidate = true;
	for (const campo of campos) {
		campo.addEventListener('blur', () => {
			validarCampo(campo, formulario);
			if (campo.name === 'data_fabricacao' || campo.name === 'data_validade') {
				const validade = formulario.elements.namedItem('data_validade');
				if (validade && validade !== campo) validarCampo(validade, formulario);
			}
		});
		campo.addEventListener('change', () => {
			validarCampo(campo, formulario);
			if (campo.name === 'tipo' || campo.name === 'lote') {
				const quantidade = formulario.elements.namedItem('quantidade');
				if (quantidade) validarCampo(quantidade, formulario);
			}
		});
	}
	formulario.addEventListener('submit', (evento) => {
		const invalidos = campos.filter((campo) => !validarCampo(campo, formulario));
		atualizarResumo(formulario, invalidos);
		if (invalidos.length) {
			evento.preventDefault();
			invalidos[0].focus();
		}
	});
}

const acionadoresDeDialogo = new WeakMap();
document.addEventListener('click', (evento) => {
	const abrir = evento.target.closest('[data-dialog-open]');
	if (abrir) {
		const dialogo = document.getElementById(abrir.dataset.dialogOpen);
		if (dialogo) {
			acionadoresDeDialogo.set(dialogo, abrir);
			dialogo.showModal();
			dialogo.querySelector('[data-dialog-safe]')?.focus();
		}
	}
	const fechar = evento.target.closest('[data-dialog-close]');
	if (fechar) fechar.closest('dialog')?.close();
});

document.addEventListener('keydown', (evento) => {
	if (evento.key === 'Escape') {
		const dialogoAberto = document.querySelector('dialog[open]');
		if (dialogoAberto) {
			evento.preventDefault();
			dialogoAberto.close();
		}
	}
});

document.addEventListener('close', (evento) => {
	if (evento.target instanceof HTMLDialogElement) {
		acionadoresDeDialogo.get(evento.target)?.focus();
		acionadoresDeDialogo.delete(evento.target);
	}
}, true);
