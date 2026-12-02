// Blood Donor Portal - Main JavaScript

// ============================================================
// NAVBAR TOGGLE (mobile)
// ============================================================
const navToggle = document.getElementById('navToggle');
const navLinks = document.getElementById('navLinks');
if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
        navLinks.classList.toggle('open');
    });
    // Close menu when link clicked
    navLinks.querySelectorAll('a').forEach(link => {
        link.addEventListener('click', () => navLinks.classList.remove('open'));
    });
}

// ============================================================
// AUTO-DISMISS FLASH MESSAGES
// ============================================================
document.querySelectorAll('.flash').forEach(flash => {
    setTimeout(() => {
        flash.style.transition = 'opacity 0.5s ease';
        flash.style.opacity = '0';
        setTimeout(() => flash.remove(), 500);
    }, 5000);
});

// ============================================================
// PASSWORD VISIBILITY TOGGLE
// ============================================================
function togglePwd(inputId) {
    const input = document.getElementById(inputId);
    const icon = document.getElementById('eye-' + inputId);
    if (!input) return;
    if (input.type === 'password') {
        input.type = 'text';
        if (icon) { icon.classList.remove('fa-eye'); icon.classList.add('fa-eye-slash'); }
    } else {
        input.type = 'password';
        if (icon) { icon.classList.remove('fa-eye-slash'); icon.classList.add('fa-eye'); }
    }
}

// ============================================================
// ANIMATED COUNTER (stats section)
// ============================================================
function animateCounter(el, target, duration = 2000) {
    let start = 0;
    const step = target / (duration / 16);
    const timer = setInterval(() => {
        start = Math.min(start + step, target);
        el.textContent = Math.floor(start).toLocaleString();
        if (start >= target) clearInterval(timer);
    }, 16);
}

function initCounters() {
    const counters = document.querySelectorAll('.stat-number[data-target]');
    if (!counters.length) return;
    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const el = entry.target;
                animateCounter(el, parseInt(el.dataset.target));
                observer.unobserve(el);
            }
        });
    }, { threshold: 0.5 });
    counters.forEach(c => observer.observe(c));
}
initCounters();

// ============================================================
// SMOOTH SCROLL for anchor links
// ============================================================
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            e.preventDefault();
            const offset = 80;
            const top = target.getBoundingClientRect().top + window.pageYOffset - offset;
            window.scrollTo({ top, behavior: 'smooth' });
        }
    });
});

// ============================================================
// FORM VALIDATION HELPERS
// ============================================================
function validateMobile(val) {
    return /^\d{10,15}$/.test(val.replace(/[\s\-\+]/g, ''));
}

function validateEmail(val) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
}

// Real-time password match check
const pwd = document.getElementById('password');
const cpwd = document.getElementById('confirm_password');
if (pwd && cpwd) {
    function checkMatch() {
        const errEl = document.getElementById('err-confirm_password');
        if (!errEl) return;
        if (cpwd.value && pwd.value !== cpwd.value) {
            errEl.textContent = 'Passwords do not match.';
            cpwd.style.borderColor = '#c0392b';
        } else {
            errEl.textContent = '';
            cpwd.style.borderColor = '';
        }
    }
    cpwd.addEventListener('input', checkMatch);
    pwd.addEventListener('input', checkMatch);
}

// ============================================================
// DONATION DATE: set minimum to today
// ============================================================
const donationDateInput = document.getElementById('donation_date');
if (donationDateInput && !donationDateInput.min) {
    const today = new Date().toISOString().split('T')[0];
    donationDateInput.min = today;
}

// ============================================================
// ACTIVE NAV LINK HIGHLIGHT
// ============================================================
function setActiveNav() {
    const path = window.location.pathname;
    document.querySelectorAll('.nav-link').forEach(link => {
        const href = link.getAttribute('href');
        if (href && path.startsWith(href) && href !== '/') {
            link.style.color = 'var(--primary)';
            link.style.background = 'var(--primary-pale)';
        }
    });
}
setActiveNav();

// ============================================================
// CONFIRM BEFORE FORM SUBMIT (approve/reject)
// ============================================================
document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', function(e) {
        const msg = this.dataset.confirm;
        if (!confirm(msg)) e.preventDefault();
    });
});

// ============================================================
// TABLE SEARCH (client-side filter)
// ============================================================
function filterTable(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);
    if (!input || !table) return;
    input.addEventListener('keyup', function() {
        const filter = this.value.toLowerCase();
        table.querySelectorAll('tbody tr').forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(filter) ? '' : 'none';
        });
    });
}

// ============================================================
// PRINT BUTTON (if present)
// ============================================================
const printBtn = document.getElementById('printBtn');
if (printBtn) {
    printBtn.addEventListener('click', () => window.print());
}

// ============================================================
// SCROLL TO TOP BUTTON
// ============================================================
function createScrollTopBtn() {
    const btn = document.createElement('button');
    btn.innerHTML = '<i class="fas fa-chevron-up"></i>';
    btn.style.cssText = `
        position:fixed; bottom:30px; right:30px; z-index:999;
        width:44px; height:44px; border-radius:50%;
        background:var(--primary); color:white; border:none;
        font-size:1rem; cursor:pointer; box-shadow:0 4px 15px rgba(192,57,43,0.4);
        display:none; align-items:center; justify-content:center;
        transition:all 0.3s ease;
    `;
    btn.title = 'Scroll to top';
    document.body.appendChild(btn);

    window.addEventListener('scroll', () => {
        btn.style.display = window.scrollY > 300 ? 'flex' : 'none';
    });
    btn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}
createScrollTopBtn();

console.log('Blood Donor Portal JS loaded ✓');
