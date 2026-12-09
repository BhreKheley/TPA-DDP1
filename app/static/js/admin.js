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

    // Formulir stan: kolom kantin baru hanya muncul kalau dipilih
    var canteenInput = document.getElementById('f-canteen');
    var newCanteenFields = document.querySelectorAll('[data-new-canteen-field]');
    function syncNewCanteenFields() {
        var show = canteenInput.value === '__new__';
        newCanteenFields.forEach(function (box) { box.hidden = !show; });
    }
    if (canteenInput && newCanteenFields.length) {
        syncNewCanteenFields();
        canteenInput.addEventListener('change', syncNewCanteenFields);
    }

    // Tambah baris menu kosong dengan menyalin baris kosong terakhir
    var addRowBtn = document.getElementById('lte-add-menu-row');
    var rowsContainer = document.getElementById('lte-menu-rows');
    if (addRowBtn && rowsContainer) {
        addRowBtn.hidden = false;
        addRowBtn.addEventListener('click', function () {
            var sets = rowsContainer.querySelectorAll('fieldset.admin-item');
            var template = sets[sets.length - 1];
            var oldPrefix = 'items-' + template.getAttribute('data-row-index') + '-';
            var nextIdx = 0;
            sets.forEach(function (fs) { nextIdx = Math.max(nextIdx, parseInt(fs.getAttribute('data-row-index'), 10) + 1); });
            var newPrefix = 'items-' + nextIdx + '-';

            var clone = template.cloneNode(true);
            clone.setAttribute('data-row-index', String(nextIdx));
            clone.querySelector('legend').textContent = 'Menu baru';
            clone.querySelectorAll('[name], [id], [for]').forEach(function (el) {
                ['name', 'id', 'for'].forEach(function (attr) {
                    var val = el.getAttribute(attr);
                    if (val && val.indexOf(oldPrefix) === 0) el.setAttribute(attr, newPrefix + val.slice(oldPrefix.length));
                });
                if (el.tagName === 'INPUT' && el.type !== 'checkbox') el.value = '';
                if (el.tagName === 'INPUT' && el.type === 'checkbox') el.checked = el.name === newPrefix + 'available';
                if (el.tagName === 'SELECT') el.selectedIndex = 0;
            });
            var del = clone.querySelector('input[name="' + newPrefix + 'delete"]');
            if (del) del.closest('label').remove();
            rowsContainer.appendChild(clone);
            clone.querySelector('input[name="' + newPrefix + 'name"]').focus();
        });
    }
});
