/*
 * MakSi: interaksi kecil di sisi browser.
 * Semua fitur tetap jalan tanpa JavaScript; skrip ini hanya merapikan pengalaman.
 */
document.addEventListener('DOMContentLoaded', function () {
    // Tombol tema: terang atau gelap, disimpan di browser ini
    var toggle = document.getElementById('theme-toggle');
    var root = document.documentElement;
    var media = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

    function currentTheme() {
        var chosen = root.getAttribute('data-theme');
        if (chosen === 'light' || chosen === 'dark') return chosen;
        return media && media.matches ? 'dark' : 'light';
    }

    function syncToggle() {
        if (!toggle) return;
        var dark = currentTheme() === 'dark';
        toggle.setAttribute('aria-label', dark ? 'Ganti ke tema terang' : 'Ganti ke tema gelap');
        toggle.setAttribute('title', dark ? 'Tema terang' : 'Tema gelap');
        document.querySelectorAll('meta[name="theme-color"]').forEach(function (m) {
            m.setAttribute('content', dark ? '#141413' : '#FFF8E1');
        });
    }

    if (toggle) {
        toggle.hidden = false;
        syncToggle();
        toggle.addEventListener('click', function () {
            var next = currentTheme() === 'dark' ? 'light' : 'dark';
            root.setAttribute('data-theme', next);
            try { localStorage.setItem('maksi-theme', next); } catch (e) {}
            syncToggle();
        });
        if (media && media.addEventListener) media.addEventListener('change', syncToggle);
    }

    var MAX_BUDGET = 1000000;

    function digits(text) {
        return String(text || '').replace(/\D/g, '');
    }

    function grouped(numText) {
        if (!numText) return '';
        return parseInt(numText, 10).toLocaleString('id-ID');
    }

    // Sama dengan parse_budget di server: kosong, 0, dan di atas batas ditolak
    function budgetError(text) {
        var raw = String(text || '').trim();
        if (!raw) return 'Uang makan wajib diisi. Ketik angka, misalnya 15000.';
        if (/^-/.test(raw)) return 'Uang makan tidak bisa minus. Isi lebih dari 0, misalnya 15000.';
        var clean = raw.replace(/^rp\.?\s*/i, '').replace(/\s/g, '');
        if (!/^(\d+|\d{1,3}([.,]\d{3})+)$/.test(clean)) return 'Tulis angkanya saja, misalnya 15000 atau 15.000.';
        var value = parseInt(digits(clean), 10);
        if (value <= 0) return 'Isi lebih dari 0, misalnya 15000.';
        if (value > MAX_BUDGET) return 'Angkanya terlalu besar. Paling banyak Rp 1.000.000.';
        return '';
    }

    function setError(input, box, message) {
        if (!input || !box) return;
        var wrap = input.closest('.amount');
        box.hidden = !message;
        var text = box.querySelector('span');
        if (text) text.textContent = message;
        input.setAttribute('aria-invalid', message ? 'true' : 'false');
        if (wrap) wrap.classList.toggle('is-invalid', !!message);
    }

    // Kolom nominal: titik ribuan muncul sendiri saat mengetik
    function attachAmount(input) {
        if (!input) return;
        input.addEventListener('input', function () {
            var d = digits(input.value).replace(/^0+(?=\d)/, '').slice(0, 9);
            var next = grouped(d);
            if (input.value !== next && !/[^\d.\s]/.test(input.value.replace(/^rp\.?/i, ''))) {
                input.value = next;
            }
        });
    }

    var form = document.getElementById('recommend-form');
    var input = document.getElementById('budget-input');
    var error = document.getElementById('budget-error');
    var submitBtn = document.getElementById('submit-search-btn');
    var presets = document.querySelectorAll('.preset');

    attachAmount(input);
    attachAmount(document.getElementById('refine-budget'));

    function markPreset() {
        var value = input ? digits(input.value) : '';
        presets.forEach(function (btn) {
            var on = btn.getAttribute('data-amount') === value;
            btn.classList.toggle('is-active', on);
            btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
    }

    if (input) {
        input.addEventListener('input', function () {
            markPreset();
            if (error && !error.hidden) setError(input, error, '');
        });
    }

    presets.forEach(function (btn) {
        btn.addEventListener('click', function () {
            var amount = btn.getAttribute('data-amount');
            var mode = btn.getAttribute('data-mode');
            if (!input || !amount) return;
            input.value = grouped(amount);
            markPreset();
            setError(input, error, '');
            var radio = mode && document.getElementById('mode-' + mode);
            if (radio) radio.checked = true;
        });
    });

    if (form && input) {
        form.addEventListener('submit', function (event) {
            var message = budgetError(input.value);
            if (message) {
                event.preventDefault();
                setError(input, error, message);
                input.focus();
                return;
            }
            if (submitBtn) {
                submitBtn.setAttribute('aria-busy', 'true');
                var label = submitBtn.querySelector('span');
                if (label) label.textContent = 'Menghitung';
            }
        });
    }

    // Pedas dan tidak pedas tidak bisa dipilih bersamaan
    document.querySelectorAll('input[name="dietary"][value="spicy"], input[name="dietary"][value="non-spicy"]').forEach(function (box) {
        box.addEventListener('change', function () {
            if (!box.checked) return;
            var other = box.value === 'spicy' ? 'non-spicy' : 'spicy';
            var scope = box.closest('form') || document;
            var twin = scope.querySelector('input[name="dietary"][value="' + other + '"]');
            if (twin) twin.checked = false;
        });
    });

    // ===== Pemuatan: Pandu ngitung sebentar sebelum halaman hasil dibuka =====
    var LOADER_MS = 1200;
    var LOADER_MS_REDUCED = 600;
    var LINE_MS = 400;
    var loader = document.getElementById('maksi-loader');
    var loaderSub = document.getElementById('maksi-loader-sub');
    var loaderLine = document.getElementById('maksi-loader-line');
    var MODE_LABELS = { combo: 'makan dan minum', tumbler: 'bawa tumbler', flexible: 'jajan saja' };
    var busy = false;
    var delayTimer = null;
    var lineTimer = null;
    var progressTimer = null;

    function reducedMotion() {
        return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    }

    // Garis kuning di atas layar selama halaman berikutnya dimuat
    function startLoading() {
        document.documentElement.classList.add('is-loading');
        // Kalau pindah halaman dibatalkan atau koneksi putus, garisnya hilang sendiri
        clearTimeout(progressTimer);
        progressTimer = setTimeout(function () { document.documentElement.classList.remove('is-loading'); }, 10000);
    }

    function showLoader(params, delay) {
        if (!loader) return;
        var amount = digits(params.get('budget') || '');
        if (loaderSub) {
            loaderSub.textContent = (amount ? 'Rp ' + grouped(amount) + ' · ' : '') + (MODE_LABELS[params.get('mode')] || MODE_LABELS.combo);
        }
        var canteen = String(params.get('canteen') || '').trim() || 'semua kantin';
        var lines = ['Ngitung receh dulu...', 'Ngintip menu ' + canteen + '...', 'Nyari yang paling kenyang...'];
        var step = 0;
        if (loaderLine) loaderLine.textContent = lines[0];
        clearInterval(lineTimer);
        lineTimer = setInterval(function () {
            step = Math.min(step + 1, lines.length - 1);
            if (loaderLine) loaderLine.textContent = lines[step];
        }, LINE_MS);
        loader.style.setProperty('--loader-ms', delay + 'ms');
        loader.hidden = false;
    }

    function hideLoader() {
        clearTimeout(delayTimer);
        clearInterval(lineTimer);
        delayTimer = null;
        lineTimer = null;
        if (loader) loader.hidden = true;
    }

    // Tahan navigasi ke /recommend sebentar; hanya satu navigasi yang boleh antre
    function holdThen(params, go) {
        busy = true;
        var delay = reducedMotion() ? LOADER_MS_REDUCED : LOADER_MS;
        startLoading();
        showLoader(params, delay);
        delayTimer = setTimeout(go, delay);
    }

    document.addEventListener('submit', function (event) {
        if (event.defaultPrevented) return;
        var target = event.target;
        if (new URL(target.action, location.href).pathname !== '/recommend') {
            startLoading();
            return;
        }
        event.preventDefault();
        if (busy) return;
        holdThen(new FormData(target), function () { target.submit(); });  // submit() asli tidak memicu handler ini lagi
    });

    document.addEventListener('click', function (event) {
        var link = event.target.closest('a[href]');
        if (!link || event.defaultPrevented || event.button !== 0) return;
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target) return;
        var url = new URL(link.href, location.href);
        if (url.origin !== location.origin) return;
        if (url.pathname === location.pathname && url.search === location.search) return;
        if (url.pathname !== '/recommend') {
            startLoading();
            return;
        }
        event.preventDefault();
        if (busy) return;
        holdThen(url.searchParams, function () { location.assign(url.href); });
    });

    // Tombol kembali ke halaman ini dari cache: pulihkan tombol Cari, garis muat, dan loader
    window.addEventListener('pageshow', function () {
        busy = false;
        clearTimeout(progressTimer);
        document.documentElement.classList.remove('is-loading');
        hideLoader();
        if (submitBtn) {
            submitBtn.removeAttribute('aria-busy');
            var label = submitBtn.querySelector('span');
            if (label) label.textContent = 'Cari makan';
        }
    });

    // ===== Pandu di beranda ikut bereaksi pada angka yang diketik =====
    var KAGET_MIN = 50000;
    var hero = document.querySelector('.hero-pandu');
    var heroSprite = hero ? hero.querySelector('span.pandu-sprite') : null;
    var heroSay = hero ? hero.querySelector('.pandu-say') : null;
    var heroMood = 'lapar';
    var heroSayDefault = heroSay ? heroSay.textContent : '';

    function setHeroMood(mood, say) {
        if (!hero || !heroSprite || mood === heroMood) {
            if (heroSay && say !== null) heroSay.textContent = say;
            return;
        }
        var sheet = hero.getAttribute('data-sheet-' + mood);
        var frames = hero.getAttribute('data-frames-' + mood);
        if (!sheet || !frames) return;
        hero.classList.remove('pandu--' + heroMood);
        hero.classList.add('pandu--' + mood);
        heroSprite.style.backgroundImage = 'url(' + sheet + ')';
        hero.style.setProperty('--frames', frames);
        heroMood = mood;
        if (heroSay && say !== null) heroSay.textContent = say;
    }

    function reactHero() {
        if (!input) return;
        if (budgetError(input.value)) {
            setHeroMood('lapar', heroSayDefault);
            return;
        }
        var amount = parseInt(digits(input.value), 10);
        if (amount >= KAGET_MIN) setHeroMood('kaget', 'Wih, sultan! Semua kantin bisa nih.');
        else setHeroMood('semangat', 'Rp ' + grouped(String(amount)) + '? Siap, Pandu cariin!');
    }

    if (input && hero) {
        input.addEventListener('input', reactHero);
        presets.forEach(function (btn) { btn.addEventListener('click', reactHero); });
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
