/* Interaksi kecil di /admin. Semua aksi tetap jalan tanpa JavaScript, karena tiap tombol adalah formulir biasa. */
document.addEventListener('DOMContentLoaded', function () {
    var sidebar = document.getElementById('lte-sidebar');
    var backdrop = document.getElementById('lte-sidebar-backdrop');
    var sidebarBtn = document.getElementById('lte-sidebar-toggle');
    var closeBtn = document.getElementById('lte-sidebar-close');

    function setSidebar(open) {
        sidebar.classList.toggle('is-open', open);
        backdrop.hidden = !open;
        sidebarBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
        (open ? closeBtn : sidebarBtn).focus({ preventScroll: true });
    }

    if (sidebarBtn && sidebar && backdrop && closeBtn) {
        sidebarBtn.addEventListener('click', function () { setSidebar(true); });
        closeBtn.addEventListener('click', function () { setSidebar(false); });
        backdrop.addEventListener('click', function () { setSidebar(false); });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && sidebar.classList.contains('is-open')) setSidebar(false);
        });
    }

    // Kolom Aksi: daftar aksi diletakkan di dekat tombolnya, di atas tabel yang bisa digeser
    function closeMenus(except) {
        document.querySelectorAll('details.lte-menu[open]').forEach(function (m) { if (m !== except) m.open = false; });
    }
    function placeMenu(menu) {
        var r = menu.querySelector('summary').getBoundingClientRect();
        var list = menu.querySelector('.lte-menu-list');
        if (r.bottom < 0 || r.top > window.innerHeight) { menu.open = false; return; }
        var w = list.offsetWidth, h = list.offsetHeight;
        var top = r.bottom + 4;
        if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - 4);
        list.style.top = top + 'px';
        list.style.left = Math.max(8, Math.min(r.right - w, window.innerWidth - w - 8)) + 'px';
    }
    function placeOpenMenu() {
        var open = document.querySelector('details.lte-menu[open]');
        if (open) placeMenu(open);
    }
    document.querySelectorAll('details.lte-menu').forEach(function (menu) {
        menu.addEventListener('toggle', function () {
            if (!menu.open) return;
            closeMenus(menu);
            placeMenu(menu);
        });
    });
    document.addEventListener('click', function (event) {
        if (!event.target.closest('details.lte-menu')) closeMenus(null);
    });
    document.addEventListener('keydown', function (event) {
        var open = document.querySelector('details.lte-menu[open]');
        if (event.key === 'Escape' && open) { open.open = false; open.querySelector('summary').focus(); }
    });
    window.addEventListener('resize', placeOpenMenu);
    document.addEventListener('scroll', placeOpenMenu, true);

    // Jumlah data per halaman langsung berlaku tanpa menekan Cari
    document.querySelectorAll('select[data-autosubmit]').forEach(function (select) {
        select.addEventListener('change', function () { if (select.form) select.form.submit(); });
    });

    // Konfirmasi sebelum aksi yang mengubah banyak data
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!window.confirm(form.getAttribute('data-confirm'))) event.preventDefault();
        });
    });
});
