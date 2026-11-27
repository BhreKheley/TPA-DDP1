/*
 * MakSi: interaksi kecil di sisi browser.
 * Semua fitur tetap jalan tanpa JavaScript; skrip ini hanya merapikan pengalaman.
 */
document.addEventListener('DOMContentLoaded', function () {
    function rupiah(value) {
        var num = parseInt(value, 10);
        if (isNaN(num) || num < 0) return 'Rp 0';
        return 'Rp ' + num.toLocaleString('id-ID');
    }

    // Beranda: pratinjau nominal, tombol nominal cepat, validasi sebelum kirim
    var form = document.getElementById('recommend-form');
    var input = document.getElementById('budget-input');
    var preview = document.getElementById('budget-preview');
    var error = document.getElementById('budget-error');
    var submitBtn = document.getElementById('submit-search-btn');
    var presets = document.querySelectorAll('.preset');

    function markPreset(value) {
        presets.forEach(function (btn) {
            var on = btn.getAttribute('data-amount') === String(value);
            btn.classList.toggle('is-active', on);
            btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
    }

    function showError(on) {
        if (!error || !input) return;
        error.hidden = !on;
        input.setAttribute('aria-invalid', on ? 'true' : 'false');
    }

    if (input && preview) {
        input.addEventListener('input', function () {
            preview.textContent = rupiah(input.value.trim());
            markPreset(input.value.trim());
            showError(false);
        });
    }

    presets.forEach(function (btn) {
        btn.addEventListener('click', function () {
            var amount = btn.getAttribute('data-amount');
            var mode = btn.getAttribute('data-mode');
            if (!input || !amount) return;
            input.value = amount;
            if (preview) preview.textContent = rupiah(amount);
            markPreset(amount);
            showError(false);
            var radio = mode && document.getElementById('mode-' + mode);
            if (radio) radio.checked = true;
        });
    });

    if (form && input) {
        form.addEventListener('submit', function (event) {
            var value = parseInt(input.value, 10);
            if (isNaN(value) || value <= 0) {
                event.preventDefault();
                showError(true);
                input.focus();
                return;
            }
            if (submitBtn) {
                submitBtn.setAttribute('aria-busy', 'true');
                submitBtn.querySelector('span').textContent = 'Menghitung';
            }
        });
    }

    // Direktori kantin: cari dan saring kategori langsung di halaman
    var search = document.getElementById('menu-search-input');
    var pills = document.querySelectorAll('.cat-pill');
    var cards = document.querySelectorAll('.merchant-card');
    var empty = document.getElementById('catalog-empty-state');
    var reset = document.getElementById('reset-catalog-filter');
    var activeCategory = 'all';

    function applyFilter() {
        if (!cards.length) return;
        var query = search ? search.value.trim().toLowerCase() : '';
        var shown = 0;

        cards.forEach(function (card) {
            var cardText = card.getAttribute('data-merchant-text') || '';
            var cardHit = query === '' || cardText.indexOf(query) !== -1;
            var rows = card.querySelectorAll('.menu-row');
            var rowsShown = 0;

            rows.forEach(function (row) {
                var catOk = activeCategory === 'all' || row.getAttribute('data-item-category') === activeCategory;
                var textOk = cardHit || (row.getAttribute('data-item-name') || '').indexOf(query) !== -1;
                row.hidden = !(catOk && textOk);
                if (!row.hidden) rowsShown++;
            });

            card.hidden = rowsShown === 0;
            if (!card.hidden) shown++;
        });

        if (empty) empty.hidden = shown !== 0;
    }

    function setCategory(cat) {
        activeCategory = cat;
        pills.forEach(function (p) {
            var on = p.getAttribute('data-category') === cat;
            p.classList.toggle('is-active', on);
            p.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        applyFilter();
    }

    if (search) search.addEventListener('input', applyFilter);
    pills.forEach(function (p) {
        p.addEventListener('click', function () { setCategory(p.getAttribute('data-category') || 'all'); });
    });
    if (reset) {
        reset.addEventListener('click', function () {
            if (search) search.value = '';
            setCategory('all');
        });
    }
});
