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

    // Konfirmasi sebelum aksi yang mengubah banyak data
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!window.confirm(form.getAttribute('data-confirm'))) event.preventDefault();
        });
    });
});
