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

    // Kolom Aksi: saat dibuka, daftar aksi dipindah ke <body> supaya tidak terpotong sel tabel
    // yang menempel atau tertutup tombol baris lain; saat ditutup, kembali ke tempatnya.
    var openMenu = null;
    function placeMenu(menu) {
        var r = menu.querySelector('summary').getBoundingClientRect();
        var list = menu._list;
        if (r.bottom < 0 || r.top > window.innerHeight) { menu.open = false; return; }
        var w = list.offsetWidth, h = list.offsetHeight;
        var top = r.bottom + 4;
        if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - 4);
        list.style.top = top + 'px';
        list.style.left = Math.max(8, Math.min(r.right - w, window.innerWidth - w - 8)) + 'px';
    }
    function closeMenus(except) {
        document.querySelectorAll('details.lte-menu[open]').forEach(function (m) { if (m !== except) m.open = false; });
    }
    document.querySelectorAll('details.lte-menu').forEach(function (menu) {
        menu._list = menu.querySelector('.lte-menu-list');
        menu.addEventListener('toggle', function () {
            if (menu.open) {
                closeMenus(menu);
                document.body.appendChild(menu._list);
                openMenu = menu;
                placeMenu(menu);
                var first = menu._list.querySelector('a, button');
                if (first) first.focus({ preventScroll: true });
            } else {
                menu.appendChild(menu._list);
                if (openMenu === menu) openMenu = null;
            }
        });
    });
    document.addEventListener('click', function (event) {
        if (!event.target.closest('details.lte-menu, .lte-menu-list')) closeMenus(null);
    });
    // Tab keluar dari daftar aksi menutupnya
    document.addEventListener('focusin', function (event) {
        if (openMenu && !event.target.closest('.lte-menu-list') && !openMenu.contains(event.target)) openMenu.open = false;
    });
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && openMenu) {
            var menu = openMenu;
            menu.open = false;
            menu.querySelector('summary').focus();
        }
    });
    window.addEventListener('resize', function () { if (openMenu) placeMenu(openMenu); });
    document.addEventListener('scroll', function () { if (openMenu) placeMenu(openMenu); }, true);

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
