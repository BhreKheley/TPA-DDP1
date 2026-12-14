/*
 * MakSi: interaksi kecil di sisi browser.
 * Semua fitur tetap jalan tanpa JavaScript; skrip ini hanya merapikan pengalaman.
 */
document.addEventListener('DOMContentLoaded', function () {
    // Menu HP: tombol garis tiga membuka daftar halaman
    var navBtn = document.getElementById('nav-toggle');
    var navMenu = document.getElementById('nav-menu');
    if (navBtn && navMenu) {
        document.documentElement.classList.add('nav-js');
        navBtn.hidden = false;
        var setNav = function (open) {
            navMenu.classList.toggle('is-open', open);
            navBtn.setAttribute('aria-expanded', String(open));
            navBtn.setAttribute('aria-label', open ? 'Tutup menu' : 'Buka menu');
        };
        navBtn.addEventListener('click', function () { setNav(!navMenu.classList.contains('is-open')); });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && navMenu.classList.contains('is-open')) { setNav(false); navBtn.focus(); }
        });
    }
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
        var lines = ['Ngitung receh dulu…', 'Ngintip menu ' + canteen + '…', 'Nyari yang paling kenyang…'];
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
            stopRibu();
            setHeroMood('lapar', heroSayDefault);
            return;
        }
        var amount = parseInt(digits(input.value), 10);
        clearTimeout(ribuTimer);
        if (amount === 5000) ribuTimer = setTimeout(playRibu, 450);  // tunggu: mengetik 50000 juga lewat 5000
        else stopRibu();
        if (ribu && !ribu.paused) return;
        if (amount >= KAGET_MIN) setHeroMood('kaget', 'Wih, sultan. Semua kantin bisa nih.');
        else setHeroMood('semangat', 'Rp ' + grouped(String(amount)) + '? Siap, Pandu cariin.');
    }

    // ===== Easter egg: Rp 5.000 memutar lagu "5 ribu", sekali per kunjungan halaman =====
    // Suara di atas 3 detik wajib bisa dihentikan (WCAG 1.4.2): tombol, Esc, atau ubah nominalnya.
    // Selama lagu diputar, Panggung Pandu menutupi layar: Pandu joget lalu nyanyi, koin Rp 500 berjatuhan.
    var ribu = null, ribuTimer = 0, ribuStage = null, ribuPlayed = false;
    var RIBU_DONE = 'Bercanda kok. Rp 5.000 tetap Pandu cariin menu yang terbeli. Tekan Cari makan.';
    var stageTpl = document.getElementById('panggung-pandu');

    function clock(s) { s = Math.floor(s || 0); return Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); }
    function endRibu(clarify) {
        if (ribuStage) { ribuStage.remove(); ribuStage = null; input.focus(); }
        document.removeEventListener('keydown', escRibu);
        if (clarify) setHeroMood('semangat', RIBU_DONE);
    }
    function escRibu(e) {
        if (e.key === 'Escape') stopRibu();
        else if (e.key === 'Tab' && ribuStage) { e.preventDefault(); ribuStage.querySelector('.panggung-stop').focus(); }
    }
    function openStage() {
        if (!stageTpl) return;
        ribuStage = stageTpl.content.firstElementChild.cloneNode(true);
        var fill = ribuStage.querySelector('.panggung-fill');
        var time = ribuStage.querySelector('.panggung-time');
        var fig = ribuStage.querySelector('.pandu');
        var sprite = fig.querySelector('.pandu-sprite');
        var sang = false;
        ribuStage.querySelector('.panggung-stop').addEventListener('click', stopRibu);
        ribu.ontimeupdate = function () {
            var d = ribu.duration || 16;
            fill.style.transform = 'scaleX(' + Math.min(1, ribu.currentTime / d) + ')';
            time.textContent = clock(ribu.currentTime) + ' / ' + clock(d);
            if (!sang && ribu.currentTime > d / 2) {  // paruh kedua: Pandu ganti nyanyi
                sang = true;
                fig.classList.replace('pandu--joget', 'pandu--nyanyi');
                sprite.style.backgroundImage = 'url(' + stageTpl.getAttribute('data-sheet-nyanyi') + ')';
                fig.style.setProperty('--frames', stageTpl.getAttribute('data-frames-nyanyi'));
                sprite.setAttribute('aria-label', 'Pandu nyanyi');
            }
        };
        document.body.appendChild(ribuStage);
        ribuStage.querySelector('.panggung-stop').focus();
    }
    function stopRibu() {
        clearTimeout(ribuTimer);
        if (ribu && !ribu.paused) { ribu.pause(); endRibu(true); }
    }
    function playRibu() {
        var src = input.getAttribute('data-sound-5000');
        if (ribuPlayed || !src) return;
        ribu = ribu || new Audio(src);
        ribu.currentTime = 0;
        ribu.play().then(function () {
            ribuPlayed = true;
            setHeroMood('kaget', 'Lima ribu? Dengerin dulu yang ini.');
            openStage();
            document.addEventListener('keydown', escRibu);
            ribu.onended = function () { endRibu(true); };
        }).catch(function () { /* browser menolak memutar suara: lewati saja */ });
    }

    if (input && hero) {
        input.addEventListener('input', reactHero);
        presets.forEach(function (btn) { btn.addEventListener('click', reactHero); });
    }

    // ===== Pemandu Pandu: tur kunjungan pertama, Tanya Pandu, dan petunjuk hasil pertama =====
    // Seluruh blok ini hanya tambahan: tanpa JavaScript halaman tetap utuh.
    (function () {
        var TOUR_KEY = 'maksi-tour';
        var HINT_KEY = 'maksi-hint-result';
        var path = location.pathname;
        var STEPS = [
            { n: '1', mood: 'melambai', title: 'Ketik uang makanmu', line: 'Boleh 15000, 15.000, atau Rp 15.000.' },
            { n: '2', mood: 'lapar', title: 'Pilih cara makan', line: 'Makan dan minum, bawa tumbler, atau jajan saja.' },
            { n: '3', mood: 'lapar', title: 'Atur kantin kalau perlu', line: 'Pilih kantin terdekat, pedas, atau tidak pedas.' },
            { n: '4', mood: 'lapar', title: 'Tekan Cari makan', line: 'Pandu langsung hitungin paket yang pas.' }
        ];
        var TIPS = {
            '/recommend': 'Nota paling atas yang paling pas. Sisa uangmu di baris paling bawah.',
            '/merchants': 'Pilih tab kantin buat lihat peta dan rutenya.',
            '/about': 'Mau langsung coba? Tekan Coba cari makan di bawah.'
        };
        var TIP_DEFAULT = 'Ketik uang makanmu di beranda, nanti Pandu carikan paketnya.';

        function store(key, value) {
            try {
                if (value === undefined) return localStorage.getItem(key);
                localStorage.setItem(key, value);
            } catch (e) {}
            return null;
        }

        // Target ada di halaman dan benar-benar terlihat (bukan hidden / display:none)
        function usable(el) {
            return !!el && !el.hidden && (el.offsetWidth > 0 || el.offsetHeight > 0 || el.getClientRects().length > 0);
        }

        var tpl = document.getElementById('tour-tpl');
        var askBtn = document.getElementById('ask-pandu');
        var dialog = null;
        var returnFocus = null;
        var onHome = !!document.querySelector('[data-tour="1"]');
        var tourOpenedDetails = null;
        var active = null; // { steps: [{target, data}], i, isTour }
        var currentTarget = null;
        var backdrop = null;
        var peek = document.getElementById('ask-peek');

        function clearTarget() {
            if (currentTarget) currentTarget.classList.remove('is-tour-target');
            currentTarget = null;
        }

        function setFace(mood) {
            var face = dialog.querySelector('.tour-pandu');
            var sprite = face.querySelector('.pandu-sprite');
            var sheet = face.getAttribute('data-sheet-' + mood);
            var frames = face.getAttribute('data-frames-' + mood);
            if (!sheet || !frames) return;
            face.className = 'pandu pandu--' + mood + ' tour-pandu';
            face.style.setProperty('--frames', frames);
            sprite.style.backgroundImage = 'url(' + sheet + ')';
        }

        function place() {
            if (!dialog) return;
            // Tanpa target (tips halaman lain) dialog duduk di dekat tombol Tanya Pandu
            dialog.classList.toggle('tour--free', !currentTarget);
            if (window.innerWidth < 720 || !currentTarget) {
                dialog.style.top = dialog.style.left = '';
                return;
            }
            var rect = currentTarget.getBoundingClientRect();
            var h = dialog.offsetHeight;
            var w = dialog.offsetWidth;
            var top = rect.bottom + 12;
            if (top + h > window.innerHeight && rect.top - h - 12 > 0) top = rect.top - h - 12;
            var left = Math.min(Math.max(rect.left, 12), Math.max(12, window.innerWidth - w - 12));
            dialog.style.top = (top + window.scrollY) + 'px';
            dialog.style.left = (left + window.scrollX) + 'px';
        }

        function showStep() {
            var step = active.steps[active.i];
            var last = active.i === active.steps.length - 1;
            clearTarget();
            if (step.target) {
                // Panel kantin dan menu tertutup: buka dulu supaya isinya terlihat
                if (step.target.tagName === 'DETAILS' && !step.target.open) {
                    tourOpenedDetails = step.target;
                    step.target.open = true;
                }
                currentTarget = step.target;
                currentTarget.classList.add('is-tour-target');
                currentTarget.scrollIntoView({ block: 'center' });
            }
            setFace(step.data.mood);
            dialog.querySelector('[data-tour-title]').textContent = step.data.title;
            dialog.querySelector('[data-tour-line]').textContent = step.data.line;
            var count = dialog.querySelector('[data-tour-count]');
            count.textContent = active.isTour ? (active.i + 1) + '/' + active.steps.length : '';
            count.hidden = !active.isTour;
            var skip = dialog.querySelector('[data-tour-skip]');
            skip.hidden = !active.isTour || last;
            dialog.querySelector('[data-tour-back]').hidden = !active.isTour || active.i === 0;
            var dots = dialog.querySelector('[data-tour-dots]');
            dots.innerHTML = '';
            if (active.isTour) {
                active.steps.forEach(function (_, k) {
                    var d = document.createElement('span');
                    if (k === active.i) d.className = 'is-on';
                    else if (k < active.i) d.className = 'is-done';
                    dots.appendChild(d);
                });
            }
            dialog.classList.remove('is-swap');
            void dialog.offsetWidth;
            dialog.classList.add('is-swap');
            dialog.querySelector('[data-tour-next]').textContent = !active.isTour ? 'Oke' : (last ? 'Mulai cari' : 'Lanjut');
            place();
            dialog.querySelector('[data-tour-next]').focus({ preventScroll: true });
        }

        function closeDialog(focusBudget) {
            if (!dialog) return;
            var wasTour = active && active.isTour;
            clearTarget();
            if (tourOpenedDetails) {
                tourOpenedDetails.open = false;
                tourOpenedDetails = null;
            }
            document.removeEventListener('keydown', onKey, true);
            window.removeEventListener('resize', place);
            dialog.remove();
            if (backdrop) { backdrop.remove(); backdrop = null; }
            dialog = null;
            active = null;
            if (wasTour) store(TOUR_KEY, 'done');
            var back = focusBudget && input ? input : returnFocus;
            returnFocus = null;
            if (back && document.contains(back) && back.focus) back.focus();
        }

        function onKey(event) {
            if (!dialog) return;
            if (event.key === 'Escape') {
                event.preventDefault();
                closeDialog(false);
            } else if (active && active.isTour && event.key === 'ArrowRight') {
                event.preventDefault();
                advance();
            } else if (active && active.isTour && event.key === 'ArrowLeft' && active.i > 0) {
                event.preventDefault();
                active.i--;
                showStep();
            }
        }

        function advance() {
            if (!active) return;
            if (active.i >= active.steps.length - 1) {
                closeDialog(active.isTour);
                return;
            }
            active.i++;
            showStep();
        }

        function open(steps, isTour) {
            if (!tpl || !steps.length) return;
            if (dialog) closeDialog(false);
            returnFocus = document.activeElement;
            dialog = tpl.content.firstElementChild.cloneNode(true);
            if (isTour) {
                // Latar redup: fokus ke satu bagian; klik di luar menutup tur
                backdrop = document.createElement('div');
                backdrop.className = 'tour-backdrop';
                backdrop.addEventListener('click', function () { closeDialog(false); });
                document.body.appendChild(backdrop);
            }
            document.body.appendChild(dialog);
            active = { steps: steps, i: 0, isTour: isTour };
            hidePeek(false);
            dialog.querySelector('[data-tour-skip]').addEventListener('click', function () { closeDialog(false); });
            dialog.querySelector('[data-tour-back]').addEventListener('click', function () {
                if (active && active.i > 0) { active.i--; showStep(); }
            });
            dialog.querySelector('[data-tour-next]').addEventListener('click', advance);
            document.addEventListener('keydown', onKey, true);
            window.addEventListener('resize', place);
            showStep();
        }

        // Langkah yang targetnya tidak ada atau tersembunyi dilewati, tidak pernah melempar galat
        function tourSteps() {
            var steps = [];
            STEPS.forEach(function (data) {
                var target = document.querySelector('[data-tour="' + data.n + '"]');
                if (usable(target)) steps.push({ target: target, data: data });
            });
            return steps;
        }

        function startTour() {
            var steps = tourSteps();
            if (steps.length) open(steps, true);
            return steps.length > 0;
        }

        function openTip() {
            open([{ target: null, data: { mood: 'lapar', title: 'Kata Pandu', line: TIPS[path] || TIP_DEFAULT } }], false);
        }

        if (tpl && askBtn) {
            document.documentElement.classList.add('has-js');
            askBtn.addEventListener('click', function () {
                if (dialog) { closeDialog(false); return; }
                if (!onHome || !startTour()) openTip();
            });
        }

        // Kunjungan pertama: Pandu cuma menawarkan tur lewat balon kecil, tidak langsung menutupi layar
        var peekOff = false;
        function hidePeek(remember) {
            peekOff = true;
            window.removeEventListener('scroll', showPeek);
            askBtn.classList.remove('is-calling');
            if (remember) store(TOUR_KEY, 'done');
            if (peek) peek.hidden = true;
        }
        // Balon tidak boleh menutupi form: selama menimpa, cukup tombol Pandu yang memanggil
        function showPeek() {
            if (peekOff || busy || (loader && !loader.hidden) || dialog) return;
            var formEl = document.getElementById('recommend-form');
            if (formEl && formEl.contains(document.activeElement)) return;
            peek.hidden = false;
            askBtn.classList.add('is-calling');
            var a = peek.getBoundingClientRect(), b = formEl ? formEl.getBoundingClientRect() : null;
            peek.hidden = !!b && a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
        }
        if (peek && tpl && askBtn && path === '/' && onHome && store(TOUR_KEY) !== 'done') {
            peek.querySelector('[data-peek-yes]').addEventListener('click', function () { hidePeek(false); startTour(); });
            peek.querySelector('[data-peek-no]').addEventListener('click', function () { hidePeek(true); askBtn.focus(); });
            var formEl = document.getElementById('recommend-form');
            if (formEl) formEl.addEventListener('focusin', function () { hidePeek(false); });
            setTimeout(function () {
                showPeek();
                if (!peekOff) window.addEventListener('scroll', showPeek, { passive: true });
            }, 1400);
        }

        // Petunjuk hasil pertama: gelembung kecil di atas nota teratas, sekali saja
        var lead = document.querySelector('.nota-lead');
        if (path === '/recommend' && lead && lead.parentNode && store(HINT_KEY) !== 'done') {
            var hint = document.createElement('div');
            hint.className = 'hint';
            hint.setAttribute('role', 'note');
            var text = document.createElement('span');
            text.textContent = 'Ini notanya. Totalnya di bawah, sisa uangmu di paling bawah.';
            var close = document.createElement('button');
            close.type = 'button';
            close.className = 'hint-close';
            close.setAttribute('aria-label', 'Tutup petunjuk');
            close.textContent = '\u00d7';
            close.addEventListener('click', function () {
                store(HINT_KEY, 'done');
                hint.remove();
            });
            hint.appendChild(text);
            hint.appendChild(close);
            lead.parentNode.parentNode.insertBefore(hint, lead.parentNode);
            store(HINT_KEY, 'done');  // muncul sekali saja, juga kalau tidak ditutup
        }
    })();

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
