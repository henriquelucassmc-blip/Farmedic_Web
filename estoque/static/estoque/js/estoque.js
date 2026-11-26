const searchInput = document.querySelector('#buscar-medicamento');

if (searchInput) {
	const cards = Array.from(document.querySelectorAll('[data-medicine-card]'));
	const feedback = document.querySelector('.search-feedback');

	const normalize = (value) => value
		.normalize('NFD')
		.replace(/[\u0300-\u036f]/g, '')
		.toLocaleLowerCase('pt-BR')
		.trim();

	searchInput.addEventListener('input', () => {
		const query = normalize(searchInput.value);
		let visibleCount = 0;

		for (const card of cards) {
			const matches = normalize(card.dataset.search || '').includes(query);
			card.hidden = !matches;
			if (matches) visibleCount += 1;
		}

		feedback.hidden = !query || visibleCount > 0;
		feedback.textContent = query
			? 'Nenhum medicamento corresponde à pesquisa.'
			: '';
	});
}
