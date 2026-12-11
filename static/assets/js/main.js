/* Mold Testers 407 - site behaviour (replaces jQuery + Elementor runtime). */
(function () {
  'use strict';

  /* ---------- Mobile menu (hamburger) ---------- */
  document.querySelectorAll('.el-menu-toggle').forEach(function (toggle) {
    var widget = toggle.closest('.el-widget-nav-menu') || toggle.parentElement;
    var dropdown = toggle.nextElementSibling;
    if (!dropdown) return;

    function stretch() {
      // full-width dropdown, like Elementor's "stretch" option
      if (!widget.classList.contains('el-nav-menu--stretch')) return;
      dropdown.style.width = document.documentElement.clientWidth + 'px';
      dropdown.style.left = '0px';
      dropdown.style.left = -dropdown.getBoundingClientRect().left + 'px';
    }
    function setOpen(open) {
      toggle.classList.toggle('el-active', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      dropdown.setAttribute('aria-hidden', open ? 'false' : 'true');
      dropdown.querySelectorAll('a').forEach(function (a) { a.tabIndex = open ? 0 : -1; });
      if (open) {
        stretch();
        dropdown.style.setProperty('--menu-height', dropdown.scrollHeight + 'px');
      }
    }
    toggle.addEventListener('click', function () { setOpen(!toggle.classList.contains('el-active')); });
    toggle.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle.click(); }
    });
    window.addEventListener('resize', function () { if (toggle.classList.contains('el-active')) stretch(); });

    // sub-menus inside the mobile dropdown open on tap
    dropdown.querySelectorAll('.menu-item-has-children > a').forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        var sub = a.nextElementSibling;
        var open = a.classList.toggle('highlighted');
        if (sub) sub.style.display = open ? 'block' : '';
        dropdown.style.setProperty('--menu-height', dropdown.scrollHeight + 'px');
      });
    });
  });

  // desktop: "#" parent links should not jump to top
  document.querySelectorAll('.el-nav-menu--main .menu-item-has-children > a[href="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); });
  });

  /* ---------- Lazy background images (Elementor containers) ---------- */
  var lazy = document.querySelectorAll('.e-con.e-parent');
  if ('IntersectionObserver' in window) {
    var bgObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('e-lazyloaded'); bgObs.unobserve(en.target); }
      });
    }, { rootMargin: '200px 0px' });
    lazy.forEach(function (el) { bgObs.observe(el); });
  } else {
    lazy.forEach(function (el) { el.classList.add('e-lazyloaded'); });
  }

  /* ---------- Background videos: load only where they are visible (not on mobile, where they are hidden) ---------- */
  var saveData = navigator.connection && navigator.connection.saveData;
  document.querySelectorAll('video[data-src]').forEach(function (v) {
    if (saveData || v.offsetParent === null) return;   // offsetParent is null inside a display:none container
    v.src = v.getAttribute('data-src');
    v.removeAttribute('data-src');
    var p = v.play && v.play();
    if (p && p.catch) p.catch(function () {});
  });

  /* ---------- Entrance animations (only for content below the fold) ---------- */
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var animated = document.querySelectorAll('[data-anim]');
  if (!reduce && 'IntersectionObserver' in window) {
    var animObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target;
        animObs.unobserve(el);
        setTimeout(function () {
          el.classList.remove('el-invisible');
          el.classList.add('animated', el.getAttribute('data-anim'));
        }, parseInt(el.getAttribute('data-anim-delay') || '0', 10));
      });
    }, { threshold: 0.05 });
    animated.forEach(function (el) {
      if (el.getBoundingClientRect().top > window.innerHeight) {
        el.classList.add('el-invisible');
        animObs.observe(el);
      }
    });
  }

  /* ---------- Accordions: keep only one item open ---------- */
  document.querySelectorAll('.e-n-accordion').forEach(function (acc) {
    var items = acc.querySelectorAll(':scope > details.e-n-accordion-item');
    items.forEach(function (d) {
      d.addEventListener('toggle', function () {
        if (!d.open) return;
        items.forEach(function (o) { if (o !== d) o.open = false; });
      });
    });
  });

  /* ---------- Contact forms (Web3Forms) ---------- */
  document.querySelectorAll('form[action*="web3forms.com"]').forEach(function (form) {
    var msg = form.querySelector('.form-msg');
    form.addEventListener('submit', function (e) {
      if (!window.fetch || !window.FormData) return; // fall back to normal POST
      e.preventDefault();
      var btn = form.querySelector('[type="submit"]');
      form.classList.add('is-sending');
      if (btn) btn.disabled = true;
      fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.success !== false, j: j }; }); })
        .then(function (res) {
          show(res.ok, res.ok ? 'Thank you! Your request has been sent. We will contact you shortly.'
            : 'Sorry, something went wrong. Please call us at 407-457-4768.');
          if (res.ok) form.reset();
        })
        .catch(function () { show(false, 'Sorry, something went wrong. Please call us at 407-457-4768.'); })
        .then(function () { form.classList.remove('is-sending'); if (btn) btn.disabled = false; });
    });
    function show(ok, text) {
      if (!msg) return;
      msg.hidden = false;
      msg.textContent = text;
      msg.className = 'form-msg ' + (ok ? 'form-msg--ok' : 'form-msg--err');
    }
  });
})();
