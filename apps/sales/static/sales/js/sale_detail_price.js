(function () {
    "use strict";

    function syncUnitPriceFromProductSelect(selectEl) {
        if (!selectEl || !selectEl.name) return;
        if (!(selectEl.name === "product" || selectEl.name.endsWith("-product"))) return;

        const selectedOption = selectEl.options[selectEl.selectedIndex];
        if (!selectedOption) return;

        const salePrice = selectedOption.getAttribute("data-sale-price");
        if (salePrice === null || salePrice === "") return;

        const priceFieldName = selectEl.name.replace(/product$/, "unit_price");
        const container = selectEl.closest("tr, fieldset, form") || document;
        const priceInput =
            container.querySelector(`input[name="${priceFieldName}"]`) ||
            document.querySelector(`input[name="${priceFieldName}"]`);

        if (priceInput) {
            priceInput.value = salePrice;
        }
    }

    document.addEventListener("change", function (event) {
        if (event.target && event.target.tagName === "SELECT") {
            syncUnitPriceFromProductSelect(event.target);
        }
    });
})();
