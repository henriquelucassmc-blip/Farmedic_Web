const searchInput = document.querySelector('#buscar-medicamento');
const inventoryList = document.querySelector('.inventory-list');
const inventoryCards = inventoryList
	? Array.from(inventoryList.querySelectorAll('[data-medicine-card]'))
	: [];

const layoutInventoryCards = () => {
	if (!inventoryList || inventoryCards.length === 0) return;

	const gap = 12;
	const minCardWidth = 220;
	const listWidth = inventoryList.clientWidth;
	const columnCount = Math.max(1, Math.floor((listWidth + gap) / (minCardWidth + gap)));
	const cardWidth = (listWidth - gap * (columnCount - 1)) / columnCount;
	const columnHeights = Array(columnCount).fill(0);
	inventoryList.classList.add('is-masonry');

	for (const card of inventoryCards) {
		card.style.width = `${cardWidth}px`;
		card.style.left = '0';
		card.style.top = '0';
	}

	for (const card of inventoryCards) {
		if (card.hidden) continue;

		const columnIndex = columnHeights.indexOf(Math.min(...columnHeights));
		card.style.left = `${columnIndex * (cardWidth + gap)}px`;
		card.style.top = `${columnHeights[columnIndex]}px`;
		columnHeights[columnIndex] += card.offsetHeight + gap;
	}

	inventoryList.style.height = `${Math.max(0, ...columnHeights) - (columnHeights.some(Boolean) ? gap : 0)}px`;
};

if (inventoryList) {
	let listWidth = inventoryList.clientWidth;
	const listResizeObserver = new ResizeObserver(() => {
		if (inventoryList.clientWidth === listWidth) return;
		listWidth = inventoryList.clientWidth;
		layoutInventoryCards();
	});

	listResizeObserver.observe(inventoryList);
	layoutInventoryCards();
}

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
		layoutInventoryCards();

		feedback.hidden = !query || visibleCount > 0;
		feedback.textContent = query
			? 'Nenhum medicamento corresponde à pesquisa.'
			: '';
	});
}
