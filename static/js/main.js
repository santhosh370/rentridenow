// Mobile navigation toggle
(function () {
  var btn = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (!btn || !nav) return;

  function setOpen(open) {
    nav.classList.toggle("is-open", open);
    btn.classList.toggle("is-open", open);
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  }

  btn.addEventListener("click", function () {
    setOpen(!nav.classList.contains("is-open"));
  });

  nav.querySelectorAll("a").forEach(function (link) {
    link.addEventListener("click", function () { setOpen(false); });
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setOpen(false);
  });
})();

// Confirm before destructive actions
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (e) {
    if (!window.confirm(form.dataset.confirm)) e.preventDefault();
  });
});

// Car / Bike / All switch on the search page applies straight away
document.querySelectorAll(".seg input").forEach(function (input) {
  input.addEventListener("change", function () { input.form.submit(); });
});

// Live total on the booking form
(function () {
  var form = document.getElementById("booking-form");
  if (!form) return;
  var start = form.elements["start"], end = form.elements["end"];
  var out = document.getElementById("total");
  var price = parseInt(form.dataset.price, 10);
  if (!start || !end || !out) return;

  function update() {
    if (start.value) end.min = start.value;
    if (!start.value || !end.value) return;
    var days = Math.round((new Date(end.value) - new Date(start.value)) / 86400000) + 1;
    if (days < 1) {
      out.textContent = "The end date must be on or after the start date.";
    } else {
      out.textContent = days + " day" + (days > 1 ? "s" : "") + " x \u20B9" + price.toLocaleString("en-IN") +
        " = \u20B9" + (days * price).toLocaleString("en-IN");
    }
  }
  start.addEventListener("change", update);
  end.addEventListener("change", update);
  update();
})();
