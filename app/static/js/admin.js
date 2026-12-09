/* Interaksi kecil di /admin. Semua aksi tetap jalan tanpa JavaScript, karena tiap tombol adalah formulir biasa. */
document.addEventListener('DOMContentLoaded', function () {
    var wrapper = document.getElementById('lte-wrapper');
    var sidebar = document.getElementById('lte-sidebar');
    var backdrop = document.getElementById('lte-sidebar-backdrop');
    var sidebarBtn = document.getElementById('lte-sidebar-toggle');
    var desktop = window.matchMedia('(min-width: 960px)');

    function setMobileSidebar(open) {
        sidebar.classList.toggle('is-open', open);
        backdrop.hidden = !open;
        sidebarBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (open) {
            var first = sidebar.querySelector('a');
            if (first) first.focus();
        }
    }

    if (sidebarBtn && sidebar && backdrop) {
        sidebarBtn.setAttribute('aria-expanded', desktop.matches ? 'true' : 'false');
        sidebarBtn.addEventListener('click', function () {
            if (desktop.matches) {
                var collapsed = wrapper.classList.toggle('is-sidebar-collapsed');
                sidebarBtn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
            } else {
                setMobileSidebar(!sidebar.classList.contains('is-open'));
            }
        });
        backdrop.addEventListener('click', function () { setMobileSidebar(false); });
        sidebar.addEventListener('click', function (event) {
            if (!desktop.matches && event.target.closest('a')) setMobileSidebar(false);
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && sidebar.classList.contains('is-open')) {
                setMobileSidebar(false);
                sidebarBtn.focus();
            }
        });
    }

    // Konfirmasi sebelum aksi yang mengubah banyak data
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!window.confirm(form.getAttribute('data-confirm'))) event.preventDefault();
        });
    });

    // Saring tabel menu
    var search = document.getElementById('lte-search-input');
    var canteenSel = document.getElementById('lte-filter-canteen');
    var catSel = document.getElementById('lte-filter-category');
    var statusSel = document.getElementById('lte-filter-status');
    var rows = document.querySelectorAll('#lte-menu-table tbody tr');
    var visibleCount = document.getElementById('lte-visible-count');
    var tableEmpty = document.getElementById('lte-table-empty');

    function applyFilter() {
        var q = search.value.trim().toLowerCase();
        var shown = 0;
        rows.forEach(function (tr) {
            var ok = (!q || tr.getAttribute('data-search').indexOf(q) !== -1) &&
                (canteenSel.value === 'all' || tr.getAttribute('data-canteen') === canteenSel.value) &&
                (catSel.value === 'all' || tr.getAttribute('data-category') === catSel.value) &&
                (statusSel.value === 'all' || tr.getAttribute('data-status') === statusSel.value);
            tr.hidden = !ok;
            if (ok) shown += 1;
        });
        visibleCount.textContent = String(shown);
        tableEmpty.hidden = shown > 0;
    }

    function showTable() {
        document.getElementById('menu').scrollIntoView({ block: 'start' });
    }

    if (search && rows.length) {
        search.addEventListener('input', applyFilter);
        [canteenSel, catSel, statusSel].forEach(function (el) { el.addEventListener('change', applyFilter); });

        document.querySelectorAll('[data-filter-canteen]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                canteenSel.value = btn.getAttribute('data-filter-canteen');
                applyFilter();
                showTable();
            });
        });
        document.querySelectorAll('[data-show-soldout]').forEach(function (link) {
            link.addEventListener('click', function (event) {
                event.preventDefault();
                statusSel.value = 'soldout';
                applyFilter();
                showTable();
            });
        });
        document.getElementById('lte-reset-filters').addEventListener('click', function () {
            search.value = '';
            canteenSel.value = catSel.value = statusSel.value = 'all';
            applyFilter();
            search.focus();
        });
    }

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
