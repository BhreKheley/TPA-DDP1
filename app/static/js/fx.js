/* MakSi: efek hidup. Parallax ikut kursor, Pandu yang bisa diajak main, muncul saat digulir,
   angka yang menghitung naik, dan rel gulir. Semua hanya tambahan: tanpa JS halaman tetap utuh,
   dan dengan "kurangi gerakan" semuanya diam. */
(function () {
    'use strict';
    var root = document.documentElement;
    var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    root.classList.add('fx');
    if (still) root.classList.add('fx-still');

    // ===== Muncul saat digulir =====
    var revealables = document.querySelectorAll('[data-reveal]');
    var counters = document.querySelectorAll('[data-count]');
    function countUp(el) {
        var end = parseInt(el.getAttribute('data-count'), 10) || 0;
        if (still || end < 2) { el.textContent = end; return; }
        var t0 = null;
        function tick(t) {
            if (t0 === null) t0 = t;
            var k = Math.min(1, (t - t0) / 900);
            el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3)));
            if (k < 1) requestAnimationFrame(tick);
        }
        el.textContent = '0';
        requestAnimationFrame(tick);
    }
    if ('IntersectionObserver' in window && !still) {
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (!e.isIntersecting) return;
                e.target.classList.add('is-in');
                if (e.target.hasAttribute('data-count')) countUp(e.target);
                io.unobserve(e.target);
            });
        }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
        revealables.forEach(function (el) { io.observe(el); });
        counters.forEach(function (el) { io.observe(el); });
    } else {
        revealables.forEach(function (el) { el.classList.add('is-in'); });
    }

    // ===== Pandu bisa diajak main: tekan untuk lompat, keluar hati kecil =====
    var LINES = ['Hehe, geli', 'Laper nih', 'Cari makan yuk', 'Pandu siap', 'Nasi ayam enak kayaknya', 'Sisa uangnya ditabung ya'];
    var lineIx = 0;
    function burst(fig, x, y) {
        if (still) return;
        for (var i = 0; i < 5; i++) {
            var p = document.createElement('span');
            p.className = 'pop-bit' + (i % 2 ? ' pop-bit--coin' : '');
            p.style.left = x + 'px';
            p.style.top = y + 'px';
            p.style.setProperty('--dx', (Math.random() * 80 - 40).toFixed(0) + 'px');
            p.style.setProperty('--dy', (-40 - Math.random() * 50).toFixed(0) + 'px');
            document.body.appendChild(p);
            setTimeout(p.remove.bind(p), 800);
        }
    }
    function bubble(fig) {
        if (fig.querySelector('.pandu-say')) return; // Pandu yang sudah bicara tidak ditimpa
        var old = fig.querySelector('.pandu-quip');
        if (old) old.remove();
        var q = document.createElement('span');
        q.className = 'pandu-quip';
        q.textContent = LINES[lineIx++ % LINES.length];
        fig.appendChild(q);
        setTimeout(function () { q.remove(); }, 1600);
    }
    document.addEventListener('click', function (e) {
        var sprite = e.target.closest && e.target.closest('.pandu .pandu-sprite');
        if (!sprite) return;
        var fig = sprite.closest('.pandu');
        if (fig.closest('.maksi-loader, .tour')) return;
        fig.classList.remove('is-hop');
        void fig.offsetWidth;
        fig.classList.add('is-hop');
        var r = sprite.getBoundingClientRect();
        burst(fig, r.left + r.width / 2 + window.scrollX, r.top + window.scrollY + 8);
        bubble(fig);
    });

    // ===== Mata Pandu: berkedip dan melirik ke kursor (hanya suasana bermata bulat) =====
    var eyes = [];
    if (!still) {
        document.querySelectorAll('.pandu--lapar span.pandu-sprite, .pandu--makan span.pandu-sprite').forEach(function (s) {
            var e = document.createElement('i');
            e.className = 'pandu-eyes';
            e.setAttribute('aria-hidden', 'true');
            e.innerHTML = '<b></b><b></b>';
            s.appendChild(e);
            eyes.push(e);
            (function blink() {
                setTimeout(function () {
                    e.classList.add('is-blink');
                    setTimeout(function () { e.classList.remove('is-blink'); blink(); }, 140);
                }, 2000 + Math.random() * 4000);
            })();
        });
    }
    if (eyes.length && finePointer) {
        var look = 0;
        document.addEventListener('pointermove', function (ev) {
            if (look) return;
            look = requestAnimationFrame(function () {
                look = 0;
                eyes.forEach(function (e) {
                    var r = e.getBoundingClientRect();
                    if (r.bottom < 0 || r.top > innerHeight) return;
                    e.classList.add('is-looking');
                    e.style.setProperty('--gx', ev.clientX < r.left + r.width / 2 ? 0 : 1);
                    e.style.setProperty('--gy', ev.clientY < r.top + r.height * 0.35 ? 0 : 1);
                });
            });
        }, { passive: true });
    }

    // ===== Parallax ikut kursor (dan sedikit ikut gulir di layar sentuh) =====
    var scenes = Array.prototype.slice.call(document.querySelectorAll('[data-scene]'));
    if (!still && scenes.length) {
        var items = scenes.map(function (scene) {
            return {
                scene: scene,
                layers: Array.prototype.slice.call(scene.querySelectorAll('[data-depth]')),
                tx: 0, ty: 0, x: 0, y: 0
            };
        });
        var running = false;
        function frame() {
            running = false;
            items.forEach(function (it) {
                it.x += (it.tx - it.x) * 0.08;
                it.y += (it.ty - it.y) * 0.08;
                if (Math.abs(it.tx - it.x) > 0.001 || Math.abs(it.ty - it.y) > 0.001) kick();
                it.scene.style.setProperty('--mx', it.x.toFixed(4));
                it.scene.style.setProperty('--my', it.y.toFixed(4));
                it.layers.forEach(function (l) {
                    var d = parseFloat(l.getAttribute('data-depth')) || 0;
                    l.style.setProperty('--px', (it.x * d * 28).toFixed(2) + 'px');
                    l.style.setProperty('--py', (it.y * d * 28).toFixed(2) + 'px');
                });
            });
        }
        function kick() {
            if (running) return;
            running = true;
            requestAnimationFrame(frame);
        }
        if (finePointer) {
            window.addEventListener('pointermove', function (e) {
                items.forEach(function (it) {
                    var r = it.scene.getBoundingClientRect();
                    if (r.bottom < 0 || r.top > window.innerHeight) return;
                    it.tx = Math.max(-1, Math.min(1, (e.clientX - (r.left + r.width / 2)) / (r.width / 2)));
                    it.ty = Math.max(-1, Math.min(1, (e.clientY - (r.top + r.height / 2)) / (r.height / 2)));
                });
                kick();
            }, { passive: true });
            document.addEventListener('pointerleave', function () {
                items.forEach(function (it) { it.tx = 0; it.ty = 0; });
                kick();
            });
        } else {
            window.addEventListener('scroll', function () {
                items.forEach(function (it) {
                    var r = it.scene.getBoundingClientRect();
                    it.tx = 0;
                    it.ty = Math.max(-1, Math.min(1, (r.top + r.height / 2 - window.innerHeight / 2) / window.innerHeight));
                });
                kick();
            }, { passive: true });
        }
    }

    // ===== Kartu tim miring sedikit mengikuti kursor =====
    if (!still && finePointer) {
        document.querySelectorAll('[data-tilt]').forEach(function (card) {
            card.addEventListener('pointermove', function (e) {
                var r = card.getBoundingClientRect();
                card.style.setProperty('--ry', (((e.clientX - r.left) / r.width - 0.5) * 10).toFixed(2) + 'deg');
                card.style.setProperty('--rx', ((0.5 - (e.clientY - r.top) / r.height) * 10).toFixed(2) + 'deg');
            });
            card.addEventListener('pointerleave', function () {
                card.style.setProperty('--ry', '0deg');
                card.style.setProperty('--rx', '0deg');
            });
        });
    }

    // ===== Rel gulir: Pandu turun mengikuti halaman, makin ke bawah makin kenyang =====
    var rail = document.querySelector('.scroll-rail');
    if (rail) {
        var railPandu = rail.querySelector('.scroll-rail-pandu');
        var mq = window.matchMedia('(min-width: 960px) and (min-height: 500px)');
        var mood = '';
        var pending = false;
        function railUpdate() {
            pending = false;
            if (!mq.matches) return;
            var max = root.scrollHeight - window.innerHeight;
            var p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
            rail.style.setProperty('--p', p.toFixed(4));
            rail.classList.toggle('is-short', max < 120);
            var next = p >= 0.97 ? 'kenyang' : p >= 0.6 ? 'ngemil' : p >= 0.15 ? 'semangat' : 'lapar';
            if (next !== mood) {
                mood = next;
                railPandu.style.backgroundImage = 'url(' + railPandu.getAttribute('data-src-' + next) + ')';
                railPandu.classList.remove('is-swap');
                void railPandu.offsetWidth;
                railPandu.classList.add('is-swap');
            }
            rail.classList.add('is-moving');
            clearTimeout(railUpdate.t);
            railUpdate.t = setTimeout(function () { rail.classList.remove('is-moving'); }, 220);
        }
        function railKick() {
            if (pending) return;
            pending = true;
            requestAnimationFrame(railUpdate);
        }
        window.addEventListener('scroll', railKick, { passive: true });
        window.addEventListener('resize', railKick, { passive: true });
        railUpdate();
    }

    // ===== Tanya Pandu minggir saat digulir ke bawah supaya tidak menutupi nota =====
    var ask = document.getElementById('ask-pandu');
    var peek = document.getElementById('ask-peek');
    if (ask) {
        var lastY = window.scrollY;
        window.addEventListener('scroll', function () {
            var y = window.scrollY;
            if (Math.abs(y - lastY) < 8) return;
            ask.classList.toggle('is-tucked', y > lastY && y > 160 && (!peek || peek.hidden));
            lastY = y;
        }, { passive: true });
    }
})();
